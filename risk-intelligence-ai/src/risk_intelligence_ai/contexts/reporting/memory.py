from __future__ import annotations

import os

from risk_intelligence_ai.contexts.reporting.domain.models import ReportNarrativeOutput
from risk_intelligence_ai.contexts.reporting.graph.state import ReportingState
from risk_intelligence_ai.platform.cognee import lifecycle
from risk_intelligence_ai.platform.cognee import memory as cognee_memory
from risk_intelligence_ai.platform.db.repositories.report_repository import parse_report_id
from risk_intelligence_ai.platform.storage.factory import create_report_repository

DEFAULT_SEED_REPORT_IDS: tuple[str, ...] = (
    "forecast_run_daily_001:daily",
    "forecast_run_daily_003:daily",
)

enabled = cognee_memory.enabled


def _dataset_name() -> str:
    return os.environ.get("COGNEE_REPORTING_DATASET", "reporting_narrative")


def _build_recall_query(*, report_id: str, metric: str, horizon: str, batch_execution_id: str) -> str:
    parts = [
        "Reporting narrative context:",
        f"report_id={report_id}",
        f"metric={metric}",
        f"horizon={horizon}",
        f"batch_execution_id={batch_execution_id}",
        f"exclude same report_id={report_id}",
    ]
    return ", ".join(parts)


def _build_memory_content(*, state: ReportingState, output: ReportNarrativeOutput) -> dict:
    dataset = state.report_dataset or {}
    body: dict = {
        "case_id": state.report_id,
        "report_id": state.report_id,
        "period": state.period or dataset.get("period"),
        "metric": dataset.get("metric"),
        "report_type": dataset.get("report_type", "forecasting"),
        "key_movements": [movement.model_dump() for movement in output.key_movements],
        "status": "completed_reporting_reference",
    }
    return body


def recall_prior_reports(
    *,
    report_id: str,
    metric: str,
    horizon: str,
    batch_execution_id: str,
    top_k: int | None = None,
) -> str | None:
    return cognee_memory.recall_prior(
        dataset_name=_dataset_name(),
        query=_build_recall_query(
            report_id=report_id,
            metric=metric,
            horizon=horizon,
            batch_execution_id=batch_execution_id,
        ),
        case_id=report_id,
        top_k=top_k,
    )


def remember_report_outcome(state: ReportingState) -> None:
    if not enabled() or state.output is None:
        return
    payload = lifecycle.improve_memory_payload(
        dataset_name=_dataset_name(),
        case_id=state.report_id,
        agent_id=9,
        memory_type="episodic",
        source_label="Reporting narrative",
        content=_build_memory_content(state=state, output=state.output),
        approval_status=str(state.review_status or "approved"),
        lineage={"report_id": state.report_id},
        tags=["reporting", str((state.report_dataset or {}).get("metric", ""))],
        thread_id=state.thread_id,
    )
    lifecycle.remember_memory(payload)


def seed_reporting_memory(report_ids: list[str] | None = None) -> list[dict]:
    if not enabled():
        raise RuntimeError("COGNEE_ENABLED must be true to seed reporting memory")

    repository = create_report_repository()
    results: list[dict] = []

    for report_id in report_ids or list(DEFAULT_SEED_REPORT_IDS):
        dataset = repository.get_report_dataset(report_id)
        if dataset is None:
            results.append({"report_id": report_id, "status": "missing"})
            continue

        forecast_run_id, horizon = parse_report_id(report_id)
        payload = lifecycle.improve_memory_payload(
            dataset_name=_dataset_name(),
            case_id=report_id,
            agent_id=9,
            memory_type="episodic",
            source_label="Reporting narrative",
            content={
                "case_id": report_id,
                "report_id": report_id,
                "forecast_run_id": forecast_run_id,
                "horizon": horizon,
                "metric": dataset.get("metric"),
                "period": dataset.get("period"),
                "status": "seeded_reporting_reference",
            },
            approval_status="seeded_reporting_reference",
            lineage={"report_id": report_id},
            tags=["reporting", str(dataset.get("metric", ""))],
            thread_id=None,
        )
        lifecycle.remember_memory(payload)
        results.append({"report_id": report_id, "status": "seeded"})

    return results

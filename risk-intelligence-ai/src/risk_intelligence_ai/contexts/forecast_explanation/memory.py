from __future__ import annotations

import os

from risk_intelligence_ai.contexts.forecast_explanation.domain.models import (
    ForecastExplanationOutput,
    ForecastRun,
    Horizon,
)
from risk_intelligence_ai.contexts.forecast_explanation.graph.state import ForecastState
from risk_intelligence_ai.platform.cognee import lifecycle
from risk_intelligence_ai.platform.cognee import memory as cognee_memory
from risk_intelligence_ai.platform.storage.factory import create_forecast_repository

DEFAULT_SEED_FORECAST_RUNS: tuple[tuple[str, Horizon], ...] = (
    ("forecast_run_daily_001", "daily"),
    ("forecast_run_daily_003", "daily"),
    ("forecast_run_monthly_001", "monthly"),
)

enabled = cognee_memory.enabled


def _dataset_name() -> str:
    return os.environ.get("COGNEE_FORECAST_DATASET", "forecast_explanation")


def _build_recall_query(*, forecast_run: ForecastRun) -> str:
    parts = [
        "Forecast explanation context:",
        f"forecast_run_id={forecast_run.forecast_run_id}",
        f"horizon={forecast_run.horizon}",
        f"metric={forecast_run.metric}",
        f"batch_execution_id={forecast_run.batch_execution_id}",
        f"exclude same forecast_run_id={forecast_run.forecast_run_id}",
    ]
    return ", ".join(parts)


def _build_memory_content(*, state: ForecastState, output: ForecastExplanationOutput) -> dict:
    body: dict = {
        "case_id": state.forecast_run_id,
        "forecast_run_id": state.forecast_run_id,
        "horizon": state.horizon,
        "metric": output.metric,
        "unit": output.unit,
        "batch_execution_id": output.batch_execution_id,
        "variance_summary": output.variance_summary,
        "seasonality_notes": output.seasonality_notes,
        "driver_ids": [driver.driver_id for driver in output.drivers],
        "status": "completed_forecast_explanation_reference",
    }
    return body


def recall_prior_explanations(
    *,
    forecast_run_id: str,
    forecast_run: ForecastRun,
    top_k: int | None = None,
) -> str | None:
    return cognee_memory.recall_prior(
        dataset_name=_dataset_name(),
        query=_build_recall_query(forecast_run=forecast_run),
        case_id=forecast_run_id,
        top_k=top_k,
    )


def remember_explanation_outcome(state: ForecastState) -> None:
    if not enabled() or state.output is None:
        return
    payload = lifecycle.improve_memory_payload(
        dataset_name=_dataset_name(),
        case_id=state.forecast_run_id,
        agent_id=5,
        memory_type="episodic",
        source_label="Forecast explanation",
        content=_build_memory_content(state=state, output=state.output),
        approval_status=str(state.validation_status),
        lineage={"horizon": state.horizon},
        tags=["forecast", state.horizon],
        thread_id=state.thread_id,
    )
    lifecycle.remember_memory(payload)


def seed_forecast_memory(runs: list[tuple[str, Horizon]] | None = None) -> list[dict]:
    if not enabled():
        raise RuntimeError("COGNEE_ENABLED must be true to seed forecast memory")

    repository = create_forecast_repository()
    results: list[dict] = []

    for forecast_run_id, horizon in runs or list(DEFAULT_SEED_FORECAST_RUNS):
        forecast_run = repository.get_forecast_run(forecast_run_id, horizon)
        if forecast_run is None:
            results.append(
                {
                    "forecast_run_id": forecast_run_id,
                    "horizon": horizon,
                    "status": "missing",
                }
            )
            continue

        drivers = repository.get_drivers(forecast_run_id)
        residuals = [
            {
                "period": point.period,
                "forecast": point.forecast_value,
            }
            for point in repository.get_forecast_points(forecast_run_id)
        ]
        payload = lifecycle.improve_memory_payload(
            dataset_name=_dataset_name(),
            case_id=forecast_run_id,
            agent_id=5,
            memory_type="episodic",
            source_label="Forecast explanation",
            content={
                "case_id": forecast_run_id,
                "forecast_run_id": forecast_run_id,
                "horizon": horizon,
                "metric": forecast_run.metric,
                "batch_execution_id": forecast_run.batch_execution_id,
                "driver_ids": [driver.driver_id for driver in drivers],
                "residuals": residuals,
                "status": "seeded_forecast_explanation_reference",
            },
            approval_status="seeded_forecast_explanation_reference",
            lineage={"horizon": horizon},
            tags=["forecast", horizon],
            thread_id=None,
        )
        lifecycle.remember_memory(payload)
        results.append(
            {
                "forecast_run_id": forecast_run_id,
                "horizon": horizon,
                "status": "seeded",
                "driver_count": len(drivers),
            }
        )

    return results

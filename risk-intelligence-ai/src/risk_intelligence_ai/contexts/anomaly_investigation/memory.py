from __future__ import annotations

import json
import os

from risk_intelligence_ai.contexts.anomaly_investigation.domain.models import (
    AnomalyAnalysisOutput,
    AnomalyCase,
    BaselineComparison,
    EvidenceItem,
)
from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes._helpers import (
    BASELINE_COLUMNS,
    build_baseline_comparison,
    non_null_columns,
)
from risk_intelligence_ai.contexts.anomaly_investigation.tools.registry import run_evidence_tools
from risk_intelligence_ai.platform.cognee import lifecycle
from risk_intelligence_ai.platform.cognee import memory as cognee_memory
from risk_intelligence_ai.platform.storage.factory import create_case_repository

DEFAULT_SEED_CASE_IDS = ("case_001", "case_002")

enabled = cognee_memory.enabled


def _dataset_name() -> str:
    return os.environ.get("COGNEE_ANOMALY_DATASET_NAME", "anomaly_investigation")


def _build_recall_query(case: AnomalyCase) -> str:
    anomaly_feature = case.anomaly.feature if case.anomaly else None
    baselines = non_null_columns(case, BASELINE_COLUMNS)

    parts = [
        "Anomaly investigation context:",
        f"anomaly_score={case.anomaly_score}",
    ]
    if case.peer_segment:
        parts.append(f"peer_segment={case.peer_segment}")
    if anomaly_feature:
        parts.append(f"anomaly_feature={anomaly_feature}")
    if baselines:
        parts.append(f"baselines={list(baselines.keys())}")
    parts.append(f"exclude same case_id={case.case_id}")
    return ", ".join(parts)


def _build_memory_content(
    *,
    case: AnomalyCase,
    evidence_summary: str,
    baseline_comparison: dict,
    status: str,
    output: dict | None = None,
) -> dict:
    body: dict = {
        "case_id": case.case_id,
        "anomaly_score": case.anomaly_score,
        "peer_segment": case.peer_segment,
        "peer_median_daily": case.peer_median_daily,
        "peer_p95_daily": case.peer_p95_daily,
        "baselines": non_null_columns(case, BASELINE_COLUMNS),
        "anomaly": case.anomaly.model_dump() if case.anomaly else None,
        "baseline_comparison": baseline_comparison,
        "evidence_summary": evidence_summary,
        "status": status,
    }
    if output is not None:
        body["output"] = output
    return body


def recall_prior_anomalies(
    *,
    case_id: str,
    case: AnomalyCase,
    top_k: int | None = None,
) -> str | None:
    return cognee_memory.recall_prior(
        dataset_name=_dataset_name(),
        query=_build_recall_query(case),
        case_id=case_id,
        top_k=top_k,
    )


def remember_anomaly_outcome(
    *,
    case_id: str,
    case: AnomalyCase,
    evidence: list[EvidenceItem],
    baseline_comparison: BaselineComparison | None = None,
    output: AnomalyAnalysisOutput | None = None,
    status: str = "completed_anomaly_reference",
) -> None:
    if not enabled():
        return
    comparison = baseline_comparison or build_baseline_comparison(case)
    evidence_summary = json.dumps(
        [item.model_dump() for item in evidence],
        indent=2,
        default=str,
    )
    output_payload = output.model_dump() if output is not None else None
    payload = lifecycle.improve_memory_payload(
        dataset_name=_dataset_name(),
        case_id=case_id,
        agent_id=4,
        memory_type="episodic",
        source_label="Anomaly investigation",
        content=_build_memory_content(
            case=case,
            evidence_summary=evidence_summary,
            baseline_comparison=comparison.model_dump(),
            status=status,
            output=output_payload,
        ),
        approval_status=status,
        lineage={"case_id": case.case_id},
        tags=["anomaly", case.peer_segment or "unknown"],
        thread_id=getattr(output, "thread_id", None) if output is not None else None,
    )
    lifecycle.remember_memory(payload)


def remember_approved_draft(
    *,
    case_id: str,
    output: AnomalyAnalysisOutput,
) -> None:
    if not enabled():
        return
    repository = create_case_repository()
    case = AnomalyCase.model_validate(repository.get_anomaly_case(case_id))
    evidence = run_evidence_tools(case)
    baseline_comparison = build_baseline_comparison(case)
    remember_anomaly_outcome(
        case_id=case_id,
        case=case,
        evidence=evidence,
        baseline_comparison=baseline_comparison,
        output=output,
        status="approved_anomaly_reference",
    )


def seed_anomaly_memory(case_ids: list[str] | None = None) -> list[dict]:
    if not enabled():
        raise RuntimeError("COGNEE_ENABLED must be true to seed anomaly memory")

    repository = create_case_repository()
    results: list[dict] = []

    for case_id in case_ids or list(DEFAULT_SEED_CASE_IDS):
        case = AnomalyCase.model_validate(repository.get_anomaly_case(case_id))
        evidence = run_evidence_tools(case)
        baseline_comparison = build_baseline_comparison(case)
        remember_anomaly_outcome(
            case_id=case_id,
            case=case,
            evidence=evidence,
            baseline_comparison=baseline_comparison,
            status="seeded_anomaly_reference",
        )
        results.append({"case_id": case_id, "status": "seeded", "evidence_count": len(evidence)})

    return results

from __future__ import annotations

import json
import os

from risk_intelligence_ai.contexts.fraud_investigation.domain.models import (
    EvidenceItem,
    FraudAnalysisOutput,
    FraudCase,
)
from risk_intelligence_ai.contexts.fraud_investigation.graph.nodes._helpers import (
    BASELINE_COLUMNS,
    SHAP_COLUMNS,
    non_null_columns,
)
from risk_intelligence_ai.contexts.fraud_investigation.tools.registry import run_evidence_tools
from risk_intelligence_ai.platform.cognee import lifecycle
from risk_intelligence_ai.platform.cognee import memory as cognee_memory
from risk_intelligence_ai.platform.storage.factory import create_case_repository

DEFAULT_SEED_CASE_IDS = ("case_001", "case_002")

enabled = cognee_memory.enabled


def _dataset_name() -> str:
    return os.environ.get("COGNEE_DATASET_NAME", "fraud_investigation")


def _build_recall_query(case: FraudCase) -> str:
    rule_names = [hit.rule_name for hit in case.rule_hits]
    shap_features = list(non_null_columns(case, SHAP_COLUMNS).keys())
    anomaly_feature = case.anomaly.feature if case.anomaly else None

    parts = [
        "Fraud investigation context:",
        f"risk_tier={case.risk_tier}",
        f"fraud_score={case.fraud_score}",
        f"anomaly_score={case.anomaly_score}",
    ]
    if rule_names:
        parts.append(f"rules={rule_names}")
    if shap_features:
        parts.append(f"top_features={shap_features}")
    if anomaly_feature:
        parts.append(f"anomaly_feature={anomaly_feature}")
    parts.append(f"exclude same case_id={case.case_id}")
    return ", ".join(parts)


def _build_memory_content(
    *,
    case: FraudCase,
    evidence_summary: str,
    status: str,
    output: dict | None = None,
) -> dict:
    body: dict = {
        "case_id": case.case_id,
        "risk_tier": case.risk_tier,
        "fraud_score": case.fraud_score,
        "anomaly_score": case.anomaly_score,
        "rule_hits": [hit.model_dump() for hit in case.rule_hits],
        "shap": non_null_columns(case, SHAP_COLUMNS),
        "baselines": non_null_columns(case, BASELINE_COLUMNS),
        "anomaly": case.anomaly.model_dump() if case.anomaly else None,
        "evidence_summary": evidence_summary,
        "status": status,
    }
    if output is not None:
        body["output"] = output
    return body


def recall_prior_investigations(
    *,
    case_id: str,
    case: FraudCase,
    top_k: int | None = None,
) -> str | None:
    return cognee_memory.recall_prior(
        dataset_name=_dataset_name(),
        query=_build_recall_query(case),
        case_id=case_id,
        top_k=top_k,
    )


def remember_investigation_outcome(
    *,
    case_id: str,
    case: FraudCase,
    evidence: list[EvidenceItem],
    output: FraudAnalysisOutput | None = None,
    status: str = "completed_investigation_reference",
    thread_id: str | None = None,
) -> None:
    if not enabled():
        return
    evidence_summary = json.dumps(
        [item.model_dump() for item in evidence],
        indent=2,
        default=str,
    )
    output_payload = output.model_dump() if output is not None else None
    payload = lifecycle.improve_memory_payload(
        dataset_name=_dataset_name(),
        case_id=case_id,
        agent_id=3,
        memory_type="episodic",
        source_label="Fraud investigation",
        content=_build_memory_content(
            case=case,
            evidence_summary=evidence_summary,
            status=status,
            output=output_payload,
        ),
        approval_status=status,
        lineage={"case_id": case.case_id},
        tags=["fraud", case.risk_tier],
        thread_id=thread_id,
    )
    lifecycle.remember_memory(payload)


def remember_approved_draft(*, case_id: str, output: FraudAnalysisOutput) -> None:
    if not enabled():
        return
    repository = create_case_repository()
    case = FraudCase.model_validate(repository.get_fraud_case(case_id))
    evidence = run_evidence_tools(case)
    remember_investigation_outcome(
        case_id=case_id,
        case=case,
        evidence=evidence,
        output=output,
        status="approved_investigation_reference",
        thread_id=output.thread_id if hasattr(output, "thread_id") else None,
    )


def seed_investigation_memory(case_ids: list[str] | None = None) -> list[dict]:
    if not enabled():
        raise RuntimeError("COGNEE_ENABLED must be true to seed investigation memory")

    repository = create_case_repository()
    results: list[dict] = []

    for case_id in case_ids or list(DEFAULT_SEED_CASE_IDS):
        case = FraudCase.model_validate(repository.get_fraud_case(case_id))
        evidence = run_evidence_tools(case)
        remember_investigation_outcome(
            case_id=case_id,
            case=case,
            evidence=evidence,
            status="seeded_investigation_reference",
            thread_id=None,
        )
        results.append({"case_id": case_id, "status": "seeded", "evidence_count": len(evidence)})

    return results

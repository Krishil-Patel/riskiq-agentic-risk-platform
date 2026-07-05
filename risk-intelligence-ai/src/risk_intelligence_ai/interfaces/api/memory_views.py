from __future__ import annotations

from risk_intelligence_ai.app.bootstrap import get_container
from risk_intelligence_ai.contexts.anomaly_investigation import memory as anomaly_memory
from risk_intelligence_ai.contexts.forecast_explanation import memory as forecast_memory
from risk_intelligence_ai.contexts.fraud_investigation import memory as fraud_memory
from risk_intelligence_ai.contexts.reporting import memory as reporting_memory
from risk_intelligence_ai.platform.cognee.bootstrap import bootstrap_demo_datasets
from risk_intelligence_ai.platform.cognee.config import build_memory_status
from risk_intelligence_ai.platform.cognee.lifecycle import forget_memory, reset_demo_memory
from risk_intelligence_ai.platform.cognee.store import list_lifecycle_events


def list_memory_events(*, case_id: str | None = None, limit: int = 50) -> list[dict]:
    audit_events = get_container().audit_repository.list_memory_events(case_id=case_id, limit=limit)
    audit_events = [
        event
        for event in audit_events
        if not str(event.get("event_type", "")).endswith("_memory_remembered")
    ]
    lifecycle_events = list_lifecycle_events(case_id=case_id, limit=limit)
    combined = [*lifecycle_events, *audit_events]
    combined.sort(key=lambda item: str(item.get("timestamp", "")), reverse=True)
    return combined[:limit]


def seed_demo_memory(case_id: str = "case_001") -> dict:
    fraud_results = fraud_memory.seed_investigation_memory(case_ids=[case_id])
    anomaly_results = anomaly_memory.seed_anomaly_memory(case_ids=[case_id])
    forecast_results = forecast_memory.seed_forecast_memory()
    reporting_results = reporting_memory.seed_reporting_memory()
    reference_results = bootstrap_demo_datasets(case_id=case_id)
    return {
        "case_id": case_id,
        "fraud": fraud_results,
        "anomaly": anomaly_results,
        "forecast": forecast_results,
        "reporting": reporting_results,
        "reference": reference_results,
    }


def forget_demo_memory(
    *,
    dataset_name: str | None = None,
    case_id: str | None = None,
    memory_type: str | None = None,
    reason: str,
) -> dict:
    return forget_memory(
        dataset_name=dataset_name,
        case_id=case_id,
        memory_type=memory_type,
        reason=reason,
    )


def reset_memory() -> dict:
    return reset_demo_memory()

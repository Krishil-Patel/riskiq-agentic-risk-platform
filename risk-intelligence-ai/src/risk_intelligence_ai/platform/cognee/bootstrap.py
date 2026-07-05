from __future__ import annotations

import logging
import os

from risk_intelligence_ai.platform.cognee.config import dataset_registry
from risk_intelligence_ai.platform.cognee.lifecycle import seed_reference_dataset

logger = logging.getLogger(__name__)

_bootstrapped: set[str] = set()


def auto_bootstrap_enabled() -> bool:
    return os.environ.get("COGNEE_AUTO_BOOTSTRAP", "true").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def bootstrap_dataset(dataset_name: str, *, case_id: str = "case_001") -> bool:
    """Seed a missing Cognee dataset from SQLite demo data. Returns True if seed ran."""
    if dataset_name in _bootstrapped:
        return False

    registry = dataset_registry()
    fraud = registry["fraud_investigation"]
    anomaly = registry["anomaly_investigation"]
    forecast = registry["forecast_explanation"]
    reporting = registry["reporting_narrative"]
    ops_runbooks = registry["ops_runbooks"]
    feature_catalog = registry["feature_catalog"]
    customer_comms_policy = registry["customer_comms_policy"]
    model_standards = registry["model_standards"]
    workflow_guidance = registry["workflow_guidance"]
    reporting_guidance = registry["reporting_guidance"]

    try:
        if dataset_name == fraud:
            from risk_intelligence_ai.contexts.fraud_investigation import memory as fraud_memory

            fraud_memory.seed_investigation_memory(case_ids=[case_id])
        elif dataset_name == anomaly:
            from risk_intelligence_ai.contexts.anomaly_investigation import memory as anomaly_memory

            anomaly_memory.seed_anomaly_memory(case_ids=[case_id])
        elif dataset_name == forecast:
            from risk_intelligence_ai.contexts.forecast_explanation import memory as forecast_memory

            forecast_memory.seed_forecast_memory()
        elif dataset_name == reporting:
            from risk_intelligence_ai.contexts.reporting import memory as reporting_memory

            reporting_memory.seed_reporting_memory()
        elif dataset_name == ops_runbooks:
            from risk_intelligence_ai.platform.db.repositories.policy_repository import PolicyRepository

            policy = PolicyRepository().get_policy_text("batch_control_v1")
            seed_reference_dataset(
                dataset_name=ops_runbooks,
                case_id="ops_runbooks",
                agent_id=1,
                source_label="Operations runbook",
                entries=[{"policy_id": "batch_control_v1", "text": policy}],
            )
        elif dataset_name == feature_catalog:
            from risk_intelligence_ai.platform.db.repositories.feature_repository import FeatureRepository

            definitions = FeatureRepository().list_feature_definitions()
            seed_reference_dataset(
                dataset_name=feature_catalog,
                case_id="feature_catalog",
                agent_id=2,
                source_label="Feature catalog",
                entries=definitions,
            )
        elif dataset_name == customer_comms_policy:
            from risk_intelligence_ai.platform.db.repositories.policy_repository import PolicyRepository

            policy = PolicyRepository().get_policy_text("customer_comms_v1")
            seed_reference_dataset(
                dataset_name=customer_comms_policy,
                case_id="customer_comms_policy",
                agent_id=6,
                source_label="Customer communication policy",
                entries=[{"policy_id": "customer_comms_v1", "text": policy}],
            )
        elif dataset_name == model_standards:
            from risk_intelligence_ai.platform.db.repositories.policy_repository import PolicyRepository

            policy = PolicyRepository().get_policy_text("model_validation_v1")
            seed_reference_dataset(
                dataset_name=model_standards,
                case_id="model_standards",
                agent_id=8,
                source_label="Model standards",
                entries=[{"policy_id": "model_validation_v1", "text": policy}],
            )
        elif dataset_name == workflow_guidance:
            from risk_intelligence_ai.platform.db.repositories.policy_repository import PolicyRepository

            policy = PolicyRepository().get_policy_text("workflow_coordinator_v1")
            seed_reference_dataset(
                dataset_name=workflow_guidance,
                case_id="workflow_guidance",
                agent_id=7,
                source_label="Workflow guidance",
                entries=[{"policy_id": "workflow_coordinator_v1", "text": policy}],
            )
        elif dataset_name == reporting_guidance:
            from risk_intelligence_ai.platform.db.repositories.policy_repository import PolicyRepository

            policy = PolicyRepository().get_policy_text("reporting_v1")
            seed_reference_dataset(
                dataset_name=reporting_guidance,
                case_id="reporting_guidance",
                agent_id=9,
                source_label="Reporting guidance",
                entries=[{"policy_id": "reporting_v1", "text": policy}],
            )
        else:
            # workflow_coordination and customer_communication are populated on approve only.
            return False
    except Exception as exc:
        logger.warning("Cognee bootstrap failed for dataset %s: %s", dataset_name, exc)
        return False

    _bootstrapped.add(dataset_name)
    logger.info("Cognee bootstrapped dataset %s from SQLite (case_id=%s)", dataset_name, case_id)
    return True


def bootstrap_demo_datasets(case_id: str = "case_001") -> dict[str, str]:
    """Seed reference-memory demo datasets. Used by seed-demo endpoint and optional startup."""
    results: dict[str, str] = {}
    for key in (
        "ops_runbooks",
        "feature_catalog",
        "customer_comms_policy",
        "model_standards",
        "workflow_guidance",
        "reporting_guidance",
    ):
        name = dataset_registry()[key]
        if bootstrap_dataset(name, case_id=case_id):
            results[name] = "seeded"
        else:
            results[name] = "skipped_or_failed"
    return results

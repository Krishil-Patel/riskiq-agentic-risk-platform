from __future__ import annotations

import os
from typing import Any

from risk_intelligence_ai.platform.cognee import memory as cognee_memory
from risk_intelligence_ai.platform.cognee.store import list_memory_entries


def dataset_registry() -> dict[str, str]:
    return {key: str(value["name"]) for key, value in dataset_details().items()}


def dataset_details() -> dict[str, dict[str, Any]]:
    return {
        "fraud_investigation": {
            "name": os.environ.get("COGNEE_DATASET_NAME", "fraud_investigation"),
            "memory_type": "episodic",
            "authoritative_source": "sqlite",
            "retrieval_backend": "cognee",
            "implemented": True,
            "agents": [3],
            "writable": True,
            "seed_mode": "demo",
        },
        "anomaly_investigation": {
            "name": os.environ.get("COGNEE_ANOMALY_DATASET_NAME", "anomaly_investigation"),
            "memory_type": "episodic",
            "authoritative_source": "sqlite",
            "retrieval_backend": "cognee",
            "implemented": True,
            "agents": [4],
            "writable": True,
            "seed_mode": "demo",
        },
        "workflow_coordination": {
            "name": os.environ.get("COGNEE_WORKFLOW_MEMORY_DATASET", "workflow_coordination"),
            "memory_type": "episodic",
            "authoritative_source": "sqlite",
            "retrieval_backend": "cognee",
            "implemented": True,
            "agents": [7],
            "writable": True,
            "seed_mode": "runtime",
        },
        "customer_communication": {
            "name": os.environ.get("COGNEE_CUSTOMER_COMM_DATASET", "customer_communication"),
            "memory_type": "episodic",
            "authoritative_source": "sqlite",
            "retrieval_backend": "cognee",
            "implemented": True,
            "agents": [6],
            "writable": True,
            "seed_mode": "runtime",
        },
        "forecast_explanation": {
            "name": os.environ.get("COGNEE_FORECAST_DATASET", "forecast_explanation"),
            "memory_type": "episodic",
            "authoritative_source": "sqlite",
            "retrieval_backend": "cognee",
            "implemented": True,
            "agents": [5],
            "writable": True,
            "seed_mode": "demo",
        },
        "reporting_narrative": {
            "name": os.environ.get("COGNEE_REPORTING_DATASET", "reporting_narrative"),
            "memory_type": "episodic",
            "authoritative_source": "sqlite",
            "retrieval_backend": "cognee",
            "implemented": True,
            "agents": [9],
            "writable": True,
            "seed_mode": "demo",
        },
        "ops_runbooks": {
            "name": "ops_runbooks",
            "memory_type": "reference",
            "authoritative_source": "policy_repository",
            "retrieval_backend": "cognee",
            "implemented": True,
            "agents": [1],
            "writable": False,
            "seed_mode": "demo",
        },
        "feature_catalog": {
            "name": "feature_catalog",
            "memory_type": "reference",
            "authoritative_source": "sqlite",
            "retrieval_backend": "cognee",
            "implemented": True,
            "agents": [2],
            "writable": False,
            "seed_mode": "demo",
        },
        "customer_comms_policy": {
            "name": "customer_comms_policy",
            "memory_type": "reference",
            "authoritative_source": "policy_repository",
            "retrieval_backend": "cognee",
            "implemented": True,
            "agents": [6],
            "writable": False,
            "seed_mode": "demo",
        },
        "model_standards": {
            "name": "model_standards",
            "memory_type": "reference",
            "authoritative_source": "policy_repository",
            "retrieval_backend": "cognee",
            "implemented": True,
            "agents": [8],
            "writable": False,
            "seed_mode": "demo",
        },
        "workflow_guidance": {
            "name": "workflow_guidance",
            "memory_type": "reference",
            "authoritative_source": "policy_repository",
            "retrieval_backend": "cognee",
            "implemented": True,
            "agents": [7],
            "writable": False,
            "seed_mode": "demo",
        },
        "reporting_guidance": {
            "name": "reporting_guidance",
            "memory_type": "reference",
            "authoritative_source": "policy_repository",
            "retrieval_backend": "cognee",
            "implemented": True,
            "agents": [9],
            "writable": False,
            "seed_mode": "demo",
        },
    }


def build_memory_status() -> dict:
    details = dataset_details()
    all_dataset_names = {str(value["name"]) for value in details.values()}
    demo_seedable_names = {
        str(value["name"])
        for value in details.values()
        if str(value.get("seed_mode", "demo")) == "demo"
    }
    runtime_generated_names = all_dataset_names - demo_seedable_names
    seeded_entries = [entry for entry in list_memory_entries() if entry.get("status") != "forgotten"]
    seeded_dataset_names = {
        str(entry.get("dataset_name"))
        for entry in seeded_entries
        if entry.get("dataset_name")
    }
    demo_seeded_names = seeded_dataset_names & demo_seedable_names
    runtime_seeded_names = seeded_dataset_names & runtime_generated_names
    return {
        "enabled": cognee_memory.enabled(),
        "recall_top_k": cognee_memory.recall_top_k(),
        "memory_context_max_chars": cognee_memory.memory_context_max_chars(),
        "storage_path": None,
        "datasets": dataset_registry(),
        "dataset_details": details,
        "seeded": len(demo_seedable_names) > 0 and len(demo_seeded_names) >= len(demo_seedable_names),
        "seeded_count": len(demo_seeded_names),
        "seeded_total": len(demo_seedable_names),
        "runtime_seeded_count": len(runtime_seeded_names),
        "runtime_seeded_total": len(runtime_generated_names),
        "fully_populated": len(all_dataset_names) > 0 and len(seeded_dataset_names) >= len(all_dataset_names),
    }

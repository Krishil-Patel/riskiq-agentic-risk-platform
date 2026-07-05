from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import risk_intelligence_ai.app.settings  # noqa: F401 — load .env

from risk_intelligence_ai.app.dependency_container import DependencyContainer


@lru_cache
def get_container(db_path: Path | None = None) -> DependencyContainer:
    return DependencyContainer(db_path=db_path)


def get_fraud_graph():
    return get_container().get_fraud_graph()


def get_batch_control_graph():
    return get_container().get_batch_control_graph()


def get_feature_analysis_graph():
    return get_container().get_feature_analysis_graph()


def get_model_validation_graph():
    return get_container().get_model_validation_graph()


def get_anomaly_graph():
    return get_container().get_anomaly_graph()


def get_workflow_graph():
    return get_container().get_workflow_graph()


def get_customer_comm_graph():
    return get_container().get_customer_comm_graph()


def get_forecast_graph():
    return get_container().get_forecast_graph()


def get_reporting_graph():
    return get_container().get_reporting_graph()


def reset_bootstrap() -> None:
    get_container.cache_clear()

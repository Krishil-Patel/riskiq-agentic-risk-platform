from __future__ import annotations

from collections.abc import Callable
from typing import Any

from langchain_core.runnables import Runnable

_fraud_graph_getter: Callable[[], Any] | None = None
_anomaly_graph_getter: Callable[[], Any] | None = None
_fraud_adapter_graph: Runnable | None = None
_anomaly_adapter_graph: Runnable | None = None


def set_upstream_graphs(
    *,
    fraud_graph_getter,
    anomaly_graph_getter,
) -> None:
    global _fraud_graph_getter, _anomaly_graph_getter, _fraud_adapter_graph, _anomaly_adapter_graph
    _fraud_graph_getter = fraud_graph_getter
    _anomaly_graph_getter = anomaly_graph_getter
    _fraud_adapter_graph = None
    _anomaly_adapter_graph = None


def get_fraud_graph_getter() -> Callable[[], Any]:
    if _fraud_graph_getter is None:
        raise RuntimeError("Workflow upstream graphs are not configured")
    return _fraud_graph_getter


def get_anomaly_graph_getter() -> Callable[[], Any]:
    if _anomaly_graph_getter is None:
        raise RuntimeError("Workflow upstream graphs are not configured")
    return _anomaly_graph_getter


def get_fraud_adapter_graph() -> Runnable:
    global _fraud_adapter_graph
    if _fraud_adapter_graph is None:
        if _fraud_graph_getter is None:
            raise RuntimeError("Workflow upstream graphs are not configured")
        from risk_intelligence_ai.contexts.case_workflow.agents.subagents.fraud_adapter import (
            build_fraud_adapter_graph,
        )

        _fraud_adapter_graph = build_fraud_adapter_graph(graph_getter=_fraud_graph_getter)
    return _fraud_adapter_graph


def get_anomaly_adapter_graph() -> Runnable:
    global _anomaly_adapter_graph
    if _anomaly_adapter_graph is None:
        if _anomaly_graph_getter is None:
            raise RuntimeError("Workflow upstream graphs are not configured")
        from risk_intelligence_ai.contexts.case_workflow.agents.subagents.anomaly_adapter import (
            build_anomaly_adapter_graph,
        )

        _anomaly_adapter_graph = build_anomaly_adapter_graph(graph_getter=_anomaly_graph_getter)
    return _anomaly_adapter_graph


def reset_coordinator_deps() -> None:
    global _fraud_graph_getter, _anomaly_graph_getter, _fraud_adapter_graph, _anomaly_adapter_graph
    _fraud_graph_getter = None
    _anomaly_graph_getter = None
    _fraud_adapter_graph = None
    _anomaly_adapter_graph = None

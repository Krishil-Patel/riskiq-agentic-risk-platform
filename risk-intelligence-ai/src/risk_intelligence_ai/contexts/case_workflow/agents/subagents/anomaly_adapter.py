from __future__ import annotations

from collections.abc import Callable
from typing import Any

from langchain_core.runnables import Runnable

from risk_intelligence_ai.contexts.anomaly_investigation.graph.state import AnomalyState
from risk_intelligence_ai.contexts.case_workflow.agents.subagents._bridge import (
    build_upstream_adapter_graph,
)


def build_anomaly_adapter_graph(*, graph_getter: Callable[[], Any]) -> Runnable:
    return build_upstream_adapter_graph(
        suffix="anomaly",
        graph_getter=graph_getter,
        state_cls=AnomalyState,
    )

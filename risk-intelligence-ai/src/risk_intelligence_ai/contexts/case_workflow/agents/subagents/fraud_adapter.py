from __future__ import annotations

from collections.abc import Callable
from typing import Any

from langchain_core.runnables import Runnable

from risk_intelligence_ai.contexts.case_workflow.agents.subagents._bridge import (
    build_upstream_adapter_graph,
)
from risk_intelligence_ai.contexts.fraud_investigation.graph.state import FraudState


def build_fraud_adapter_graph(*, graph_getter: Callable[[], Any]) -> Runnable:
    return build_upstream_adapter_graph(
        suffix="fraud",
        graph_getter=graph_getter,
        state_cls=FraudState,
    )

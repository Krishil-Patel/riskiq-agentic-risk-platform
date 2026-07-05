from __future__ import annotations

from risk_intelligence_ai.contexts.batch_control.graph.nodes._deps import get_batch_control_repository
from risk_intelligence_ai.shared.security.tool_allowlist import is_batch_control_tool_allowed


def get_batch_execution(execution_id: str) -> dict | None:
    if not is_batch_control_tool_allowed("get_batch_execution"):
        raise PermissionError("Tool get_batch_execution not allowed")
    return get_batch_control_repository().get_batch_execution(execution_id)


def get_dq_rule_results(execution_id: str) -> list[dict]:
    if not is_batch_control_tool_allowed("get_dq_rule_results"):
        raise PermissionError("Tool get_dq_rule_results not allowed")
    return get_batch_control_repository().get_dq_rule_results(execution_id)


def get_dq_metrics(execution_id: str) -> dict:
    if not is_batch_control_tool_allowed("get_dq_metrics"):
        raise PermissionError("Tool get_dq_metrics not allowed")
    return get_batch_control_repository().get_dq_metrics(execution_id)

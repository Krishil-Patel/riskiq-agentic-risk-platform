from __future__ import annotations

from risk_intelligence_ai.contexts.reporting.graph.nodes._audit import REPORTING_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.reporting.graph.nodes._deps import get_audit_logger, get_report_repository
from risk_intelligence_ai.shared.security.tool_allowlist import is_reporting_tool_allowed


def get_metric_definitions(report_id: str) -> list[dict]:
    if not is_reporting_tool_allowed("get_metric_definitions"):
        raise PermissionError("get_metric_definitions is not allowlisted")

    definitions = get_report_repository().get_metric_definitions(report_id)

    get_audit_logger().log(
        REPORTING_AUDIT_CASE_ID,
        "reporting_tool",
        payload={
            "tool": "get_metric_definitions",
            "report_id": report_id,
            "definition_count": len(definitions),
        },
    )
    return definitions

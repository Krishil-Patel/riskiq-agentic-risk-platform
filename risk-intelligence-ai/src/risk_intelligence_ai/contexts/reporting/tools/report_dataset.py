from __future__ import annotations

from risk_intelligence_ai.contexts.reporting.graph.nodes._audit import REPORTING_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.reporting.graph.nodes._deps import get_audit_logger, get_report_repository
from risk_intelligence_ai.shared.security.tool_allowlist import is_reporting_tool_allowed


def get_report_dataset(report_id: str) -> dict:
    if not is_reporting_tool_allowed("get_report_dataset"):
        raise PermissionError("get_report_dataset is not allowlisted")

    dataset = get_report_repository().get_report_dataset(report_id)
    if dataset is None:
        raise ValueError(f"Report dataset not found: {report_id}")

    get_audit_logger().log(
        REPORTING_AUDIT_CASE_ID,
        "reporting_tool",
        payload={"tool": "get_report_dataset", "report_id": report_id},
    )
    return dataset

from __future__ import annotations

from dataclasses import dataclass

from risk_intelligence_ai.contexts.reporting.tools import metric_definitions, report_dataset
from risk_intelligence_ai.shared.security.tool_allowlist import is_reporting_tool_allowed

REPORTING_TOOL_ORDER: tuple[str, ...] = (
    "get_report_dataset",
    "get_metric_definitions",
)


@dataclass(frozen=True)
class ReportToolContext:
    report_dataset: dict
    metric_definitions: list[dict]


def load_report_context(report_id: str) -> ReportToolContext:
    for name in REPORTING_TOOL_ORDER:
        if not is_reporting_tool_allowed(name):
            raise PermissionError(f"{name} is not allowlisted")

    dataset = report_dataset.get_report_dataset(report_id)
    definitions = metric_definitions.get_metric_definitions(report_id)
    return ReportToolContext(report_dataset=dataset, metric_definitions=definitions)

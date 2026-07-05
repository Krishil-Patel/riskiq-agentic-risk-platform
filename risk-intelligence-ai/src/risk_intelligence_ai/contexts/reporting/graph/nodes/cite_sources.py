from risk_intelligence_ai.contexts.reporting.graph.nodes._audit import REPORTING_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.reporting.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.reporting.graph.nodes._helpers import build_cited_datasets
from risk_intelligence_ai.contexts.reporting.graph.state import ReportingState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def cite_sources(state: ReportingState) -> ReportingState:
    if blocking_error(state):
        return state

    if state.report_dataset is None:
        return state.model_copy(update={"data_error": "Missing report dataset for citation"})

    cited_datasets = build_cited_datasets(state.report_dataset)

    get_audit_logger().log(
        REPORTING_AUDIT_CASE_ID,
        "cite_sources",
        payload={
            "run_id": state.run_id,
            "report_id": state.report_id,
            "cited_datasets": cited_datasets,
        },
    )

    return state.model_copy(update={"cited_datasets": cited_datasets})

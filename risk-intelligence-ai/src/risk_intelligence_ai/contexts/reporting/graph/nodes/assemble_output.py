from risk_intelligence_ai.contexts.reporting.graph.nodes._helpers import (
    build_fallback_output,
    merge_draft_with_citations,
)
from risk_intelligence_ai.contexts.reporting.graph.state import ReportingState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def assemble_output(state: ReportingState) -> ReportingState:
    if blocking_error(state) and state.report_dataset is None:
        return state

    if state.use_fallback or state.narrative_draft is None:
        output = build_fallback_output(state)
        return state.model_copy(update={"output": output})

    output = merge_draft_with_citations(state, draft=state.narrative_draft)
    return state.model_copy(update={"output": output})

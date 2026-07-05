from risk_intelligence_ai.contexts.fraud_investigation import memory as investigation_memory
from risk_intelligence_ai.contexts.fraud_investigation.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.fraud_investigation.graph.state import FraudState
from risk_intelligence_ai.contexts.fraud_investigation.tools.registry import run_evidence_tools
from risk_intelligence_ai.platform.cognee.recall import attach_memory_context
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def assemble_evidence(state: FraudState) -> FraudState:
    if blocking_error(state):
        return state

    if state.case is None:
        return state

    case = state.case
    evidence = run_evidence_tools(case, audit_logger=get_audit_logger())
    updated = state.model_copy(update={"evidence": evidence})

    if not investigation_memory.enabled():
        return updated

    return attach_memory_context(
        state,
        updated=updated,
        recall_fn=lambda: investigation_memory.recall_prior_investigations(
            case_id=state.case_id,
            case=case,
        ),
        audit_event="fraud_memory_recalled",
        warning_prefix="Cognee recall skipped",
        get_audit_logger=get_audit_logger,
    )

from risk_intelligence_ai.contexts.anomaly_investigation import memory as anomaly_memory
from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes._helpers import (
    build_baseline_comparison,
)
from risk_intelligence_ai.contexts.anomaly_investigation.graph.state import AnomalyState
from risk_intelligence_ai.contexts.anomaly_investigation.tools.registry import run_evidence_tools
from risk_intelligence_ai.platform.cognee.recall import attach_memory_context
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def compare_peer(state: AnomalyState) -> AnomalyState:
    if blocking_error(state):
        return state

    if state.case is None:
        return state

    case = state.case
    evidence = run_evidence_tools(case, audit_logger=get_audit_logger())
    updated = state.model_copy(
        update={
            "evidence": evidence,
            "baseline_comparison": build_baseline_comparison(case),
        }
    )

    if not anomaly_memory.enabled():
        return updated

    return attach_memory_context(
        state,
        updated=updated,
        recall_fn=lambda: anomaly_memory.recall_prior_anomalies(
            case_id=state.case_id,
            case=case,
        ),
        audit_event="anomaly_memory_recalled",
        warning_prefix="Cognee recall skipped",
        get_audit_logger=get_audit_logger,
    )

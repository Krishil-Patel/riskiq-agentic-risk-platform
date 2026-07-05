from risk_intelligence_ai.contexts.anomaly_investigation.domain.models import AnomalyAnalysisOutput
from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes._helpers import (
    build_fallback_explanation,
    evidence_items_from_evidence,
)
from risk_intelligence_ai.contexts.anomaly_investigation.graph.state import AnomalyState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def assemble_output(state: AnomalyState) -> AnomalyState:
    if blocking_error(state) and not state.evidence:
        return state

    if state.use_fallback or not state.explanation:
        evidence_items = state.evidence_items or evidence_items_from_evidence(state.evidence)
        explanation = state.explanation or build_fallback_explanation(state)
        likely_cause_class = state.likely_cause_class or "insufficient_evidence"
        confidence_qualitative = state.confidence_qualitative or "low"
    else:
        evidence_items = state.evidence_items
        explanation = state.explanation or ""
        likely_cause_class = state.likely_cause_class or "insufficient_evidence"
        confidence_qualitative = state.confidence_qualitative or "low"

    output = AnomalyAnalysisOutput(
        explanation=explanation,
        likely_cause_class=likely_cause_class,
        confidence_qualitative=confidence_qualitative,
        evidence=evidence_items,
    )

    return state.model_copy(
        update={
            "explanation": explanation,
            "likely_cause_class": likely_cause_class,
            "confidence_qualitative": confidence_qualitative,
            "evidence_items": evidence_items,
            "output": output,
        }
    )

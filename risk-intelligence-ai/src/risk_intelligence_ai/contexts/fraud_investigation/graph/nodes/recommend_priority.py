from risk_intelligence_ai.contexts.fraud_investigation.domain.models import FraudAnalysisOutput
from risk_intelligence_ai.contexts.fraud_investigation.graph.nodes._helpers import (
    factors_from_evidence,
    score_to_tier,
)
from risk_intelligence_ai.contexts.fraud_investigation.graph.state import FraudState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def recommend_priority(state: FraudState) -> FraudState:
    if blocking_error(state) and not state.evidence:
        return state

    fraud_score = state.case.fraud_score if state.case else 0.0
    anomaly_score = state.case.anomaly_score if state.case else 0.0
    rule_count = len(state.case.rule_hits) if state.case else 0
    priority = score_to_tier(fraud_score)

    if state.use_fallback or not state.draft_narrative:
        factors = state.contributing_factors or factors_from_evidence(state.evidence)
        summary = state.summary or (
            f"""Evidence-based summary for case {state.case_id}. Fraud score {fraud_score:.2f}, anomaly score {anomaly_score:.2f}. {rule_count} rules triggered. Advisory only — analyst review required."""
        )
        narrative = state.draft_narrative or (
            f"""STRUCTURED EVIDENCE BUNDLE (fallback mode):
                - Fraud score: {fraud_score:.2f} (evidences-scores)
                - Anomaly score: {anomaly_score:.2f}
                - Rules triggered: {rule_count}
                Recommended priority (advisory): {priority}"""
        )
    else:
        factors = state.contributing_factors
        summary = state.summary or ""
        narrative = state.draft_narrative or ""

    output = FraudAnalysisOutput(
        summary=summary,
        contributing_factors=factors,
        draft_narrative=narrative,
        recommended_priority=priority,
    )

    return state.model_copy(
        update={
            "recommended_priority": priority,
            "summary": summary,
            "contributing_factors": factors,
            "draft_narrative": narrative,
            "output": output,
        }
    )

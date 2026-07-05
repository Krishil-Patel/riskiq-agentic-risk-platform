from __future__ import annotations

from risk_intelligence_ai.shared.policies.no_determination import BANNED_PHRASES

_DEFAULT_POLICIES: dict[str, str] = {
    "batch_control_v1": """Operational runbook guidance for batch-control incidents:
- Keep the batch on hold until failed DQ controls are investigated and the affected datasets are reconciled.
- Distinguish root-cause hypothesis from confirmed remediation status.
- Recommend replay, quarantine, or backfill actions only when they match the failed stage and impacted datasets.
- Escalate when critical controls fail or downstream model inputs would become untrustworthy.""",
    "fraud_narrative_v1": f"""Compliance requirements for fraud narrative drafts:
- Do not make final fraud determinations or payment decisions.
- Every contributing factor must cite an exact evidence id from the provided list.
- Use cautious, analyst-review language only.
- Never use these phrases: {', '.join(BANNED_PHRASES)}.""",
    "anomaly_explanation_v1": f"""Compliance requirements for anomaly explanations:
- Explain why behavior is unusual using only provided baselines, peer stats, and evidence.
- Present hypotheses, not conclusions. Do not declare fraud.
- Every evidence item must cite an exact evidence id from the provided list.
- Include data-quality or operational-error alternatives when evidence is weak.
- Use cautious, analyst-review language only.
- Never use these phrases: {', '.join(BANNED_PHRASES)}.""",
    "workflow_coordinator_v1": f"""Compliance requirements for workflow coordination summaries:
- Summarize routing, missing evidence, and escalations only from provided context.
- Do not adjudicate fraud outcomes or approve/decline payments.
- Use cautious, analyst-review language only.
- Never use these phrases: {', '.join(BANNED_PHRASES)}.""",
    "customer_comms_v1": f"""Compliance requirements for customer communication drafts:
- Use only the approved template and allowed placeholders.
- Explain activity in plain, empathetic language without accusations.
- Never reveal rules, thresholds, risk indicators, model logic, or other-customer data.
- Do not state unverified conclusions or make final fraud determinations.
- Minimize PII and never include internal identifiers in customer-visible text.
- Produce a draft only; never send or imply that a message was dispatched.
- Never use these phrases: {', '.join(BANNED_PHRASES)}.""",
    "feature_analysis_v1": """Feature-governance guidance for drift documentation:
- Ground documentation in computed drift metrics, null-rate deltas, and catalog definitions only.
- Call out ownership, downstream impact, and monitoring implications for any drifted feature.
- Distinguish data-quality issues from population drift when recommending action.
- Do not invent threshold rationale beyond the supplied metrics and approved catalog definitions.""",
    "forecast_explanation_v1": """Compliance requirements for forecast explanations:
- Use only authoritative forecast, actual, and driver attribution values provided.
- Do not re-forecast, project future values, or invent numbers.
- Every driver summary must reference an exact driver_id from the provided attributions.
- Attributed variance values must match authoritative driver data.
- Use advisory reporting language only; this is not a published report.
- Never use phrases such as: we forecast, projected to, will reach, expected to hit.""",
    "model_validation_v1": """Model-risk review guidance for validation evidence:
- Base every recommendation on approved thresholds, evaluation metrics, and documented feature-drift flags.
- Treat failed controls as explicit review gates; do not imply production promotion.
- Highlight documentation gaps, monitoring prerequisites, and approval dependencies when evidence is incomplete.
- Keep the recommendation advisory until model-risk review is complete.""",
    "reporting_v1": """Compliance requirements for management reporting narratives:
- Use only authoritative report dataset values provided.
- Do not recompute metrics or invent numbers.
- Every figure must map to a dataset and reporting period.
- cited_datasets must include all required source datasets.
- Produce draft commentary for reporting-owner review only; this is not published until approved.
- Never use phrases such as: we forecast, projected to, will reach, expected to hit.""",
}


class PolicyRepository:
    def get_policy_text(self, policy_id: str) -> str:
        return _DEFAULT_POLICIES.get(policy_id, "")

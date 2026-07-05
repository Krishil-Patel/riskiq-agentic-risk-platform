from risk_intelligence_ai.contexts.fraud_investigation.domain.models import (
    ContributingFactor,
    EvidenceItem,
    FraudCase,
    RiskTier,
)
from risk_intelligence_ai.shared.domain.case_columns import BASELINE_COLUMNS, non_null_columns

SHAP_COLUMNS = (
    "shap_velocity_24h",
    "shap_new_device",
    "shap_amount_zscore",
    "shap_geo_distance_km",
    "shap_merchant_category_mismatch",
)

def score_to_tier(fraud_score: float) -> RiskTier:
    if fraud_score >= 0.9:
        return "Tier4"
    if fraud_score >= 0.75:
        return "Tier3"
    if fraud_score >= 0.5:
        return "Tier2"
    return "Tier1"


def factors_from_evidence(evidence: list[EvidenceItem]) -> list[ContributingFactor]:
    return [
        ContributingFactor(
            factor=item.kind,
            source=item.source,
            citation=item.id,
        )
        for item in evidence
    ]

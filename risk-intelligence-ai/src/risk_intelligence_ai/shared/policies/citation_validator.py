from risk_intelligence_ai.contexts.anomaly_investigation.domain.models import AnomalyEvidenceItem
from risk_intelligence_ai.contexts.fraud_investigation.domain.models import ContributingFactor


def validate_citations(
    factors: list[ContributingFactor],
    evidence_ids: set[str],
) -> list[str]:
    missing = []
    for factor in factors:
        if factor.citation not in evidence_ids:
            missing.append(factor.citation)
    return missing


def validate_anomaly_citations(
    items: list[AnomalyEvidenceItem],
    evidence_ids: set[str],
) -> list[str]:
    missing = []
    for item in items:
        if item.citation not in evidence_ids:
            missing.append(item.citation)
    return missing

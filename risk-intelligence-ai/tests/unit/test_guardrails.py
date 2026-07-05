from risk_intelligence_ai.contexts.fraud_investigation.domain.models import ContributingFactor
from risk_intelligence_ai.shared.policies.citation_validator import validate_citations
from risk_intelligence_ai.shared.policies.no_determination import check_banned_phrases
from risk_intelligence_ai.shared.security.pii_redactor import mask_pii_dict


def test_check_banned_phrases_detects_violations():
    matches = check_banned_phrases("This is fraud confirmed by review")
    assert "fraud confirmed" in matches


def test_check_banned_phrases_clean_text():
    assert check_banned_phrases("Unusual activity requires analyst review") == []


def test_mask_pii_dict_masks_sensitive_keys():
    masked = mask_pii_dict({"entity_id": "cust_8821", "amount": 100.0})
    assert masked["entity_id"] != "cust_8821"
    assert masked["amount"] == 100.0


def test_validate_citations_flags_missing():
    factors = [
        ContributingFactor(factor="scores", source="score", citation="evidences-scores"),
        ContributingFactor(factor="shap", source="shap", citation="missing-id"),
    ]
    missing = validate_citations(factors, {"evidences-scores"})
    assert missing == ["missing-id"]


def test_validate_anomaly_citations_flags_missing():
    from risk_intelligence_ai.contexts.anomaly_investigation.domain.models import (
        AnomalyEvidenceItem,
    )
    from risk_intelligence_ai.shared.policies.citation_validator import (
        validate_anomaly_citations,
    )

    items = [
        AnomalyEvidenceItem(
            evidence_type="baseline_comparison",
            feature="txn_amount_daily",
            observation="Above baseline.",
            citation="evidences-baselines",
        ),
        AnomalyEvidenceItem(
            evidence_type="peer_comparison",
            feature="peer_stats",
            observation="Above peer range.",
            citation="missing-id",
        ),
    ]
    missing = validate_anomaly_citations(items, {"evidences-baselines"})
    assert missing == ["missing-id"]

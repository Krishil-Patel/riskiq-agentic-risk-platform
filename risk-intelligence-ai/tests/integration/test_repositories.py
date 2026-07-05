from risk_intelligence_ai.contexts.anomaly_investigation.domain.models import AnomalyCase
from risk_intelligence_ai.platform.db.repositories.case_repository import CaseRepository
from risk_intelligence_ai.platform.db.repositories.draft_repository import DraftRepository


def test_case_repository_loads_seeded_case(tmp_db):
    repo = CaseRepository(tmp_db["db_path"])
    case = repo.get_fraud_case("case_001")
    assert case["case_id"] == "case_001"
    assert case["customer_first_name"] == "Jordan"
    assert case["customer_last_name"] == "Miller"
    assert case["customer_email"] == "jordan.miller@example.com"
    assert case["fraud_score"] == 0.91
    assert len(case["rule_hits"]) == 2
    assert case["anomaly"] is not None


def test_case_repository_loads_anomaly_case(tmp_db):
    repo = CaseRepository(tmp_db["db_path"])
    case = repo.get_anomaly_case("case_001")
    anomaly_case = AnomalyCase.model_validate(case)

    assert anomaly_case.case_id == "case_001"
    assert anomaly_case.entity_id == "cust_8821"
    assert anomaly_case.batch_execution_id == "batch_2025-06-18"
    assert anomaly_case.anomaly_score == 0.78
    assert anomaly_case.peer_segment == "retail_mobile"
    assert anomaly_case.peer_median_daily == 380.0
    assert anomaly_case.peer_p95_daily == 720.0
    assert anomaly_case.anomaly is not None
    assert anomaly_case.anomaly.alert_id == "anom_441"
    assert len(anomaly_case.customer_history) == 3


def test_draft_repository_round_trip(tmp_db):
    repo = DraftRepository(tmp_db["db_path"])
    output = {
        "summary": "test summary",
        "draft_narrative": "test narrative",
        "recommended_priority": "Tier3",
        "contributing_factors": [],
        "non_authoritative": True,
        "review_status": "approved",
    }
    repo.save_fraud_draft("case_001", output)
    loaded = repo.get_fraud_draft("case_001")
    assert loaded["summary"] == "test summary"


def test_draft_repository_anomaly_round_trip(tmp_db):
    repo = DraftRepository(tmp_db["db_path"])
    output = {
        "explanation": "test explanation",
        "likely_cause_class": "mixed_signals",
        "confidence_qualitative": "medium",
        "evidence": [],
        "non_authoritative": True,
        "review_status": "approved",
        "limitations": ["This is an advisory explanation."],
    }
    repo.save_anomaly_draft("case_001", output)
    loaded = repo.get_anomaly_draft("case_001")
    assert loaded["explanation"] == "test explanation"


def test_case_repository_loads_workflow_case(tmp_db):
    repo = CaseRepository(tmp_db["db_path"])
    case = repo.get_workflow_case("case_001")
    assert case["case_id"] == "case_001"
    assert case["sla_tier"] == "Tier3"
    assert case["evidence_status"] == "missing"
    assert case["sla_due_at"] == "2025-06-19T14:00:00Z"

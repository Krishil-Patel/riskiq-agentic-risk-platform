from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

from risk_intelligence_ai.platform.langgraph.checkpointer import _checkpoint_serde


def test_checkpoint_serde_registers_fraud_and_anomaly_domain_models() -> None:
    serde = _checkpoint_serde()
    assert isinstance(serde, JsonPlusSerializer)

    allowlist = serde._allowed_msgpack_modules
    assert isinstance(allowlist, set)

    expected = {
        ("risk_intelligence_ai.contexts.fraud_investigation.domain.models", "FraudCase"),
        ("risk_intelligence_ai.contexts.fraud_investigation.domain.models", "FraudAnalysisOutput"),
        ("risk_intelligence_ai.contexts.anomaly_investigation.domain.models", "AnomalyCase"),
        ("risk_intelligence_ai.contexts.anomaly_investigation.domain.models", "AnomalyAnalysisOutput"),
        ("risk_intelligence_ai.contexts.case_workflow.domain.models", "WorkflowCase"),
        ("risk_intelligence_ai.contexts.case_workflow.domain.models", "FraudCaseWorkflowOutput"),
        ("risk_intelligence_ai.contexts.customer_communication.domain.models", "SanitizedCaseSummary"),
        ("risk_intelligence_ai.contexts.customer_communication.domain.models", "CustomerCommOutput"),
    }
    assert expected.issubset(allowlist)

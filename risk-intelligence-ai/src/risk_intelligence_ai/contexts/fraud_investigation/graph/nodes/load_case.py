from risk_intelligence_ai.contexts.fraud_investigation.domain.models import FraudCase
from risk_intelligence_ai.contexts.fraud_investigation.graph.nodes._deps import (
    get_audit_logger,
    get_case_repository,
)
from risk_intelligence_ai.contexts.fraud_investigation.graph.state import FraudState
from risk_intelligence_ai.shared.graph.load_case import load_case_into_state


def load_case(state: FraudState) -> FraudState:
    return load_case_into_state(
        state,
        fetch_case=get_case_repository().get_fraud_case,
        case_model=FraudCase,
        audit_event="load_case",
        load_error_prefix="Case load failed",
        get_audit_logger=get_audit_logger,
    )

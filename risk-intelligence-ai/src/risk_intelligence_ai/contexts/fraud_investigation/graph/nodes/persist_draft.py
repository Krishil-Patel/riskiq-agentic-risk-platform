from risk_intelligence_ai.contexts.fraud_investigation.graph.nodes._deps import (
    get_audit_logger,
    get_draft_repository,
)
from risk_intelligence_ai.contexts.fraud_investigation.graph.state import FraudState
from risk_intelligence_ai.shared.graph.persist_pending_draft import persist_pending_draft


def persist_draft(state: FraudState) -> FraudState:
    return persist_pending_draft(
        state,
        get_audit_logger=get_audit_logger,
        save_fn=get_draft_repository().save_fraud_draft,
        audit_event="fraud_draft_persisted",
        updated_by="fraud-agent",
    )

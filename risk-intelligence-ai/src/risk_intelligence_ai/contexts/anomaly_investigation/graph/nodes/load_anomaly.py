from risk_intelligence_ai.contexts.anomaly_investigation.domain.models import AnomalyCase
from risk_intelligence_ai.contexts.anomaly_investigation.graph.nodes._deps import (
    get_audit_logger,
    get_case_repository,
)
from risk_intelligence_ai.contexts.anomaly_investigation.graph.state import AnomalyState
from risk_intelligence_ai.shared.graph.load_case import load_case_into_state


def load_anomaly(state: AnomalyState) -> AnomalyState:
    return load_case_into_state(
        state,
        fetch_case=get_case_repository().get_anomaly_case,
        case_model=AnomalyCase,
        audit_event="load_anomaly",
        load_error_prefix="Anomaly load failed",
        get_audit_logger=get_audit_logger,
    )

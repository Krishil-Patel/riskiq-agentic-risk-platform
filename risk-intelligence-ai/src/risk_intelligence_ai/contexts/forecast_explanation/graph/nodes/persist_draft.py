from risk_intelligence_ai.contexts.forecast_explanation import memory as forecast_memory
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._audit import FORECAST_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.forecast_explanation.graph.nodes._deps import (
    get_audit_logger,
    get_forecast_repository,
)
from risk_intelligence_ai.contexts.forecast_explanation.graph.state import ForecastState
from risk_intelligence_ai.platform.cognee.audit import remember_with_audit
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def persist_draft(state: ForecastState) -> ForecastState:
    if blocking_error(state):
        return state

    if state.output is None or state.validation_status not in {"valid", "fallback"}:
        return state

    try:
        get_forecast_repository().save_explanation_draft(
            state.forecast_run_id,
            state.horizon,
            state.output.model_dump(),
            updated_by="forecast-agent",
        )
        get_audit_logger().log(
            FORECAST_AUDIT_CASE_ID,
            "forecast_explanation_draft_persisted",
            actor_type="workflow-agent",
            payload={
                "run_id": state.run_id,
                "forecast_run_id": state.forecast_run_id,
                "horizon": state.horizon,
            },
        )
    except Exception as exc:
        return state.model_copy(
            update={"db_error": f"Failed to persist forecast explanation draft: {exc}"}
        )

    updated = remember_with_audit(
        state,
        case_id=FORECAST_AUDIT_CASE_ID,
        run_id=state.run_id,
        remember_fn=lambda: forecast_memory.remember_explanation_outcome(state),
        audit_event="forecast_memory_remembered",
        actor_type="workflow-agent",
        warning_prefix="Cognee remember skipped",
        get_audit_logger=get_audit_logger,
        flush_case_id=FORECAST_AUDIT_CASE_ID,
    )

    return updated

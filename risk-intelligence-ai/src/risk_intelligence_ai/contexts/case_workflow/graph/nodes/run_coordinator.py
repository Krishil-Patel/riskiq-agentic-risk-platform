import os

from risk_intelligence_ai.contexts.case_workflow.agents.coordinator import run as run_coordinator_agent
from risk_intelligence_ai.contexts.case_workflow.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.case_workflow.graph.nodes._helpers import build_fallback_summary
from risk_intelligence_ai.contexts.case_workflow.graph.state import WorkflowState
from risk_intelligence_ai.platform.cognee.influence import build_memory_influence_summary
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error
from risk_intelligence_ai.shared.observability.kill_switch import is_kill_switch_active


def run_coordinator(state: WorkflowState) -> WorkflowState:
    if blocking_error(state):
        return state

    if is_kill_switch_active() or state.use_fallback:
        summary = build_fallback_summary(state)
        update: dict = {
            "coordination_summary": summary,
            "use_fallback": True,
            "llm_error": None,
        }
        if state.memory_context:
            update["memory_influence_note"] = build_memory_influence_summary(
                memory_context=state.memory_context,
            )
        return state.model_copy(update=update)

    try:
        draft = run_coordinator_agent(state)
    except Exception as exc:
        get_audit_logger().log(
            state.case_id,
            "run_coordinator",
            payload={"run_id": state.run_id, "status": "error", "error": str(exc)},
        )
        new_retry = state.retry_count + 1
        update: dict = {
            "retry_count": new_retry,
            "llm_error": f"Coordinator failed: {exc}",
        }
        if new_retry > int(os.environ["MAX_RETRIES"]):
            update["use_fallback"] = True
        return state.model_copy(update=update)

    get_audit_logger().log(
        state.case_id,
        "run_coordinator",
        payload={"run_id": state.run_id, "status": "ok"},
    )
    update = {"coordination_summary": draft.summary, "llm_error": None}
    if draft.memory_influence_note:
        update["memory_influence_note"] = draft.memory_influence_note
    elif state.memory_context:
        update["memory_influence_note"] = build_memory_influence_summary(
            memory_context=state.memory_context,
        )
    return state.model_copy(update=update)

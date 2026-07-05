from risk_intelligence_ai.contexts.customer_communication.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.customer_communication.graph.state import CustomerCommState
from risk_intelligence_ai.contexts.customer_communication.tools.case_summary import get_case_summary
from risk_intelligence_ai.contexts.customer_communication.tools.policy import load_static_comms_policy
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def preflight(state: CustomerCommState) -> CustomerCommState:
    if blocking_error(state):
        return state

    try:
        case_summary = get_case_summary(state.case_id)
        comms_policy = load_static_comms_policy()
    except ValueError as exc:
        return state.model_copy(update={"data_error": str(exc)})
    except Exception as exc:
        return state.model_copy(update={"fatal_error": f"Preflight failed: {exc}"})

    get_audit_logger().log(
        state.case_id,
        "customer_comm_preflight",
        payload={
            "run_id": state.run_id,
            "channel": state.channel,
            "language": state.language,
        },
    )

    return state.model_copy(
        update={
            "case_summary": case_summary,
            "comms_policy": comms_policy,
        }
    )

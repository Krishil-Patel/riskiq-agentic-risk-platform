from risk_intelligence_ai.contexts.customer_communication.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.customer_communication.graph.state import CustomerCommState
from risk_intelligence_ai.contexts.customer_communication.tools.policy import augment_comms_policy_with_recall
from risk_intelligence_ai.contexts.customer_communication.tools.templates import get_approved_template
from risk_intelligence_ai.shared.kernel.diagnostics import append_warning, blocking_error


def select_template(state: CustomerCommState) -> CustomerCommState:
    if blocking_error(state):
        return state

    try:
        template = get_approved_template(
            channel=state.channel,
            language=state.language,
            template_id=state.template_id,
            case_id=state.case_id,
            case_summary=state.case_summary,
        )
    except ValueError as exc:
        return state.model_copy(update={"data_error": str(exc)})
    except Exception as exc:
        return state.model_copy(update={"fatal_error": f"Template selection failed: {exc}"})

    comms_policy = state.comms_policy or ""
    warnings = list(state.warnings)
    try:
        comms_policy = augment_comms_policy_with_recall(
            comms_policy,
            case_id=state.case_id,
            channel=state.channel,
            language=state.language,
            template_id=template.template_id,
            case_summary=state.case_summary,
        )
    except Exception as exc:
        warnings = append_warning(warnings, f"Cognee recall skipped: {exc}")

    get_audit_logger().log(
        state.case_id,
        "customer_comm_select_template",
        payload={
            "run_id": state.run_id,
            "template_id": template.template_id,
        },
    )

    memory_context = state.memory_context
    if "Recalled communication guidance:" in comms_policy:
        memory_context = comms_policy.split("Recalled communication guidance:", 1)[1].strip()

    return state.model_copy(
        update={
            "template_id": template.template_id,
            "approved_template": template,
            "comms_policy": comms_policy,
            "memory_context": memory_context,
            "warnings": warnings,
        }
    )

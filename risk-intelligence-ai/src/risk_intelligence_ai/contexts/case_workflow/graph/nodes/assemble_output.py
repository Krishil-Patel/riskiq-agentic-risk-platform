from risk_intelligence_ai.contexts.case_workflow.graph.nodes._helpers import assemble_workflow_output
from risk_intelligence_ai.contexts.case_workflow.graph.state import WorkflowState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def assemble_output(state: WorkflowState) -> WorkflowState:
    if blocking_error(state):
        return state

    try:
        output = assemble_workflow_output(state)
    except Exception as exc:
        return state.model_copy(update={"data_error": f"Failed to assemble output: {exc}"})

    return state.model_copy(update={"output": output})

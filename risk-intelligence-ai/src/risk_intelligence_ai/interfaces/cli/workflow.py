from __future__ import annotations

from risk_intelligence_ai.app.bootstrap import get_workflow_graph
from risk_intelligence_ai.contexts.case_workflow.graph.state import WorkflowState
from risk_intelligence_ai.interfaces.cli._runner import AgentCli, main as run_cli


WORKFLOW_CLI = AgentCli(
    name="workflow",
    description="Case workflow coordinator CLI",
    run_help="Run case workflow coordination",
    get_graph=get_workflow_graph,
    state_type=WorkflowState,
    supports_hil=True,
    supports_streaming=True,
    stream_by_default=True,
    resume_decisions=("approve", "reject", "inconclusive"),
)


def main() -> None:
    run_cli(WORKFLOW_CLI)


if __name__ == "__main__":
    main()

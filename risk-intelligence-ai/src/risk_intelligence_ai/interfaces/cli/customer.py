from __future__ import annotations

from risk_intelligence_ai.app.bootstrap import get_customer_comm_graph
from risk_intelligence_ai.contexts.customer_communication.graph.state import CustomerCommState
from risk_intelligence_ai.interfaces.cli._runner import AgentCli, main as run_cli


CUSTOMER_CLI = AgentCli(
    name="customer",
    description="Customer communication agent CLI",
    run_help="Draft customer communication for an adjudicated case",
    get_graph=get_customer_comm_graph,
    state_type=CustomerCommState,
    supports_hil=True,
    supports_streaming=True,
    stream_by_default=True,
    resume_decisions=("approve", "reject", "revise"),
)


def main() -> None:
    run_cli(CUSTOMER_CLI)


if __name__ == "__main__":
    main()

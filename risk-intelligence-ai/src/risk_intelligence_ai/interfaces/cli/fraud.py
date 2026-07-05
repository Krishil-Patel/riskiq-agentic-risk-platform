from __future__ import annotations

import sys

from risk_intelligence_ai.app.bootstrap import get_fraud_graph
from risk_intelligence_ai.contexts.fraud_investigation import memory as investigation_memory
from risk_intelligence_ai.contexts.fraud_investigation.graph.state import FraudState
from risk_intelligence_ai.interfaces.cli._runner import AgentCli, main as run_cli, run_seed_memory_cli

FRAUD_CLI = AgentCli(
    name="fraud",
    description="Fraud investigation agent CLI",
    run_help="Run fraud investigation",
    get_graph=get_fraud_graph,
    state_type=FraudState,
)


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "seed-memory":
        sys.exit(
            run_seed_memory_cli(
                argv=sys.argv[2:],
                seed_fn=investigation_memory.seed_investigation_memory,
                description="Seed fraud investigation memory from SQLite cases",
            )
        )
    run_cli(FRAUD_CLI)


if __name__ == "__main__":
    main()

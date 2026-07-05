from __future__ import annotations

import sys

from pydantic import BaseModel

from risk_intelligence_ai.app.bootstrap import get_anomaly_graph
from risk_intelligence_ai.contexts.anomaly_investigation import memory as anomaly_memory
from risk_intelligence_ai.contexts.anomaly_investigation.graph.state import AnomalyState
from risk_intelligence_ai.interfaces.cli._runner import AgentCli, main as run_cli, run_seed_memory_cli


def _anomaly_extra_payload(state: BaseModel) -> dict:
    return {"validation_status": AnomalyState.model_validate(state).validation_status}


ANOMALY_CLI = AgentCli(
    name="anomaly",
    description="Anomaly investigation agent CLI",
    run_help="Run anomaly investigation",
    get_graph=get_anomaly_graph,
    state_type=AnomalyState,
    extra_payload=_anomaly_extra_payload,
)


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "seed-memory":
        sys.exit(
            run_seed_memory_cli(
                argv=sys.argv[2:],
                seed_fn=anomaly_memory.seed_anomaly_memory,
                description="Seed anomaly investigation memory from SQLite cases",
            )
        )
    run_cli(ANOMALY_CLI)


if __name__ == "__main__":
    main()

from __future__ import annotations

import argparse
import sys
from typing import Any

from pydantic import BaseModel

from risk_intelligence_ai.app.bootstrap import get_batch_control_graph
from risk_intelligence_ai.contexts.batch_control.graph.state import BatchControlState
from risk_intelligence_ai.interfaces.cli._runner import AgentCli, main as run_cli


def _configure_run_parser(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--execution-id", required=True, help="Batch execution ID")


def _build_initial_state(args: argparse.Namespace, thread_id: str) -> BatchControlState:
    return BatchControlState(
        execution_id=args.execution_id,
        thread_id=thread_id,
    )


def _extra_payload(state: BaseModel) -> dict[str, Any]:
    if not isinstance(state, BatchControlState):
        return {}
    return {
        "execution_id": state.execution_id,
        "pipeline_name": state.batch_execution.pipeline_name if state.batch_execution else None,
    }


BATCH_CONTROL_CLI = AgentCli(
    name="batch-control",
    description="Batch-control agent CLI",
    run_help="Draft an ops incident for a failed batch execution",
    get_graph=get_batch_control_graph,
    state_type=BatchControlState,
    extra_payload=_extra_payload,
    build_initial_state=_build_initial_state,
    configure_run_parser=_configure_run_parser,
    supports_hil=True,
    resume_decisions=("approve", "reject", "revise"),
)


def main() -> None:
    run_cli(BATCH_CONTROL_CLI)


if __name__ == "__main__":
    sys.exit(main())

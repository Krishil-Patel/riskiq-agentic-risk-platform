from __future__ import annotations

import argparse
import sys
from typing import Any

from pydantic import BaseModel

from risk_intelligence_ai.app.bootstrap import get_reporting_graph
from risk_intelligence_ai.contexts.reporting.graph.state import ReportingState
from risk_intelligence_ai.interfaces.cli._runner import AgentCli, main as run_cli


def _configure_run_parser(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--report-id", required=True, help="Report ID (forecast_run_id:horizon)")


def _build_initial_state(args: argparse.Namespace, thread_id: str) -> ReportingState:
    return ReportingState(
        report_id=args.report_id,
        thread_id=thread_id,
    )


def _extra_payload(state: BaseModel) -> dict[str, Any]:
    if not isinstance(state, ReportingState):
        return {}
    return {
        "report_id": state.report_id,
        "period": state.period,
    }


REPORTING_CLI = AgentCli(
    name="reporting",
    description="Reporting agent CLI",
    run_help="Draft management narrative for a finalized report dataset",
    get_graph=get_reporting_graph,
    state_type=ReportingState,
    extra_payload=_extra_payload,
    build_initial_state=_build_initial_state,
    configure_run_parser=_configure_run_parser,
    supports_hil=True,
    resume_decisions=("approve", "reject", "revise"),
)


def main() -> None:
    run_cli(REPORTING_CLI)


if __name__ == "__main__":
    sys.exit(main())

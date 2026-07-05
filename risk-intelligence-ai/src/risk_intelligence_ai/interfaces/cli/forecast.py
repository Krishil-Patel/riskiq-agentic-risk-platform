from __future__ import annotations

import argparse
import json
import sys
from typing import Any, cast

from pydantic import BaseModel

from risk_intelligence_ai.app.bootstrap import get_forecast_graph
from risk_intelligence_ai.contexts.forecast_explanation import memory as forecast_memory
from risk_intelligence_ai.contexts.forecast_explanation.domain.models import Horizon
from risk_intelligence_ai.contexts.forecast_explanation.graph.state import ForecastState
from risk_intelligence_ai.interfaces.cli._runner import AgentCli, main as run_cli


def _configure_run_parser(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--forecast-run-id", required=True, help="Forecast run ID to explain")
    parser.add_argument(
        "--horizon",
        required=True,
        choices=["daily", "monthly"],
        help="Forecast horizon",
    )


def _build_initial_state(args: argparse.Namespace, thread_id: str) -> ForecastState:
    return ForecastState(
        forecast_run_id=args.forecast_run_id,
        horizon=args.horizon,
        thread_id=thread_id,
    )


def _extra_payload(state: BaseModel) -> dict[str, Any]:
    if not isinstance(state, ForecastState):
        return {}
    return {
        "forecast_run_id": state.forecast_run_id,
        "horizon": state.horizon,
    }


FORECAST_CLI = AgentCli(
    name="forecast",
    description="Forecast explanation agent CLI",
    run_help="Explain forecast variance for a reconciled forecast run",
    get_graph=get_forecast_graph,
    state_type=ForecastState,
    extra_payload=_extra_payload,
    build_initial_state=_build_initial_state,
    configure_run_parser=_configure_run_parser,
    supports_hil=False,
)


def _run_seed_memory(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Seed forecast explanation memory from SQLite forecast runs",
    )
    parser.add_argument(
        "--run",
        action="append",
        dest="runs",
        metavar="RUN_ID:HORIZON",
        help="Forecast run to seed as RUN_ID:daily|monthly (repeatable). Defaults to all seed runs.",
    )
    args = parser.parse_args(argv)

    selected: list[tuple[str, Horizon]] | None = None
    if args.runs:
        selected = []
        for item in args.runs:
            run_id, _, horizon = item.partition(":")
            if not run_id or horizon not in {"daily", "monthly"}:
                parser.error(f"invalid --run value {item!r}; expected RUN_ID:daily|monthly")
            selected.append((run_id, cast(Horizon, horizon)))

    print(json.dumps(forecast_memory.seed_forecast_memory(selected), indent=2))
    return 0


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "seed-memory":
        sys.exit(_run_seed_memory(sys.argv[2:]))
    run_cli(FORECAST_CLI)


if __name__ == "__main__":
    main()

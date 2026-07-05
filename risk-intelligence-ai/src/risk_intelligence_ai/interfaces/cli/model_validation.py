from __future__ import annotations

import argparse
import sys
from typing import Any

from pydantic import BaseModel

from risk_intelligence_ai.app.bootstrap import get_model_validation_graph
from risk_intelligence_ai.contexts.model_validation.graph.state import ModelValidationState
from risk_intelligence_ai.interfaces.cli._runner import AgentCli, main as run_cli


def _configure_run_parser(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--model-version", required=True, help="Model version")
    parser.add_argument("--experiment-id", help="Optional experiment ID")


def _build_initial_state(args: argparse.Namespace, thread_id: str) -> ModelValidationState:
    return ModelValidationState(
        model_version=args.model_version,
        experiment_id=args.experiment_id,
        thread_id=thread_id,
    )


def _extra_payload(state: BaseModel) -> dict[str, Any]:
    if not isinstance(state, ModelValidationState):
        return {}
    return {
        "model_version": state.model_version,
        "experiment_id": state.experiment_id,
    }


MODEL_VALIDATION_CLI = AgentCli(
    name="model-validation",
    description="Model-validation agent CLI",
    run_help="Compare model evaluation metrics to approved thresholds",
    get_graph=get_model_validation_graph,
    state_type=ModelValidationState,
    extra_payload=_extra_payload,
    build_initial_state=_build_initial_state,
    configure_run_parser=_configure_run_parser,
    supports_hil=True,
    resume_decisions=("approve", "reject", "revise"),
)


def main() -> None:
    run_cli(MODEL_VALIDATION_CLI)


if __name__ == "__main__":
    sys.exit(main())

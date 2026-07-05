from __future__ import annotations

import argparse
import sys
from typing import Any

from pydantic import BaseModel

from risk_intelligence_ai.app.bootstrap import get_feature_analysis_graph
from risk_intelligence_ai.contexts.feature_analysis.graph.state import FeatureAnalysisState
from risk_intelligence_ai.interfaces.cli._runner import AgentCli, main as run_cli


def _configure_run_parser(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--feature-set", required=True, help="Feature set name")
    parser.add_argument("--publication-id", help="Optional feature publication ID")


def _build_initial_state(args: argparse.Namespace, thread_id: str) -> FeatureAnalysisState:
    return FeatureAnalysisState(
        feature_set=args.feature_set,
        publication_id=args.publication_id,
        thread_id=thread_id,
    )


def _extra_payload(state: BaseModel) -> dict[str, Any]:
    if not isinstance(state, FeatureAnalysisState):
        return {}
    return {
        "feature_set": state.feature_set,
        "publication_id": state.publication_id,
    }


FEATURE_ANALYSIS_CLI = AgentCli(
    name="feature-analysis",
    description="Feature-analysis agent CLI",
    run_help="Analyze feature drift and draft feature documentation",
    get_graph=get_feature_analysis_graph,
    state_type=FeatureAnalysisState,
    extra_payload=_extra_payload,
    build_initial_state=_build_initial_state,
    configure_run_parser=_configure_run_parser,
    supports_hil=True,
    resume_decisions=("approve", "reject", "revise"),
)


def main() -> None:
    run_cli(FEATURE_ANALYSIS_CLI)


if __name__ == "__main__":
    sys.exit(main())

from __future__ import annotations

from langchain_core.messages import HumanMessage, SystemMessage

from risk_intelligence_ai.contexts.model_validation.graph.state import ModelValidationState


def build_evidence_messages(state: ModelValidationState) -> list:
    lines = [
        f"Model version: {state.model_version}",
        f"Experiment ID: {state.experiment_id or ''}",
        f"Feature set: {state.experiment.feature_set if state.experiment else ''}",
        "Passed controls:",
        *[f"- {item}" for item in state.passed_controls],
        "Failed controls:",
        *[f"- {item}" for item in state.failed_controls],
        "Feature drift flags:",
        *[f"- {item}" for item in state.feature_drift_flags],
    ]
    if state.standards_context:
        lines.extend(
            [
                "Reference guidance:",
                state.standards_context.strip(),
            ]
        )
    return [
        SystemMessage(
            content="""You are a model validation evidence assistant.
Use only the supplied threshold results and feature drift flags.
Do not claim model promotion or final approval."""
        ),
        HumanMessage(content="\n".join(lines)),
    ]

from __future__ import annotations

from langchain_core.messages import HumanMessage, SystemMessage

from risk_intelligence_ai.contexts.feature_analysis.graph.state import FeatureAnalysisState


def build_documentation_messages(state: FeatureAnalysisState) -> list:
    lines = [
        f"Feature set: {state.feature_set}",
        f"Publication ID: {state.publication_id or ''}",
        "Computed drift metrics:",
    ]
    for item in state.drift_metrics:
        lines.append(
            f"- {item.feature_name}: psi={item.psi} null_delta={item.null_rate_delta} "
            f"cardinality_delta={item.cardinality_delta} drifted={item.drifted} severity={item.severity}"
        )
    lines.append("Data quality flags:")
    for flag in state.data_quality_flags:
        lines.append(f"- {flag}")
    lines.append("Feature catalog:")
    for definition in state.feature_definitions:
        lines.append(
            f"- {definition.feature_name}: {definition.description} "
            f"(type={definition.data_type}, source={definition.source_table or ''})"
        )
    if state.reference_guidance:
        lines.extend(
            [
                "Reference guidance:",
                state.reference_guidance.strip(),
            ]
        )
    return [
        SystemMessage(
            content="""You are a feature analysis documentation assistant.
Use only the provided drift metrics, DQ flags, and feature catalog definitions.
Do not invent feature meanings or thresholds."""
        ),
        HumanMessage(content="\n".join(lines)),
    ]

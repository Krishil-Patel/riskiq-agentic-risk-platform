from __future__ import annotations

import math

from risk_intelligence_ai.contexts.feature_analysis.domain.models import FeatureDriftResult
from risk_intelligence_ai.contexts.feature_analysis.graph.nodes._audit import FEATURE_ANALYSIS_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.feature_analysis.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.feature_analysis.graph.state import FeatureAnalysisState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error

PSI_THRESHOLD = 0.2
NULL_RATE_THRESHOLD = 0.05


def _compute_psi(current_mean: float | None, baseline_mean: float | None, baseline_std: float | None) -> float | None:
    if current_mean is None or baseline_mean is None or baseline_std in {None, 0}:
        return None
    return abs(current_mean - baseline_mean) / max(abs(baseline_std), 1e-6)


def _severity(*, psi: float | None, null_rate: float, null_rate_delta: float | None) -> str:
    max_signal = max(psi or 0.0, null_rate, abs(null_rate_delta or 0.0))
    if max_signal >= 0.4:
        return "high"
    if max_signal >= 0.2:
        return "medium"
    if max_signal >= 0.05:
        return "low"
    return "none"


def compare_baseline(state: FeatureAnalysisState) -> FeatureAnalysisState:
    if blocking_error(state):
        return state

    drift_metrics: list[FeatureDriftResult] = []
    data_quality_flags: list[str] = []
    candidate_features: list[str] = []

    for feature in state.feature_stats:
        baseline = state.baseline_stats.get(feature.feature_name)
        psi = _compute_psi(feature.mean, baseline.mean if baseline else None, baseline.std if baseline else None)
        null_rate_delta = feature.null_rate - (baseline.null_rate if baseline else 0.0) if baseline else None
        cardinality_delta = feature.cardinality - baseline.cardinality if baseline else None
        drifted = bool((psi is not None and psi > PSI_THRESHOLD) or feature.null_rate > NULL_RATE_THRESHOLD)
        severity = _severity(psi=psi, null_rate=feature.null_rate, null_rate_delta=null_rate_delta)
        drift_metrics.append(
            FeatureDriftResult(
                feature_name=feature.feature_name,
                psi=psi,
                null_rate_delta=null_rate_delta,
                cardinality_delta=cardinality_delta,
                drifted=drifted,
                severity=severity,  # type: ignore[arg-type]
            )
        )
        if feature.null_rate > NULL_RATE_THRESHOLD:
            data_quality_flags.append(
                f"{feature.feature_name}: null_rate {feature.null_rate:.3f} exceeds threshold {NULL_RATE_THRESHOLD:.2f}"
            )
        if drifted or severity in {"medium", "high"}:
            candidate_features.append(feature.feature_name)

    get_audit_logger().log(
        FEATURE_ANALYSIS_AUDIT_CASE_ID,
        "feature_analysis_compare_baseline",
        payload={
            "run_id": state.run_id,
            "feature_set": state.feature_set,
            "drifting_feature_count": sum(1 for item in drift_metrics if item.drifted),
        },
    )

    return state.model_copy(
        update={
            "drift_metrics": drift_metrics,
            "data_quality_flags": data_quality_flags,
            "candidate_features": sorted(set(candidate_features)),
        }
    )

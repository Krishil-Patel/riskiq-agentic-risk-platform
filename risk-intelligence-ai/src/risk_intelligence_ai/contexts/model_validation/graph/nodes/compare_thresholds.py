from __future__ import annotations

from risk_intelligence_ai.contexts.model_validation.graph.nodes._audit import MODEL_VALIDATION_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.model_validation.graph.nodes._deps import get_audit_logger
from risk_intelligence_ai.contexts.model_validation.graph.state import ModelValidationState
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def compare_thresholds(state: ModelValidationState) -> ModelValidationState:
    if blocking_error(state):
        return state
    if state.metrics is None or state.thresholds is None:
        return state.model_copy(update={"data_error": "Missing metrics or thresholds"})

    passed_controls: list[str] = []
    failed_controls: list[str] = []
    metric_values = state.metrics.metrics

    for control, threshold in state.thresholds.thresholds.items():
        metric_key = control.replace("_min", "").replace("_max", "")
        observed = metric_values.get(metric_key)
        if observed is None:
            failed_controls.append(f"{control}: metric missing")
            continue
        if control.endswith("_min") and observed < threshold:
            failed_controls.append(f"{control}: {observed:.3f} < {threshold:.3f}")
        elif control.endswith("_max") and observed > threshold:
            failed_controls.append(f"{control}: {observed:.3f} > {threshold:.3f}")
        else:
            passed_controls.append(f"{control}: {observed:.3f} within threshold {threshold:.3f}")

    get_audit_logger().log(
        MODEL_VALIDATION_AUDIT_CASE_ID,
        "model_validation_compare_thresholds",
        payload={
            "run_id": state.run_id,
            "model_version": state.model_version,
            "failed_control_count": len(failed_controls),
        },
    )
    return state.model_copy(update={"passed_controls": passed_controls, "failed_controls": failed_controls})

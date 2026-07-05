from __future__ import annotations

from risk_intelligence_ai.contexts.model_validation.domain.models import ModelEvaluation, ModelExperiment, ModelThresholds
from risk_intelligence_ai.contexts.model_validation.graph.nodes._audit import MODEL_VALIDATION_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.model_validation.graph.nodes._deps import get_audit_logger, get_policy_repository
from risk_intelligence_ai.contexts.model_validation.graph.state import ModelValidationState
from risk_intelligence_ai.contexts.model_validation.tools.registry import (
    get_feature_analysis_draft,
    get_model_evaluation,
    get_model_experiment,
    get_thresholds,
)
from risk_intelligence_ai.platform.cognee.config import dataset_registry
from risk_intelligence_ai.platform.cognee.lifecycle import recall_context
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def load_eval(state: ModelValidationState) -> ModelValidationState:
    if blocking_error(state):
        return state
    evaluation_data = get_model_evaluation(state.model_version, state.experiment_id)
    if evaluation_data is None:
        return state.model_copy(update={"data_error": f"No model evaluation found for {state.model_version}"})
    evaluation = ModelEvaluation.model_validate(evaluation_data)
    experiment = ModelExperiment.model_validate(get_model_experiment(evaluation.experiment_id) or {
        "experiment_id": evaluation.experiment_id,
        "model_version": state.model_version,
        "feature_set": "unknown",
        "training_data_ref": "unknown",
        "status": "completed",
    })
    thresholds_data = get_thresholds(state.model_version.rsplit("_", 1)[0] if "_" in state.model_version else state.model_version)
    if thresholds_data is None:
        return state.model_copy(update={"data_error": f"No thresholds found for {state.model_version}"})
    feature_analysis = get_feature_analysis_draft(experiment.feature_set, None)
    feature_drift_flags = list((feature_analysis or {}).get("data_quality_flags", []))

    get_audit_logger().log(
        MODEL_VALIDATION_AUDIT_CASE_ID,
        "model_validation_load_eval",
        payload={
            "run_id": state.run_id,
            "model_version": state.model_version,
            "experiment_id": evaluation.experiment_id,
        },
    )

    return state.model_copy(
        update={
            "experiment_id": evaluation.experiment_id,
            "metrics": evaluation,
            "experiment": experiment,
            "thresholds": ModelThresholds.model_validate(thresholds_data),
            "feature_analysis_ref": experiment.feature_set,
            "feature_drift_flags": feature_drift_flags,
            "standards_context": (
                recall_context(
                    dataset_name=dataset_registry()["model_standards"],
                    query=f"Model standards for model_version={state.model_version}, experiment_id={evaluation.experiment_id}, feature_set={experiment.feature_set}",
                    case_id=state.model_version,
                    thread_id=state.thread_id,
                )
                or get_policy_repository().get_policy_text("model_validation_v1")
            ),
        }
    )

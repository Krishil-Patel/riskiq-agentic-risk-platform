from __future__ import annotations

from risk_intelligence_ai.contexts.reporting import memory as reporting_memory
from risk_intelligence_ai.contexts.reporting.graph.nodes._deps import get_audit_logger, get_policy_repository
from risk_intelligence_ai.contexts.reporting.graph.nodes._audit import REPORTING_AUDIT_CASE_ID
from risk_intelligence_ai.contexts.reporting.graph.nodes._helpers import build_metrics_from_dataset
from risk_intelligence_ai.contexts.reporting.graph.state import ReportingState
from risk_intelligence_ai.contexts.reporting.tools.registry import load_report_context
from risk_intelligence_ai.platform.cognee.config import dataset_registry
from risk_intelligence_ai.platform.cognee.lifecycle import recall_context
from risk_intelligence_ai.platform.cognee.recall import attach_memory_context
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error


def load_report_data(state: ReportingState) -> ReportingState:
    if blocking_error(state):
        return state

    try:
        context = load_report_context(state.report_id)
    except ValueError as exc:
        return state.model_copy(update={"data_error": str(exc)})
    except Exception as exc:
        return state.model_copy(update={"data_error": f"Report load failed: {exc}"})

    dataset = context.report_dataset
    metrics = build_metrics_from_dataset(dataset)

    get_audit_logger().log(
        REPORTING_AUDIT_CASE_ID,
        "load_report_data",
        payload={
            "run_id": state.run_id,
            "report_id": state.report_id,
            "metric_count": len(metrics),
            "period": dataset.get("period"),
        },
    )

    updated = state.model_copy(
        update={
            "report_dataset": dataset,
            "current_forecast_explanation": dataset.get("current_forecast_explanation") or dataset.get("explanation_draft"),
            "metric_definitions": context.metric_definitions,
            "metrics": metrics,
            "period": str(dataset.get("period", "")),
            "reference_guidance": (
                recall_context(
                    dataset_name=dataset_registry()["reporting_guidance"],
                    query=f"Reporting guidance for report_id={state.report_id}, metric={dataset.get('metric', '')}, horizon={dataset.get('horizon', '')}",
                    case_id=state.report_id,
                    thread_id=state.thread_id,
                )
                or get_policy_repository().get_policy_text("reporting_v1")
                or "Use finalized forecast figures only. Treat the current forecast explanation as advisory upstream context and keep prior reporting recall non-citable."
            ),
        }
    )

    if not reporting_memory.enabled():
        return updated

    metric = str(dataset.get("metric", ""))
    horizon = str(dataset.get("horizon", "daily"))
    batch_execution_id = str(dataset.get("batch_execution_id", ""))

    return attach_memory_context(
        state,
        updated=updated,
        recall_fn=lambda: reporting_memory.recall_prior_reports(
            report_id=state.report_id,
            metric=metric,
            horizon=horizon,
            batch_execution_id=batch_execution_id,
        ),
        audit_event="reporting_memory_recalled",
        warning_prefix="Cognee recall skipped",
        get_audit_logger=get_audit_logger,
        audit_case_id=REPORTING_AUDIT_CASE_ID,
    )

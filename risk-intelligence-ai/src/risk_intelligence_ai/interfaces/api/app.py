from __future__ import annotations

import os
import uuid

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from langgraph.types import Command
from pydantic import BaseModel, Field

from risk_intelligence_ai.app.bootstrap import (
    get_anomaly_graph,
    get_batch_control_graph,
    get_container,
    get_customer_comm_graph,
    get_feature_analysis_graph,
    get_fraud_graph,
    get_forecast_graph,
    get_model_validation_graph,
    get_reporting_graph,
    get_workflow_graph,
)
from risk_intelligence_ai.contexts.batch_control.graph.state import BatchControlState
from risk_intelligence_ai.contexts.anomaly_investigation.graph.state import AnomalyState
from risk_intelligence_ai.contexts.case_workflow.graph.state import WorkflowState
from risk_intelligence_ai.contexts.customer_communication.graph.state import CustomerCommState
from risk_intelligence_ai.contexts.forecast_explanation.domain.models import Horizon
from risk_intelligence_ai.contexts.forecast_explanation.graph.state import ForecastState
from risk_intelligence_ai.contexts.feature_analysis.graph.state import FeatureAnalysisState
from risk_intelligence_ai.contexts.model_validation.graph.state import ModelValidationState
from risk_intelligence_ai.contexts.reporting.graph.state import ReportingState
from risk_intelligence_ai.contexts.fraud_investigation.graph.state import FraudState
from risk_intelligence_ai.interfaces.api.dashboard_views import (
    build_activity_feed,
    build_approvals,
    build_dashboard_metrics,
    build_runs,
)
from risk_intelligence_ai.shared.kernel.diagnostics import blocking_error
from risk_intelligence_ai.shared.observability.kill_switch import is_kill_switch_active

app = FastAPI(title="Risk Intelligence AI", version="0.2.0")


def _cors_allow_origins() -> list[str]:
    raw = os.environ.get("CORS_ALLOW_ORIGINS", "")
    if raw.strip():
        return [origin.strip() for origin in raw.split(",") if origin.strip()]
    return ["http://localhost:5173", "http://127.0.0.1:5173"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_allow_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ReviewRequest(BaseModel):
    thread_id: str
    decision: str = Field(pattern="^(approve|reject|inconclusive)$")
    feedback: str | None = None


class BusinessReviewRequest(BaseModel):
    thread_id: str
    decision: str = Field(pattern="^(approve|reject|revise)$")
    feedback: str | None = None


class ForecastExplainRequest(BaseModel):
    horizon: Horizon = "daily"


class CustomerDraftRequest(BaseModel):
    template_id: str | None = None
    channel: str = "email"
    language: str = "en"


class CustomerDispatchRequest(BaseModel):
    channel: str = Field(pattern="^(email|sms|in_app|callback_script|push)$")
    recipient: str
    subject: str | None = None
    body: str
    sender: str | None = None


class ApprovalActionRequest(BaseModel):
    decision: str
    comment: str | None = None


class BatchIncidentRequest(BaseModel):
    execution_id: str
    thread_id: str | None = None


class FeatureAnalysisRequest(BaseModel):
    feature_set: str
    publication_id: str | None = None
    thread_id: str | None = None


class ModelValidationRequest(BaseModel):
    model_version: str
    experiment_id: str | None = None
    thread_id: str | None = None


class MemoryForgetRequest(BaseModel):
    dataset_name: str | None = None
    case_id: str | None = None
    memory_type: str | None = None
    reason: str


from risk_intelligence_ai.interfaces.api.investigate_helpers import build_investigate_response
from risk_intelligence_ai.interfaces.api.review_helpers import resume_graph_review
from risk_intelligence_ai.interfaces.api.schemas import InvestigateResponse


@app.get("/health")
def health() -> dict:
    from risk_intelligence_ai.platform.cognee.config import build_memory_status

    container = get_container()
    memory = build_memory_status()
    return {
        "status": "ok",
        "db": "ready",
        "llm_kill_switch": is_kill_switch_active(),
        "cognee_enabled": memory["enabled"],
        "cognee_datasets": memory["datasets"],
        "cognee_recall_top_k": memory["recall_top_k"],
        "cognee_seeded": memory["seeded"],
        "cognee_seeded_count": memory["seeded_count"],
        "cognee_seeded_total": memory["seeded_total"],
    }


@app.get("/memory/status")
def memory_status() -> dict:
    from risk_intelligence_ai.platform.cognee.config import build_memory_status

    return build_memory_status()


@app.get("/memory/events")
def memory_events(
    case_id: str | None = None,
    limit: int = Query(default=50, le=200),
) -> list[dict]:
    from risk_intelligence_ai.interfaces.api.memory_views import list_memory_events

    return list_memory_events(case_id=case_id, limit=limit)


@app.post("/memory/seed-demo")
def seed_demo(case_id: str = "case_001") -> dict:
    from risk_intelligence_ai.interfaces.api.memory_views import seed_demo_memory

    try:
        return seed_demo_memory(case_id=case_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/memory/forget")
def forget_memory_endpoint(body: MemoryForgetRequest) -> dict:
    from risk_intelligence_ai.interfaces.api.memory_views import forget_demo_memory

    return forget_demo_memory(
        dataset_name=body.dataset_name,
        case_id=body.case_id,
        memory_type=body.memory_type,
        reason=body.reason,
    )


@app.post("/memory/reset-demo")
def reset_demo_memory_endpoint() -> dict:
    from risk_intelligence_ai.interfaces.api.memory_views import reset_memory

    return reset_memory()


@app.get("/scenarios")
def list_scenarios() -> dict:
    case_flow = "Agents 3 and 4 run in parallel → Agent 7 coordinates → human adjudication"
    case_stages = [[3, 4], [7]]
    return {
        "scenarios": [
            {
                "id": "tier3_velocity_spike",
                "category": "case",
                "label": "Tier3 — velocity + device change",
                "case_id": "case_001",
                "risk_tier": "Tier3",
                "agents": [3, 4, 7],
                "execution_stages": case_stages,
                "trigger": "fraud_anomaly_combined",
                "expected_flow": case_flow,
            },
            {
                "id": "tier3_rule_escalation",
                "category": "case",
                "label": "Tier3 — rule escalation path",
                "case_id": "case_001",
                "risk_tier": "Tier3",
                "agents": [3, 4, 7],
                "execution_stages": case_stages,
                "trigger": "fraud_risk_case_created",
                "expected_flow": case_flow,
            },
            {
                "id": "tier2_merchant_drift",
                "category": "case",
                "label": "Tier2 — merchant category drift",
                "case_id": "case_002",
                "risk_tier": "Tier2",
                "agents": [3, 4, 7],
                "execution_stages": case_stages,
                "trigger": "anomaly_alert_created",
                "expected_flow": case_flow,
            },
            {
                "id": "tier2_peer_deviation",
                "category": "case",
                "label": "Tier2 — peer baseline deviation",
                "case_id": "case_002",
                "risk_tier": "Tier2",
                "agents": [3, 4, 7],
                "execution_stages": case_stages,
                "trigger": "fraud_anomaly_combined",
                "expected_flow": case_flow,
            },
            {
                "id": "forecast_on_track",
                "category": "forecast",
                "label": "On-track daily forecast",
                "forecast_run_id": "forecast_run_daily_001",
                "horizon": "daily",
                "agents": [5],
            },
            {
                "id": "forecast_large_miss",
                "category": "forecast",
                "label": "Large daily miss",
                "forecast_run_id": "forecast_run_daily_003",
                "horizon": "daily",
                "agents": [5],
            },
            {
                "id": "forecast_monthly_dip",
                "category": "forecast",
                "label": "Monthly seasonal dip",
                "forecast_run_id": "forecast_run_monthly_001",
                "horizon": "monthly",
                "agents": [5],
            },
            {
                "id": "post_adjudication_draft",
                "category": "communication",
                "label": "Customer comm after adjudication",
                "case_id": "case_001",
                "agents": [6],
                "template_id": "payment_delay_notice",
            },
        ]
    }


@app.get("/batch/executions")
def list_batch_executions() -> list[dict]:
    return get_container().batch_control_repository.list_batch_executions()


@app.get("/batch/executions/{execution_id}")
def get_batch_execution(execution_id: str) -> dict:
    execution = get_container().batch_control_repository.get_batch_execution(execution_id)
    if execution is None:
        raise HTTPException(status_code=404, detail="Batch execution not found")
    return execution


@app.post("/batch/incidents", response_model=InvestigateResponse)
def draft_batch_incident(body: BatchIncidentRequest) -> InvestigateResponse:
    graph = get_batch_control_graph()
    thread_id = body.thread_id or uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = graph.invoke(
        BatchControlState(
            execution_id=body.execution_id,
            thread_id=thread_id,
        ),
        config,
    )
    state = BatchControlState.model_validate(result)
    snapshot = graph.get_state(config)

    return build_investigate_response(
        state,
        thread_id=thread_id,
        interrupted=bool(snapshot.next),
        review_status=state.review_status,
        error=blocking_error(state),
    )


@app.post("/batch/incidents/{execution_id}/review", response_model=InvestigateResponse)
def review_batch_incident(execution_id: str, body: BusinessReviewRequest) -> InvestigateResponse:
    graph = get_batch_control_graph()
    stored_execution_id = graph.get_state({"configurable": {"thread_id": body.thread_id}}).values.get("execution_id")
    if stored_execution_id and stored_execution_id != execution_id:
        raise HTTPException(status_code=400, detail="Execution ID does not match thread")

    state, _already_completed = resume_graph_review(
        graph,
        thread_id=body.thread_id,
        decision=body.decision,
        feedback=body.feedback,
        state_cls=BatchControlState,
    )
    if body.decision in {"reject", "revise"}:
        from risk_intelligence_ai.interfaces.api.memory_views import forget_demo_memory

        forget_demo_memory(
            dataset_name=None,
            case_id=execution_id,
            memory_type="episodic",
            reason=f"batch review {body.decision}",
        )

    return build_investigate_response(
        state,
        thread_id=body.thread_id,
        interrupted=False,
        review_status=state.review_status,
        error=blocking_error(state),
    )


@app.get("/batch/incidents/{execution_id}/draft")
def get_batch_incident_draft(execution_id: str) -> dict:
    draft = get_container().batch_control_repository.get_incident_draft(execution_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="No batch incident draft found")
    return draft


@app.get("/features")
def list_feature_sets() -> list[dict]:
    return get_container().feature_repository.list_feature_sets()


@app.post("/features/analyze", response_model=InvestigateResponse)
def analyze_features(body: FeatureAnalysisRequest) -> InvestigateResponse:
    graph = get_feature_analysis_graph()
    thread_id = body.thread_id or uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = graph.invoke(
        FeatureAnalysisState(
            feature_set=body.feature_set,
            publication_id=body.publication_id,
            thread_id=thread_id,
        ),
        config,
    )
    state = FeatureAnalysisState.model_validate(result)
    snapshot = graph.get_state(config)

    return build_investigate_response(
        state,
        thread_id=thread_id,
        interrupted=bool(snapshot.next),
        review_status=state.review_status,
        error=blocking_error(state),
    )


@app.post("/features/{feature_set}/review", response_model=InvestigateResponse)
def review_feature_analysis(feature_set: str, body: BusinessReviewRequest) -> InvestigateResponse:
    graph = get_feature_analysis_graph()
    stored_feature_set = graph.get_state({"configurable": {"thread_id": body.thread_id}}).values.get("feature_set")
    if stored_feature_set and stored_feature_set != feature_set:
        raise HTTPException(status_code=400, detail="Feature set does not match thread")

    state, _already_completed = resume_graph_review(
        graph,
        thread_id=body.thread_id,
        decision=body.decision,
        feedback=body.feedback,
        state_cls=FeatureAnalysisState,
    )
    if body.decision in {"reject", "revise"}:
        from risk_intelligence_ai.interfaces.api.memory_views import forget_demo_memory

        forget_demo_memory(
            case_id=feature_set,
            memory_type="episodic",
            reason=f"feature review {body.decision}",
        )

    return build_investigate_response(
        state,
        thread_id=body.thread_id,
        interrupted=False,
        review_status=state.review_status,
        error=blocking_error(state),
    )


@app.get("/features/{feature_set}/draft")
def get_feature_analysis_draft(feature_set: str, publication_id: str | None = None) -> dict:
    draft = get_container().feature_repository.get_analysis_draft(feature_set, publication_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="No feature analysis draft found")
    return draft


@app.get("/models/experiments")
def list_model_experiments() -> list[dict]:
    return get_container().model_repository.list_model_experiments()


@app.post("/models/validate", response_model=InvestigateResponse)
def validate_model(body: ModelValidationRequest) -> InvestigateResponse:
    graph = get_model_validation_graph()
    thread_id = body.thread_id or uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = graph.invoke(
        ModelValidationState(
            model_version=body.model_version,
            experiment_id=body.experiment_id,
            thread_id=thread_id,
        ),
        config,
    )
    state = ModelValidationState.model_validate(result)
    snapshot = graph.get_state(config)

    return build_investigate_response(
        state,
        thread_id=thread_id,
        interrupted=bool(snapshot.next),
        review_status=state.review_status,
        error=blocking_error(state),
    )


@app.post("/models/{model_version}/review", response_model=InvestigateResponse)
def review_model_validation(model_version: str, body: BusinessReviewRequest) -> InvestigateResponse:
    graph = get_model_validation_graph()
    stored_model_version = graph.get_state({"configurable": {"thread_id": body.thread_id}}).values.get("model_version")
    if stored_model_version and stored_model_version != model_version:
        raise HTTPException(status_code=400, detail="Model version does not match thread")

    state, _already_completed = resume_graph_review(
        graph,
        thread_id=body.thread_id,
        decision=body.decision,
        feedback=body.feedback,
        state_cls=ModelValidationState,
    )
    if body.decision in {"reject", "revise"}:
        from risk_intelligence_ai.interfaces.api.memory_views import forget_demo_memory

        forget_demo_memory(
            case_id=model_version,
            memory_type="episodic",
            reason=f"model review {body.decision}",
        )

    return build_investigate_response(
        state,
        thread_id=body.thread_id,
        interrupted=False,
        review_status=state.review_status,
        error=blocking_error(state),
    )


@app.get("/models/{model_version}/draft")
def get_model_validation_draft(model_version: str, experiment_id: str) -> dict:
    draft = get_container().model_repository.get_validation_draft(model_version, experiment_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="No model validation draft found")
    return draft


@app.get("/dashboard/metrics")
def dashboard_metrics() -> dict:
    return build_dashboard_metrics()


@app.get("/cases")
def list_cases() -> list[dict]:
    return get_container().case_repository.list_cases()


@app.get("/cases/{case_id}")
def get_case(case_id: str) -> dict:
    try:
        return get_container().case_repository.get_case_detail(case_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/cases/{case_id}/adjudication")
def get_adjudication(case_id: str) -> dict:
    adjudication = get_container().draft_repository.get_adjudication(case_id)
    if adjudication is None:
        return {
            "case_id": case_id,
            "review_status": None,
            "outcome": None,
            "approved": False,
        }
    review_status = str(adjudication.get("review_status", "")).strip().lower() or None
    outcome = str(adjudication.get("outcome", "")).strip().lower() or None
    approved = review_status == "approved" and outcome == "approve"
    return {
        "case_id": case_id,
        "review_status": review_status,
        "outcome": outcome,
        "approved": approved,
    }


@app.get("/forecast-runs")
def list_forecast_runs() -> list[dict]:
    return get_container().forecast_repository.list_forecast_runs()


@app.get("/forecast-runs/{run_id}")
def get_forecast_run(run_id: str, horizon: Horizon = "daily") -> dict:
    detail = get_container().forecast_repository.get_forecast_run_detail(run_id, horizon=horizon)
    if detail is None:
        raise HTTPException(status_code=404, detail="Forecast run not found")
    return detail


@app.get("/audit-logs")
def list_audit_logs(
    case_id: str | None = None,
    limit: int = Query(default=100, le=500),
    offset: int = 0,
) -> list[dict]:
    return get_container().audit_repository.list_events(case_id=case_id, limit=limit, offset=offset)


@app.get("/activity")
def list_activity(limit: int = Query(default=20, le=100)) -> list[dict]:
    return build_activity_feed(limit=limit)


@app.get("/runs")
def list_runs() -> list[dict]:
    return build_runs()


@app.get("/approvals")
def list_approvals() -> list[dict]:
    return build_approvals()


@app.post("/approvals/{approval_id}")
def submit_approval(approval_id: str, body: ApprovalActionRequest) -> dict:
    return {"id": approval_id, "decision": body.decision, "status": "recorded"}


@app.post("/cases/{case_id}/investigate", response_model=InvestigateResponse)
def investigate(case_id: str, thread_id: str | None = None) -> InvestigateResponse:
    graph = get_fraud_graph()
    thread_id = thread_id or uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = graph.invoke(
        FraudState(case_id=case_id, thread_id=thread_id),
        config,
    )
    state = FraudState.model_validate(result)
    snapshot = graph.get_state(config)

    return build_investigate_response(
        state,
        thread_id=thread_id,
        interrupted=bool(snapshot.next),
        review_status=state.review_status,
        error=blocking_error(state),
    )


@app.get("/cases/{case_id}/draft")
def get_draft(case_id: str) -> dict:
    container = get_container()
    draft = container.draft_repository.get_fraud_draft(case_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="No draft found for case")
    return draft


@app.post("/cases/{case_id}/anomaly/investigate", response_model=InvestigateResponse)
def investigate_anomaly(case_id: str, thread_id: str | None = None) -> InvestigateResponse:
    graph = get_anomaly_graph()
    thread_id = thread_id or uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = graph.invoke(
        AnomalyState(case_id=case_id, thread_id=thread_id),
        config,
    )
    state = AnomalyState.model_validate(result)
    snapshot = graph.get_state(config)

    return build_investigate_response(
        state,
        thread_id=thread_id,
        interrupted=bool(snapshot.next),
        review_status=state.review_status,
        error=blocking_error(state),
    )


@app.get("/cases/{case_id}/anomaly/draft")
def get_anomaly_draft(case_id: str) -> dict:
    container = get_container()
    draft = container.draft_repository.get_anomaly_draft(case_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="No anomaly draft found for case")
    return draft


@app.post("/cases/{case_id}/workflow/coordinate", response_model=InvestigateResponse)
def coordinate_workflow(case_id: str, thread_id: str | None = None) -> InvestigateResponse:
    graph = get_workflow_graph()
    thread_id = thread_id or uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = graph.invoke(
        WorkflowState(case_id=case_id, thread_id=thread_id),
        config,
    )
    state = WorkflowState.model_validate(result)
    snapshot = graph.get_state(config)

    return build_investigate_response(
        state,
        thread_id=thread_id,
        interrupted=bool(snapshot.next),
        review_status=state.review_status,
        error=blocking_error(state),
    )


@app.post("/cases/{case_id}/workflow/review", response_model=InvestigateResponse)
def review_workflow(case_id: str, body: ReviewRequest) -> InvestigateResponse:
    graph = get_workflow_graph()

    stored_case_id = graph.get_state({"configurable": {"thread_id": body.thread_id}}).values.get("case_id")
    if stored_case_id and stored_case_id != case_id:
        raise HTTPException(status_code=400, detail="Case ID does not match thread")

    state, _already_completed = resume_graph_review(
        graph,
        thread_id=body.thread_id,
        decision=body.decision,
        feedback=body.feedback,
        state_cls=WorkflowState,
    )
    if body.decision in {"reject", "inconclusive"}:
        from risk_intelligence_ai.interfaces.api.memory_views import forget_demo_memory

        forget_demo_memory(
            case_id=case_id,
            memory_type="episodic",
            reason=f"workflow review {body.decision}",
        )

    return build_investigate_response(
        state,
        thread_id=body.thread_id,
        interrupted=False,
        review_status=state.review_status,
        error=blocking_error(state),
    )


@app.get("/cases/{case_id}/workflow/draft")
def get_workflow_draft(case_id: str) -> dict:
    container = get_container()
    draft = container.draft_repository.get_workflow_draft(case_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="No workflow draft found for case")
    return draft


@app.post("/cases/{case_id}/customer/draft", response_model=InvestigateResponse)
def draft_customer_comm(
    case_id: str,
    body: CustomerDraftRequest | None = None,
    thread_id: str | None = None,
) -> InvestigateResponse:
    graph = get_customer_comm_graph()
    thread_id = thread_id or uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}
    req = body or CustomerDraftRequest()

    result = graph.invoke(
        CustomerCommState(
            case_id=case_id,
            thread_id=thread_id,
            template_id=req.template_id,
            channel=req.channel,  # type: ignore[arg-type]
            language=req.language,
        ),
        config,
    )
    state = CustomerCommState.model_validate(result)
    snapshot = graph.get_state(config)

    return build_investigate_response(
        state,
        thread_id=thread_id,
        interrupted=bool(snapshot.next),
        review_status=state.review_status,
        error=blocking_error(state),
    )


@app.post("/cases/{case_id}/customer/review", response_model=InvestigateResponse)
def review_customer_comm(case_id: str, body: BusinessReviewRequest) -> InvestigateResponse:
    graph = get_customer_comm_graph()

    stored_case_id = graph.get_state({"configurable": {"thread_id": body.thread_id}}).values.get("case_id")
    if stored_case_id and stored_case_id != case_id:
        raise HTTPException(status_code=400, detail="Case ID does not match thread")

    state, _already_completed = resume_graph_review(
        graph,
        thread_id=body.thread_id,
        decision=body.decision,
        feedback=body.feedback,
        state_cls=CustomerCommState,
    )
    if body.decision in {"reject", "revise"}:
        from risk_intelligence_ai.interfaces.api.memory_views import forget_demo_memory

        forget_demo_memory(
            dataset_name=None,
            case_id=case_id,
            memory_type="episodic",
            reason=f"customer review {body.decision}",
        )

    return build_investigate_response(
        state,
        thread_id=body.thread_id,
        interrupted=False,
        review_status=state.review_status,
        error=blocking_error(state),
    )


@app.get("/cases/{case_id}/customer/draft")
def get_customer_draft(case_id: str) -> dict:
    container = get_container()
    draft = container.draft_repository.get_customer_comm_draft(case_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="No customer communication draft found for case")
    return draft


@app.post("/cases/{case_id}/customer/dispatch")
def dispatch_customer_comm(case_id: str, body: CustomerDispatchRequest) -> dict:
    from risk_intelligence_ai.platform.dispatch.service import dispatch_customer_message

    container = get_container()
    draft = container.draft_repository.get_customer_comm_draft(case_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="No customer communication draft found for case")

    review_status = str(draft.get("review_status") or "")
    if review_status not in {"approved", "business_approved"}:
        raise HTTPException(
            status_code=409,
            detail="Customer communication must be business-approved before dispatch",
        )

    result = dispatch_customer_message(
        case_id=case_id,
        channel=body.channel,  # type: ignore[arg-type]
        recipient=body.recipient.strip(),
        subject=body.subject,
        body=body.body.strip(),
        sender=body.sender,
    )

    if result.get("status") == "failed":
        raise HTTPException(status_code=502, detail=result.get("error", "Dispatch failed"))

    container.audit_repository.log_activity(
        case_id,
        "customer_comm_dispatched",
        actor_type="analyst",
        payload={
            "channel": body.channel,
            "recipient": body.recipient,
            "status": result.get("status"),
            "mode": result.get("mode"),
            "provider_id": result.get("provider_id"),
            "path": result.get("path"),
        },
    )

    return result


@app.post("/forecast-runs/{run_id}/explain", response_model=InvestigateResponse)
def explain_forecast(
    run_id: str,
    body: ForecastExplainRequest,
    thread_id: str | None = None,
) -> InvestigateResponse:
    graph = get_forecast_graph()
    thread_id = thread_id or uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = graph.invoke(
        ForecastState(
            forecast_run_id=run_id,
            horizon=body.horizon,
            thread_id=thread_id,
        ),
        config,
    )
    state = ForecastState.model_validate(result)
    snapshot = graph.get_state(config)

    return build_investigate_response(
        state,
        thread_id=thread_id,
        interrupted=False,
        review_status=None,
        error=blocking_error(state),
    )


@app.get("/forecast-runs/{run_id}/draft")
def get_forecast_explanation_draft(run_id: str, horizon: Horizon = "daily") -> dict:
    container = get_container()
    draft = container.forecast_repository.get_explanation_draft(run_id, horizon)
    if draft is None:
        raise HTTPException(status_code=404, detail="No forecast explanation draft found")
    return draft


@app.get("/reports")
def list_reports() -> list[dict]:
    return get_container().report_repository.list_reports()


@app.get("/reports/{report_id}")
def get_report(report_id: str) -> dict:
    dataset = get_container().report_repository.get_report_dataset(report_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Report dataset not found")
    return dataset


@app.post("/reports/{report_id}/draft", response_model=InvestigateResponse)
def draft_report(
    report_id: str,
    thread_id: str | None = None,
) -> InvestigateResponse:
    graph = get_reporting_graph()
    thread_id = thread_id or uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    result = graph.invoke(
        ReportingState(
            report_id=report_id,
            thread_id=thread_id,
        ),
        config,
    )
    state = ReportingState.model_validate(result)
    snapshot = graph.get_state(config)

    return build_investigate_response(
        state,
        thread_id=thread_id,
        interrupted=bool(snapshot.next),
        review_status=state.review_status,
        error=blocking_error(state),
    )


@app.post("/reports/{report_id}/review", response_model=InvestigateResponse)
def review_report(report_id: str, body: BusinessReviewRequest) -> InvestigateResponse:
    graph = get_reporting_graph()

    stored_report_id = graph.get_state({"configurable": {"thread_id": body.thread_id}}).values.get("report_id")
    if stored_report_id and stored_report_id != report_id:
        raise HTTPException(status_code=400, detail="Report ID does not match thread")

    state, _already_completed = resume_graph_review(
        graph,
        thread_id=body.thread_id,
        decision=body.decision,
        feedback=body.feedback,
        state_cls=ReportingState,
    )
    if body.decision in {"reject", "revise"}:
        from risk_intelligence_ai.interfaces.api.memory_views import forget_demo_memory

        forget_demo_memory(
            case_id=report_id,
            memory_type="episodic",
            reason=f"report review {body.decision}",
        )

    return build_investigate_response(
        state,
        thread_id=body.thread_id,
        interrupted=False,
        review_status=state.review_status,
        error=blocking_error(state),
    )


@app.get("/reports/{report_id}/narrative")
def get_report_narrative(report_id: str) -> dict:
    container = get_container()
    draft = container.report_repository.get_narrative_draft(report_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="No report narrative draft found")
    return draft

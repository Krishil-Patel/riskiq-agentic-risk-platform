from __future__ import annotations

from risk_intelligence_ai.app.bootstrap import get_container


def _risk_level(fraud_score: float, anomaly_score: float) -> str:
    peak = max(fraud_score, anomaly_score)
    if peak >= 0.85:
        return "high"
    if peak >= 0.6:
        return "medium"
    return "low"


def _action_message(action: str, case_id: str, payload: dict | None) -> tuple[str, int | None, str]:
    payload = payload or {}
    mapping: dict[str, tuple[str, int | None, str]] = {
        "customer_comm_preflight": (f"Agent 6 preflight complete for {case_id}", 6, "info"),
        "customer_comm_select_template": (
            f"Agent 6 selected template {payload.get('template_id', 'unknown')} for {case_id}",
            6,
            "info",
        ),
        "fraud_investigation_complete": (f"Agent 3 completed fraud analysis for {case_id}", 3, "success"),
        "anomaly_investigation_complete": (f"Agent 4 generated anomaly explanation for {case_id}", 4, "success"),
        "workflow_coordinated": (f"Agent 7 routed {case_id} to human review", 7, "warning"),
        "hitl_interrupt": (f"Human review required for {case_id}", 7, "warning"),
        "customer_comm_tool": (f"Agent 6 draft step for {case_id}", 6, "info"),
        "fraud_memory_recalled": (f"Cognee recalled prior fraud investigations for {case_id}", 3, "info"),
        "fraud_memory_remembered": (f"Cognee stored approved fraud investigation for {case_id}", 3, "success"),
        "anomaly_memory_recalled": (f"Cognee recalled prior anomaly cases for {case_id}", 4, "info"),
        "anomaly_memory_remembered": (f"Cognee stored approved anomaly investigation for {case_id}", 4, "success"),
        "workflow_memory_recalled": (f"Cognee recalled prior workflows for {case_id}", 7, "info"),
        "workflow_memory_remembered": (f"Cognee stored workflow outcome for {case_id}", 7, "success"),
        "customer_comm_memory_recalled": (f"Cognee recalled prior communications for {case_id}", 6, "info"),
        "customer_comm_memory_remembered": (f"Cognee stored approved communication for {case_id}", 6, "success"),
        "forecast_memory_recalled": (f"Cognee recalled prior forecast explanations", 5, "info"),
        "forecast_memory_remembered": (f"Cognee stored forecast explanation", 5, "success"),
        "reporting_memory_recalled": (f"Cognee recalled prior reporting narratives", 9, "info"),
        "reporting_memory_remembered": (f"Cognee stored approved report narrative", 9, "success"),
    }
    if action in mapping:
        return mapping[action]
    readable = action.replace("_", " ")
    agent_id = payload.get("agent_id")
    return (f"{readable} — {case_id}", int(agent_id) if isinstance(agent_id, int) else None, "info")


def build_activity_feed(*, limit: int = 20) -> list[dict]:
    container = get_container()
    memory_events = container.audit_repository.list_memory_events(limit=limit)
    general_events = container.audit_repository.list_events(limit=limit)
    seen: set[str] = set()
    merged: list[dict] = []
    for event in memory_events + general_events:
        event_id = str(event.get("id") or event.get("run_id") or event.get("timestamp"))
        if event_id in seen:
            continue
        seen.add(event_id)
        merged.append(event)
        if len(merged) >= limit:
            break
    events = merged
    feed: list[dict] = []
    for i, event in enumerate(events):
        message, agent_id, event_type = _action_message(
            str(event.get("event_type") or event.get("node", "activity")),
            str(event.get("case_id", "")),
            {
                "template_id": event.get("tool"),
                "agent_id": event.get("agent_id"),
                "result_count": (event.get("payload") or {}).get("result_count")
                if isinstance(event.get("payload"), dict)
                else event.get("result_count"),
            },
        )
        feed.append(
            {
                "id": str(event.get("id") or event.get("run_id", i)),
                "timestamp": event["timestamp"],
                "message": message,
                "agent_id": agent_id or event.get("agent_id"),
                "type": event_type,
            }
        )
    return feed


def build_runs() -> list[dict]:
    container = get_container()
    cases = container.case_repository.list_cases()
    runs: list[dict] = []

    for case in cases:
        case_id = case["case_id"]
        fraud = container.draft_repository.get_fraud_draft(case_id)
        anomaly = container.draft_repository.get_anomaly_draft(case_id)
        workflow = container.draft_repository.get_workflow_draft(case_id)
        adjudication = container.draft_repository.get_adjudication(case_id)
        comm = container.draft_repository.get_customer_comm_draft(case_id)

        agents: list[int] = []
        if fraud:
            agents.append(3)
        if anomaly:
            agents.append(4)
        if workflow or adjudication:
            agents.append(7)
        if comm:
            agents.append(6)

        if not agents:
            continue

        review_status = str((adjudication or {}).get("review_status", "")).lower()
        if comm and str(comm.get("review_status", "")).lower() == "pending_business_review":
            status = "interrupted"
            outcome = "Customer communication draft pending business approval"
            approval_required = True
        elif review_status in {"pending_analyst_review", "pending"}:
            status = "interrupted"
            outcome = "Human review required"
            approval_required = True
        elif review_status == "approved":
            status = "completed"
            outcome = "Adjudication approved"
            approval_required = False
        elif case.get("case_status") == "open":
            status = "running"
            outcome = "Investigation in progress"
            approval_required = False
        else:
            status = "completed"
            outcome = f"Case {case.get('case_status', 'updated')}"
            approval_required = False

        trigger = "fraud_anomaly_combined" if fraud and anomaly else "fraud_risk_case_created"
        if comm:
            trigger = "case_adjudicated"

        runs.append(
            {
                "run_id": f"run_{case_id.replace('case_', '')}",
                "trigger": trigger,
                "agents": agents,
                "status": status,
                "latency_ms": 1200 + len(agents) * 400,
                "started_at": case.get("updated_at") or "2025-06-18T10:00:00Z",
                "outcome": outcome,
                "approval_required": approval_required,
                "case_id": case_id,
            }
        )

    return runs


def build_approvals() -> list[dict]:
    container = get_container()
    cases = container.case_repository.list_cases()
    approvals: list[dict] = []

    for case in cases:
        case_id = case["case_id"]
        risk = _risk_level(float(case["fraud_score"]), float(case["anomaly_score"]))
        adjudication_record = container.draft_repository.get_adjudication_record(case_id)
        workflow_record = container.draft_repository.get_workflow_draft_record(case_id)
        comm_record = container.draft_repository.get_customer_comm_draft_record(case_id)
        adjudication = adjudication_record["value"] if adjudication_record else None
        workflow = workflow_record["value"] if workflow_record else None
        comm = comm_record["value"] if comm_record else None

        review_status = str((adjudication or {}).get("review_status", "")).lower()
        if review_status in {"pending_analyst_review", "pending"}:
            approvals.append(
                {
                    "id": f"apr_adj_{case_id}",
                    "case_id": case_id,
                    "agent_id": 7,
                    "approval_type": "analyst_adjudication",
                    "risk_level": risk,
                    "status": "pending",
                    "created_at": workflow_record["updated_at"] if workflow_record else (adjudication_record["updated_at"] if adjudication_record else case.get("updated_at") or ""),
                    "summary": "Workflow coordination complete — analyst adjudication required",
                    "agent_output": workflow or {},
                    "audit_trail": [],
                }
            )

        comm_status = str((comm or {}).get("review_status", "")).lower()
        if comm and comm_status == "pending_business_review":
            approvals.append(
                {
                    "id": f"apr_comm_{case_id}",
                    "case_id": case_id,
                    "agent_id": 6,
                    "approval_type": "customer_communication",
                    "risk_level": risk,
                    "status": "pending",
                    "created_at": comm_record["updated_at"] if comm_record else case.get("updated_at") or "",
                    "summary": "Customer communication draft awaiting business approval",
                    "agent_output": comm,
                    "audit_trail": [],
                }
            )

    return approvals


def build_dashboard_metrics() -> dict:
    container = get_container()
    cases = container.case_repository.list_cases()
    runs = build_runs()
    approvals = build_approvals()
    pending = sum(1 for item in approvals if item["status"] == "pending")
    unique_run_ids = {str(r["run_id"]) for r in runs if r.get("run_id")}

    return {
        "active_agents": 9,
        "test_runs_today": len(unique_run_ids),
        "avg_latency_ms": int(sum(r["latency_ms"] for r in runs) / len(runs)) if runs else 0,
        "human_review_queue": pending,
        "failed_runs": sum(1 for r in runs if r["status"] == "failed"),
        "pending_approvals": pending,
    }

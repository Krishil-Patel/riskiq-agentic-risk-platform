from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from risk_intelligence_ai.platform.db.session import get_conn, sql_literal


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _infer_agent_id(action: str, payload: dict | None) -> int | None:
    if isinstance(payload, dict):
        agent_id = payload.get("agent_id")
        if isinstance(agent_id, int):
            return agent_id
        if payload.get("execution_id"):
            return 1
        if payload.get("feature_set") and payload.get("publication_id"):
            return 2
        if payload.get("model_version") and payload.get("experiment_id"):
            return 8
        if payload.get("report_id"):
            return 9
        if payload.get("forecast_run_id"):
            return 5

    prefix_map = (
        ("batch_control_", 1),
        ("batch_incident_", 1),
        ("feature_analysis_", 2),
        ("fraud_", 3),
        ("anomaly_", 4),
        ("forecast_", 5),
        ("customer_comm_", 6),
        ("customer_communication_", 6),
        ("workflow_", 7),
        ("case_workflow_", 7),
        ("model_validation_", 8),
        ("reporting_", 9),
        ("report_", 9),
    )
    for prefix, agent_id in prefix_map:
        if action.startswith(prefix):
            return agent_id

    exact_map = {
        "load_report_data": 9,
        "cite_sources": 9,
        "draft_narrative": 9,
        "reporting_review": 9,
        "load_forecast": 5,
        "load_actuals": 5,
        "explain_variance": 5,
        "select_template": 6,
        "fill_draft": 6,
        "guardrail_check": 6,
        "business_approval": 6,
        "run_coordinator": 7,
        "human_review": 7,
        "run_upstream_investigations": 7,
        "refresh_upstream": 7,
        "load_eval": 8,
        "compare_thresholds": 8,
        "model_risk_review": 8,
        "load_feature_stats": 2,
        "compare_baseline": 2,
        "ml_review": 2,
        "intake_failure": 1,
        "analyze_dq": 1,
        "ops_review": 1,
    }
    return exact_map.get(action)


class AuditRepository:
    def __init__(self, db_path=None) -> None:
        self._db_path = db_path

    def log_activity(
        self,
        case_id: str,
        action: str,
        *,
        actor_type: str = "system",
        actor_id: str | None = None,
        payload: dict | None = None,
    ) -> str:
        activity_id = uuid.uuid4().hex
        conn = get_conn(self._db_path)
        try:
            conn.execute(
                f"""
                INSERT INTO investigation_activity (
                    activity_id, case_id, actor_type, actor_id,
                    action, payload_json, created_at
                ) VALUES (
                    {sql_literal(activity_id)},
                    {sql_literal(case_id)},
                    {sql_literal(actor_type)},
                    {sql_literal(actor_id)},
                    {sql_literal(action)},
                    {sql_literal(json.dumps(payload) if payload is not None else None)},
                    {sql_literal(_utc_now_iso())}
                )
                """
            )
            conn.commit()
        finally:
            conn.close()
        return activity_id

    def list_events(
        self,
        *,
        case_id: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict]:
        conn = get_conn(self._db_path)
        try:
            where = f"WHERE case_id = {sql_literal(case_id)}" if case_id else ""
            rows = conn.execute(
                f"""
                SELECT activity_id, case_id, actor_type, actor_id, action, payload_json, created_at
                FROM investigation_activity
                {where}
                ORDER BY created_at DESC
                LIMIT {int(limit)} OFFSET {int(offset)}
                """
            ).fetchall()
            raw_results: list[dict] = []
            for row in rows:
                payload = json.loads(row["payload_json"]) if row["payload_json"] else None
                action = row["action"]
                run_id = payload.get("run_id", row["activity_id"]) if isinstance(payload, dict) else row["activity_id"]
                inferred_agent_id = _infer_agent_id(action, payload if isinstance(payload, dict) else None)
                raw_results.append(
                    {
                        "timestamp": row["created_at"],
                        "run_id": run_id,
                        "agent_id": inferred_agent_id,
                        "node": payload.get("node", action) if isinstance(payload, dict) else action,
                        "tool": payload.get("tool") if isinstance(payload, dict) else None,
                        "status": payload.get("status", "completed") if isinstance(payload, dict) else "completed",
                        "latency_ms": payload.get("latency_ms", 0) if isinstance(payload, dict) else 0,
                        "tokens": payload.get("tokens") if isinstance(payload, dict) else None,
                        "cost_estimate": payload.get("cost_estimate") if isinstance(payload, dict) else None,
                        "input_ref": payload.get("input_ref") if isinstance(payload, dict) else None,
                        "output_ref": payload.get("output_ref") if isinstance(payload, dict) else None,
                        "case_id": row["case_id"],
                        "trigger": payload.get("trigger") if isinstance(payload, dict) else None,
                        "_action": action,
                    }
                )

            run_agent_map: dict[str, int] = {}
            for item in raw_results:
                if isinstance(item.get("agent_id"), int) and not str(item.get("_action", "")).startswith("llm_call_"):
                    run_agent_map.setdefault(str(item["run_id"]), int(item["agent_id"]))

            results: list[dict] = []
            for item in raw_results:
                agent_id = item.get("agent_id")
                if not isinstance(agent_id, int):
                    agent_id = run_agent_map.get(str(item["run_id"]), 7)
                results.append(
                    {
                        key: value
                        for key, value in {
                            **item,
                            "agent_id": agent_id,
                        }.items()
                        if key != "_action"
                    }
                )
            return results
        finally:
            conn.close()

    def list_memory_events(
        self,
        *,
        case_id: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict]:
        conn = get_conn(self._db_path)
        try:
            clauses = ["action LIKE '%memory%'"]
            if case_id:
                clauses.append(f"case_id = {sql_literal(case_id)}")
            where = f"WHERE {' AND '.join(clauses)}"
            rows = conn.execute(
                f"""
                SELECT activity_id, case_id, actor_type, actor_id, action, payload_json, created_at
                FROM investigation_activity
                {where}
                ORDER BY created_at DESC
                LIMIT {int(limit)} OFFSET {int(offset)}
                """
            ).fetchall()
            results: list[dict] = []
            for row in rows:
                payload = json.loads(row["payload_json"]) if row["payload_json"] else {}
                results.append(
                    {
                        "id": row["activity_id"],
                        "timestamp": row["created_at"],
                        "case_id": row["case_id"],
                        "event_type": row["action"],
                        "status": payload.get("status", "ok"),
                        "result_count": payload.get("result_count"),
                        "run_id": payload.get("run_id"),
                        "error": payload.get("error"),
                        "payload": payload,
                    }
                )
            return results
        finally:
            conn.close()

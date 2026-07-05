from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from risk_intelligence_ai.platform.db.session import get_conn, sql_literal


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class BatchControlRepository:
    def __init__(self, db_path: Path | None = None) -> None:
        self._db_path = db_path

    def list_batch_executions(self, *, limit: int = 100, offset: int = 0) -> list[dict]:
        conn = get_conn(self._db_path)
        try:
            rows = conn.execute(
                f"""
                SELECT
                    execution_id,
                    pipeline_name,
                    status,
                    trigger_type,
                    started_at,
                    finished_at,
                    failed_stage,
                    records_processed,
                    records_failed,
                    hold_reason
                FROM batch_execution
                ORDER BY started_at DESC
                LIMIT {int(limit)} OFFSET {int(offset)}
                """
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def get_batch_execution(self, execution_id: str) -> dict | None:
        conn = get_conn(self._db_path)
        try:
            row = conn.execute(
                f"""
                SELECT
                    execution_id,
                    pipeline_name,
                    status,
                    trigger_type,
                    started_at,
                    finished_at,
                    failed_stage,
                    records_processed,
                    records_failed,
                    hold_reason
                FROM batch_execution
                WHERE execution_id = {sql_literal(execution_id)}
                """
            ).fetchone()
            return dict(row) if row is not None else None
        finally:
            conn.close()

    def get_dq_rule_results(self, execution_id: str) -> list[dict]:
        conn = get_conn(self._db_path)
        try:
            rows = conn.execute(
                f"""
                SELECT
                    execution_id,
                    rule_id,
                    rule_name,
                    status,
                    severity,
                    dataset_name,
                    failed_records,
                    threshold_value,
                    observed_value,
                    message
                FROM dq_rule_result
                WHERE execution_id = {sql_literal(execution_id)}
                ORDER BY
                    CASE severity
                        WHEN 'critical' THEN 1
                        WHEN 'high' THEN 2
                        WHEN 'medium' THEN 3
                        ELSE 4
                    END,
                    rule_id
                """
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def get_dq_metrics(self, execution_id: str) -> dict:
        rules = self.get_dq_rule_results(execution_id)
        failed_rules = [rule for rule in rules if str(rule.get("status", "")).lower() == "failed"]

        affected_counts: dict[str, int] = {}
        for rule in failed_rules:
            dataset = str(rule.get("dataset_name") or "").strip()
            if not dataset:
                continue
            affected_counts[dataset] = affected_counts.get(dataset, 0) + int(rule.get("failed_records") or 0)

        return {
            "rule_count": len(rules),
            "failed_rule_count": len(failed_rules),
            "affected_counts": affected_counts,
            "total_failed_records": sum(int(rule.get("failed_records") or 0) for rule in failed_rules),
            "critical_rule_count": sum(
                1 for rule in failed_rules if str(rule.get("severity", "")).lower() == "critical"
            ),
        }

    def save_incident_draft(
        self,
        execution_id: str,
        output: dict,
        *,
        updated_by: str = "batch-control-agent",
    ) -> None:
        conn = get_conn(self._db_path)
        try:
            timestamp = _utc_now_iso()
            serialized = json.dumps(output)
            conn.execute(
                f"""
                INSERT INTO batch_incident_draft (
                    execution_id, draft_json, updated_at, updated_by
                ) VALUES (
                    {sql_literal(execution_id)},
                    {sql_literal(serialized)},
                    {sql_literal(timestamp)},
                    {sql_literal(updated_by)}
                )
                ON CONFLICT(execution_id) DO UPDATE SET
                    draft_json = excluded.draft_json,
                    updated_at = excluded.updated_at,
                    updated_by = excluded.updated_by
                """
            )
            conn.commit()
        finally:
            conn.close()

    def get_incident_draft(self, execution_id: str) -> dict | None:
        conn = get_conn(self._db_path)
        try:
            row = conn.execute(
                f"""
                SELECT draft_json
                FROM batch_incident_draft
                WHERE execution_id = {sql_literal(execution_id)}
                """
            ).fetchone()
            if row is None or row["draft_json"] is None:
                return None
            return json.loads(row["draft_json"])
        finally:
            conn.close()

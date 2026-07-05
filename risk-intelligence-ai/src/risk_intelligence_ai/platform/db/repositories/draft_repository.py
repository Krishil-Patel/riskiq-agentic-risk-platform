from __future__ import annotations

import json
from datetime import datetime, timezone

from risk_intelligence_ai.platform.db.session import get_conn, sql_literal


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class DraftRepository:
    FRAUD_DRAFT_FIELD = "fraud_analysis_json"
    ANOMALY_DRAFT_FIELD = "anomaly_analysis_json"
    WORKFLOW_DRAFT_FIELD = "workflow_coordination_json"
    ADJUDICATION_FIELD = "adjudication_outcome_json"

    def __init__(self, db_path=None) -> None:
        self._db_path = db_path

    def save_fraud_draft(
        self,
        case_id: str,
        output: dict,
        *,
        updated_by: str = "fraud-agent",
    ) -> None:
        self._save_draft(case_id, self.FRAUD_DRAFT_FIELD, output, updated_by=updated_by)

    def get_fraud_draft(self, case_id: str) -> dict | None:
        return self._get_draft(case_id, self.FRAUD_DRAFT_FIELD)

    def save_anomaly_draft(
        self,
        case_id: str,
        output: dict,
        *,
        updated_by: str = "anomaly-agent",
    ) -> None:
        self._save_draft(case_id, self.ANOMALY_DRAFT_FIELD, output, updated_by=updated_by)

    def get_anomaly_draft(self, case_id: str) -> dict | None:
        return self._get_draft(case_id, self.ANOMALY_DRAFT_FIELD)

    def save_workflow_draft(
        self,
        case_id: str,
        output: dict,
        *,
        updated_by: str = "workflow-agent",
    ) -> None:
        self._save_draft(case_id, self.WORKFLOW_DRAFT_FIELD, output, updated_by=updated_by)

    def get_workflow_draft(self, case_id: str) -> dict | None:
        return self._get_draft(case_id, self.WORKFLOW_DRAFT_FIELD)

    def get_workflow_draft_record(self, case_id: str) -> dict | None:
        return self._get_draft_record(case_id, self.WORKFLOW_DRAFT_FIELD)

    def save_adjudication(
        self,
        case_id: str,
        outcome: dict,
        *,
        updated_by: str = "workflow-agent",
    ) -> None:
        self._save_draft(case_id, self.ADJUDICATION_FIELD, outcome, updated_by=updated_by)

    def get_adjudication(self, case_id: str) -> dict | None:
        return self._get_draft(case_id, self.ADJUDICATION_FIELD)

    def get_adjudication_record(self, case_id: str) -> dict | None:
        return self._get_draft_record(case_id, self.ADJUDICATION_FIELD)

    CUSTOMER_COMM_FIELD = "customer_communication_json"

    def save_customer_comm_draft(
        self,
        case_id: str,
        output: dict,
        *,
        updated_by: str = "customer-comm-agent",
    ) -> None:
        self._save_draft(case_id, self.CUSTOMER_COMM_FIELD, output, updated_by=updated_by)

    def get_customer_comm_draft(self, case_id: str) -> dict | None:
        return self._get_draft(case_id, self.CUSTOMER_COMM_FIELD)

    def get_customer_comm_draft_record(self, case_id: str) -> dict | None:
        return self._get_draft_record(case_id, self.CUSTOMER_COMM_FIELD)

    def _save_draft(
        self,
        case_id: str,
        field_name: str,
        output: dict,
        *,
        updated_by: str,
    ) -> None:
        conn = get_conn(self._db_path)
        try:
            timestamp = _utc_now_iso()
            serialized = json.dumps(output)
            conn.execute(
                f"""
                INSERT INTO case_workflow_field (
                    case_id, field_name, field_value, field_value_type,
                    updated_at, updated_by
                ) VALUES (
                    {sql_literal(case_id)},
                    {sql_literal(field_name)},
                    {sql_literal(serialized)},
                    'json',
                    {sql_literal(timestamp)},
                    {sql_literal(updated_by)}
                )
                ON CONFLICT(case_id, field_name) DO UPDATE SET
                    field_value = excluded.field_value,
                    field_value_type = excluded.field_value_type,
                    updated_at = excluded.updated_at,
                    updated_by = excluded.updated_by
                """
            )
            conn.commit()
        finally:
            conn.close()

    def _get_draft(self, case_id: str, field_name: str) -> dict | None:
        record = self._get_draft_record(case_id, field_name)
        if record is None:
            return None
        return record["value"]

    def _get_draft_record(self, case_id: str, field_name: str) -> dict | None:
        conn = get_conn(self._db_path)
        try:
            row = conn.execute(
                f"""
                SELECT field_value, updated_at, updated_by FROM case_workflow_field
                WHERE case_id = {sql_literal(case_id)}
                  AND field_name = {sql_literal(field_name)}
                """
            ).fetchone()
            if row is None or row["field_value"] is None:
                return None
            return {
                "value": json.loads(row["field_value"]),
                "updated_at": row["updated_at"],
                "updated_by": row["updated_by"],
            }
        finally:
            conn.close()

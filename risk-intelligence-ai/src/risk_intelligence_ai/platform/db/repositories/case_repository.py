from __future__ import annotations

import sqlite3

from risk_intelligence_ai.platform.db.session import get_conn, sql_literal


def _optional_float(row: sqlite3.Row, key: str) -> float | None:
    value = row[key]
    return float(value) if value is not None else None


def _customer_profile_fields(row: sqlite3.Row) -> dict[str, str | None]:
    return {
        "customer_first_name": row["customer_first_name"],
        "customer_last_name": row["customer_last_name"],
        "customer_email": row["customer_email"],
    }


class CaseRepository:
    def __init__(self, db_path=None) -> None:
        self._db_path = db_path

    def _conn(self) -> sqlite3.Connection:
        return get_conn(self._db_path)

    def _require_case(self, cursor: sqlite3.Cursor, case_id: str) -> sqlite3.Row:
        row = cursor.execute(
            f"""
            SELECT
                case_id,
                entity_id,
                risk_tier,
                batch_execution_id,
                case_status,
                sla_due_at,
                sla_tier,
                evidence_status,
                assigned_queue,
                fraud_score,
                anomaly_score,
                shap_velocity_24h,
                shap_new_device,
                shap_amount_zscore,
                shap_geo_distance_km,
                shap_merchant_category_mismatch,
                baseline_txn_amount_daily_mean,
                baseline_txn_amount_daily_std,
                baseline_txn_count_daily_mean,
                baseline_txn_count_daily_std,
                peer_segment,
                peer_median_daily,
                peer_p95_daily,
                customer_first_name,
                customer_last_name,
                customer_email
            FROM fraud_case
            WHERE case_id = {sql_literal(case_id)}
            """
        ).fetchone()
        if row is None:
            raise ValueError(f"Case not found: {case_id}")
        return row

    def fetch_rule_hits(self, case_id: str) -> list[dict]:
        conn = self._conn()
        try:
            cursor = conn.cursor()
            self._require_case(cursor, case_id)
            rows = cursor.execute(
                f"""
                SELECT
                    rule_id,
                    rule_name,
                    severity,
                    description
                FROM case_rule_hit
                WHERE case_id = {sql_literal(case_id)}
                """
            ).fetchall()
            return [
                {
                    "rule_id": r["rule_id"],
                    "name": r["rule_name"],
                    "severity": r["severity"],
                    "description": r["description"],
                }
                for r in rows
            ]
        finally:
            conn.close()

    def fetch_customer_history(self, case_id: str) -> list[dict]:
        conn = self._conn()
        try:
            cursor = conn.cursor()
            self._require_case(cursor, case_id)
            rows = cursor.execute(
                f"""
                SELECT
                    txn_id,
                    amount,
                    channel,
                    device_id,
                    txn_ts
                FROM case_transaction
                WHERE case_id = {sql_literal(case_id)}
                ORDER BY txn_ts
                """
            ).fetchall()
            return [
                {
                    "txn_id": r["txn_id"],
                    "amount": float(r["amount"]),
                    "channel": r["channel"],
                    "device_id": r["device_id"],
                    "ts": r["txn_ts"],
                }
                for r in rows
            ]
        finally:
            conn.close()

    def fetch_anomaly(self, case_id: str) -> dict | None:
        conn = self._conn()
        try:
            cursor = conn.cursor()
            self._require_case(cursor, case_id)
            row = cursor.execute(
                f"""
                SELECT
                    alert_id,
                    feature,
                    observed_value,
                    expected_min,
                    expected_max
                FROM case_anomaly
                WHERE case_id = {sql_literal(case_id)}
                """
            ).fetchone()
            if row is None:
                return None
            expected_range = None
            if row["expected_min"] is not None or row["expected_max"] is not None:
                expected_range = [
                    float(row["expected_min"]) if row["expected_min"] is not None else None,
                    float(row["expected_max"]) if row["expected_max"] is not None else None,
                ]
            return {
                "alert_id": row["alert_id"],
                "feature": row["feature"],
                "value": float(row["observed_value"]),
                "expected_range": expected_range,
            }
        finally:
            conn.close()

    def get_fraud_case(self, case_id: str) -> dict:
        conn = self._conn()
        try:
            row = self._require_case(conn.cursor(), case_id)
        finally:
            conn.close()

        return {
            "case_id": row["case_id"],
            "entity_id": row["entity_id"],
            "risk_tier": row["risk_tier"],
            "batch_execution_id": row["batch_execution_id"],
            "case_status": row["case_status"],
            "fraud_score": float(row["fraud_score"]),
            "anomaly_score": float(row["anomaly_score"]),
            "shap_velocity_24h": _optional_float(row, "shap_velocity_24h"),
            "shap_new_device": _optional_float(row, "shap_new_device"),
            "shap_amount_zscore": _optional_float(row, "shap_amount_zscore"),
            "shap_geo_distance_km": _optional_float(row, "shap_geo_distance_km"),
            "shap_merchant_category_mismatch": _optional_float(row, "shap_merchant_category_mismatch"),
            "baseline_txn_amount_daily_mean": _optional_float(row, "baseline_txn_amount_daily_mean"),
            "baseline_txn_amount_daily_std": _optional_float(row, "baseline_txn_amount_daily_std"),
            "baseline_txn_count_daily_mean": _optional_float(row, "baseline_txn_count_daily_mean"),
            "baseline_txn_count_daily_std": _optional_float(row, "baseline_txn_count_daily_std"),
            "rule_hits": self.fetch_rule_hits(case_id),
            "customer_history": self.fetch_customer_history(case_id),
            "anomaly": self.fetch_anomaly(case_id),
            **_customer_profile_fields(row),
        }

    def get_workflow_case(self, case_id: str) -> dict:
        conn = self._conn()
        try:
            row = self._require_case(conn.cursor(), case_id)
        finally:
            conn.close()

        return {
            "case_id": row["case_id"],
            "entity_id": row["entity_id"],
            "risk_tier": row["risk_tier"],
            "batch_execution_id": row["batch_execution_id"],
            "case_status": row["case_status"],
            "sla_due_at": row["sla_due_at"],
            "sla_tier": row["sla_tier"],
            "evidence_status": row["evidence_status"],
            "assigned_queue": row["assigned_queue"],
            "fraud_score": float(row["fraud_score"]),
            "anomaly_score": float(row["anomaly_score"]),
            **_customer_profile_fields(row),
        }

    ALLOWED_WORKFLOW_FIELDS = frozenset({
        "case_status",
        "assigned_queue",
        "evidence_status",
    })

    def update_workflow_fields(
        self,
        case_id: str,
        fields: dict[str, str],
        *,
        updated_by: str = "workflow-agent",
    ) -> None:
        if not fields:
            return
        disallowed = set(fields) - self.ALLOWED_WORKFLOW_FIELDS
        if disallowed:
            raise ValueError(f"Disallowed workflow fields: {sorted(disallowed)}")

        conn = self._conn()
        try:
            self._require_case(conn.cursor(), case_id)
            assignments = ", ".join(f"{name} = {sql_literal(value)}" for name, value in fields.items())
            conn.execute(
                f"""
                UPDATE fraud_case
                SET {assignments}
                WHERE case_id = {sql_literal(case_id)}
                """
            )
            conn.commit()
        finally:
            conn.close()

    def list_cases(self, *, limit: int = 100, offset: int = 0) -> list[dict]:
        conn = self._conn()
        try:
            rows = conn.execute(
                f"""
                SELECT
                    case_id,
                    entity_id,
                    risk_tier,
                    case_status,
                    fraud_score,
                    anomaly_score,
                    evidence_status,
                    customer_first_name,
                    customer_last_name
                FROM fraud_case
                ORDER BY case_id
                LIMIT {int(limit)} OFFSET {int(offset)}
                """
            ).fetchall()
            return [
                {
                    "case_id": row["case_id"],
                    "entity_id": row["entity_id"],
                    "risk_tier": row["risk_tier"],
                    "case_status": row["case_status"],
                    "fraud_score": float(row["fraud_score"]),
                    "anomaly_score": float(row["anomaly_score"]),
                    "evidence_status": row["evidence_status"],
                    "customer_name": " ".join(
                        part for part in (row["customer_first_name"], row["customer_last_name"]) if part
                    )
                    or None,
                }
                for row in rows
            ]
        finally:
            conn.close()

    def get_case_detail(self, case_id: str) -> dict:
        workflow = self.get_workflow_case(case_id)
        fraud = self.get_fraud_case(case_id)
        return {
            **workflow,
            "transactions": [
                {
                    "txn_id": t["txn_id"],
                    "amount": t["amount"],
                    "channel": t["channel"],
                    "device_id": t["device_id"],
                    "txn_ts": t["ts"],
                }
                for t in fraud.get("customer_history", [])
            ],
            "rule_hits": fraud.get("rule_hits", []),
            "anomalies": (
                [fraud["anomaly"]] if fraud.get("anomaly") else []
            ),
            "shap": {
                "shap_velocity_24h": fraud.get("shap_velocity_24h"),
                "shap_new_device": fraud.get("shap_new_device"),
                "shap_amount_zscore": fraud.get("shap_amount_zscore"),
                "shap_geo_distance_km": fraud.get("shap_geo_distance_km"),
                "shap_merchant_category_mismatch": fraud.get("shap_merchant_category_mismatch"),
            },
            "customer_email": fraud.get("customer_email"),
            "customer_name": " ".join(
                part
                for part in (fraud.get("customer_first_name"), fraud.get("customer_last_name"))
                if part
            )
            or None,
        }

    def get_anomaly_case(self, case_id: str) -> dict:
        conn = self._conn()
        try:
            row = self._require_case(conn.cursor(), case_id)
        finally:
            conn.close()

        return {
            "case_id": row["case_id"],
            "entity_id": row["entity_id"],
            "batch_execution_id": row["batch_execution_id"],
            "anomaly_score": float(row["anomaly_score"]),
            "baseline_txn_amount_daily_mean": _optional_float(row, "baseline_txn_amount_daily_mean"),
            "baseline_txn_amount_daily_std": _optional_float(row, "baseline_txn_amount_daily_std"),
            "baseline_txn_count_daily_mean": _optional_float(row, "baseline_txn_count_daily_mean"),
            "baseline_txn_count_daily_std": _optional_float(row, "baseline_txn_count_daily_std"),
            "peer_segment": row["peer_segment"],
            "peer_median_daily": _optional_float(row, "peer_median_daily"),
            "peer_p95_daily": _optional_float(row, "peer_p95_daily"),
            "customer_history": self.fetch_customer_history(case_id),
            "anomaly": self.fetch_anomaly(case_id),
            **_customer_profile_fields(row),
        }

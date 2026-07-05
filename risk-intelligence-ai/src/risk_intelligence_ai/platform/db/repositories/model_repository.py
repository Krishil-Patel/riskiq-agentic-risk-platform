from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from risk_intelligence_ai.platform.db.session import get_conn, sql_literal


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class ModelRepository:
    def __init__(self, db_path: Path | None = None) -> None:
        self._db_path = db_path

    def list_model_experiments(self) -> list[dict]:
        conn = get_conn(self._db_path)
        try:
            rows = conn.execute(
                """
                SELECT experiment_id, model_version, feature_set, training_data_ref, status
                FROM model_experiment
                ORDER BY experiment_id DESC
                """
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def get_model_evaluation(self, model_version: str, experiment_id: str | None = None) -> dict | None:
        experiment_filter = (
            f"AND experiment_id = {sql_literal(experiment_id)}" if experiment_id is not None else ""
        )
        conn = get_conn(self._db_path)
        try:
            rows = conn.execute(
                f"""
                SELECT model_version, experiment_id, metric_set, metrics_json, evaluated_at
                FROM model_evaluation
                WHERE model_version = {sql_literal(model_version)}
                  {experiment_filter}
                ORDER BY
                  CASE metric_set
                    WHEN 'test' THEN 1
                    WHEN 'backtest' THEN 2
                    WHEN 'validation' THEN 3
                    WHEN 'train' THEN 4
                    ELSE 5
                  END
                """
            ).fetchall()
            if not rows:
                return None
            aggregate: dict[str, float] = {}
            metric_sets: dict[str, dict[str, float]] = {}
            for row in rows:
                metrics = json.loads(row["metrics_json"])
                metric_sets[str(row["metric_set"])] = metrics
                for key, value in metrics.items():
                    aggregate[f"{row['metric_set']}_{key}"] = float(value)
                    if row["metric_set"] in {"test", "backtest"} and key not in aggregate:
                        aggregate[key] = float(value)
            first = rows[0]
            return {
                "model_version": first["model_version"],
                "experiment_id": first["experiment_id"],
                "metric_set": "aggregate",
                "metrics": aggregate,
                "metric_sets": metric_sets,
                "evaluated_at": first["evaluated_at"],
            }
        finally:
            conn.close()

    def get_model_experiment(self, experiment_id: str) -> dict | None:
        conn = get_conn(self._db_path)
        try:
            row = conn.execute(
                f"""
                SELECT experiment_id, model_version, feature_set, training_data_ref, status
                FROM model_experiment
                WHERE experiment_id = {sql_literal(experiment_id)}
                """
            ).fetchone()
            return dict(row) if row is not None else None
        finally:
            conn.close()

    def get_thresholds(self, model_name: str) -> dict | None:
        conn = get_conn(self._db_path)
        try:
            row = conn.execute(
                f"""
                SELECT model_name, thresholds_json, approved_by, approved_at
                FROM model_threshold
                WHERE model_name = {sql_literal(model_name)}
                """
            ).fetchone()
            if row is None:
                return None
            return {
                "model_name": row["model_name"],
                "thresholds": json.loads(row["thresholds_json"]),
                "approved_by": row["approved_by"],
                "approved_at": row["approved_at"],
            }
        finally:
            conn.close()

    def save_validation_draft(
        self,
        model_version: str,
        experiment_id: str,
        output: dict,
        *,
        updated_by: str = "model-validation-agent",
    ) -> None:
        conn = get_conn(self._db_path)
        try:
            timestamp = _utc_now_iso()
            serialized = json.dumps(output)
            conn.execute(
                f"""
                INSERT INTO model_validation_draft (
                    model_version, experiment_id, draft_json, updated_at, updated_by
                ) VALUES (
                    {sql_literal(model_version)},
                    {sql_literal(experiment_id)},
                    {sql_literal(serialized)},
                    {sql_literal(timestamp)},
                    {sql_literal(updated_by)}
                )
                ON CONFLICT(model_version, experiment_id) DO UPDATE SET
                    draft_json = excluded.draft_json,
                    updated_at = excluded.updated_at,
                    updated_by = excluded.updated_by
                """
            )
            conn.commit()
        finally:
            conn.close()

    def get_validation_draft(self, model_version: str, experiment_id: str) -> dict | None:
        conn = get_conn(self._db_path)
        try:
            row = conn.execute(
                f"""
                SELECT draft_json
                FROM model_validation_draft
                WHERE model_version = {sql_literal(model_version)}
                  AND experiment_id = {sql_literal(experiment_id)}
                """
            ).fetchone()
            if row is None or row["draft_json"] is None:
                return None
            return json.loads(row["draft_json"])
        finally:
            conn.close()

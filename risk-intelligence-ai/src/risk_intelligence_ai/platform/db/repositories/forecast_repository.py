from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from risk_intelligence_ai.contexts.forecast_explanation.domain.models import (
    DriverAttribution,
    ForecastActual,
    ForecastPoint,
    ForecastRun,
    Horizon,
)
from risk_intelligence_ai.platform.db.session import get_conn, sql_literal


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class ForecastRepository:
    def __init__(self, db_path: Path | None = None) -> None:
        self._db_path = db_path

    def get_forecast_run(self, forecast_run_id: str, horizon: Horizon) -> ForecastRun | None:
        conn = get_conn(self._db_path)
        try:
            row = conn.execute(
                f"""
                SELECT forecast_run_id, batch_execution_id, horizon, metric, unit, produced_at, status
                FROM forecast_run
                WHERE forecast_run_id = {sql_literal(forecast_run_id)}
                  AND horizon = {sql_literal(horizon)}
                """
            ).fetchone()
            if row is None:
                return None
            return ForecastRun.model_validate(dict(row))
        finally:
            conn.close()

    def get_forecast_points(self, forecast_run_id: str) -> list[ForecastPoint]:
        conn = get_conn(self._db_path)
        try:
            rows = conn.execute(
                f"""
                SELECT period, forecast_value
                FROM forecast_point
                WHERE forecast_run_id = {sql_literal(forecast_run_id)}
                ORDER BY period
                """
            ).fetchall()
            return [ForecastPoint.model_validate(dict(row)) for row in rows]
        finally:
            conn.close()

    def get_actuals(self, forecast_run_id: str) -> list[ForecastActual]:
        conn = get_conn(self._db_path)
        try:
            rows = conn.execute(
                f"""
                SELECT period, actual_value, reconciliation_status, reconciled_at
                FROM forecast_actual
                WHERE forecast_run_id = {sql_literal(forecast_run_id)}
                ORDER BY period
                """
            ).fetchall()
            return [ForecastActual.model_validate(dict(row)) for row in rows]
        finally:
            conn.close()

    def get_drivers(self, forecast_run_id: str) -> list[DriverAttribution]:
        conn = get_conn(self._db_path)
        try:
            rows = conn.execute(
                f"""
                SELECT driver_id, driver_name, attributed_variance, attribution_pct, rank
                FROM forecast_driver
                WHERE forecast_run_id = {sql_literal(forecast_run_id)}
                ORDER BY rank
                """
            ).fetchall()
            return [DriverAttribution.model_validate(dict(row)) for row in rows]
        finally:
            conn.close()

    def list_forecast_runs(self, *, limit: int = 100, offset: int = 0) -> list[dict]:
        conn = get_conn(self._db_path)
        try:
            rows = conn.execute(
                f"""
                SELECT forecast_run_id, batch_execution_id, horizon, metric, unit, produced_at, status
                FROM forecast_run
                ORDER BY produced_at DESC
                LIMIT {int(limit)} OFFSET {int(offset)}
                """
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def get_forecast_run_detail(self, forecast_run_id: str, *, horizon: Horizon = "daily") -> dict | None:
        run = self.get_forecast_run(forecast_run_id, horizon)
        if run is None:
            return None
        points = self.get_forecast_points(forecast_run_id)
        actuals = self.get_actuals(forecast_run_id)
        drivers = self.get_drivers(forecast_run_id)
        actual_by_period = {a.period: a.actual_value for a in actuals}
        forecast_points = [
            {
                "period": p.period,
                "forecast_value": p.forecast_value,
                "actual_value": actual_by_period.get(p.period),
            }
            for p in points
        ]
        return {
            **run.model_dump(),
            "forecast_points": forecast_points,
            "actuals": [a.model_dump() for a in actuals],
            "drivers": [d.model_dump() for d in drivers],
        }

    def save_explanation_draft(
        self,
        forecast_run_id: str,
        horizon: Horizon,
        output: dict,
        *,
        updated_by: str = "forecast-agent",
    ) -> None:
        conn = get_conn(self._db_path)
        try:
            timestamp = _utc_now_iso()
            serialized = json.dumps(output)
            conn.execute(
                f"""
                INSERT INTO forecast_explanation_draft (
                    forecast_run_id, horizon, draft_json, updated_at, updated_by
                ) VALUES (
                    {sql_literal(forecast_run_id)},
                    {sql_literal(horizon)},
                    {sql_literal(serialized)},
                    {sql_literal(timestamp)},
                    {sql_literal(updated_by)}
                )
                ON CONFLICT(forecast_run_id, horizon) DO UPDATE SET
                    draft_json = excluded.draft_json,
                    updated_at = excluded.updated_at,
                    updated_by = excluded.updated_by
                """
            )
            conn.commit()
        finally:
            conn.close()

    def get_explanation_draft(self, forecast_run_id: str, horizon: Horizon) -> dict | None:
        conn = get_conn(self._db_path)
        try:
            row = conn.execute(
                f"""
                SELECT draft_json
                FROM forecast_explanation_draft
                WHERE forecast_run_id = {sql_literal(forecast_run_id)}
                  AND horizon = {sql_literal(horizon)}
                """
            ).fetchone()
            if row is None or row["draft_json"] is None:
                return None
            return json.loads(row["draft_json"])
        finally:
            conn.close()

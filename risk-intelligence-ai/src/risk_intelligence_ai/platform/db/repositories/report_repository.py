from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

from risk_intelligence_ai.contexts.forecast_explanation.domain.models import Horizon
from risk_intelligence_ai.platform.db.repositories.forecast_repository import ForecastRepository
from risk_intelligence_ai.platform.db.session import get_conn, sql_literal

METRIC_DEFINITIONS: dict[str, dict[str, str]] = {
    "txn_count": {
        "metric_id": "txn_count",
        "name": "Transaction Count",
        "description": "Total number of payment transactions in the reporting period.",
        "unit": "count",
        "category": "volume",
    },
}

REPORT_ID_SEPARATOR = ":"


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_report_id(report_id: str) -> tuple[str, Horizon]:
    if REPORT_ID_SEPARATOR not in report_id:
        raise ValueError(f"Invalid report_id format: {report_id!r}; expected {{forecast_run_id}}:{{horizon}}")
    forecast_run_id, _, horizon = report_id.partition(REPORT_ID_SEPARATOR)
    if not forecast_run_id or horizon not in {"daily", "monthly"}:
        raise ValueError(f"Invalid report_id format: {report_id!r}")
    return forecast_run_id, horizon  # type: ignore[return-value]


def build_report_id(forecast_run_id: str, horizon: Horizon) -> str:
    return f"{forecast_run_id}{REPORT_ID_SEPARATOR}{horizon}"


class ReportRepository:
    def __init__(self, db_path: Path | None = None) -> None:
        self._db_path = db_path
        self._forecast_repository = ForecastRepository(db_path)

    @property
    def forecast_repository(self) -> ForecastRepository:
        return self._forecast_repository

    def list_reports(self, *, limit: int = 100, offset: int = 0) -> list[dict]:
        runs = self._forecast_repository.list_forecast_runs(limit=limit, offset=offset)
        return [
            {
                "report_id": build_report_id(run["forecast_run_id"], run["horizon"]),
                "report_type": "forecasting",
                "forecast_run_id": run["forecast_run_id"],
                "horizon": run["horizon"],
                "metric": run["metric"],
                "unit": run["unit"],
                "status": run["status"],
                "produced_at": run["produced_at"],
                "batch_execution_id": run["batch_execution_id"],
            }
            for run in runs
            if run.get("status") == "reconciled"
        ]

    def get_report_dataset(self, report_id: str) -> dict | None:
        forecast_run_id, horizon = parse_report_id(report_id)
        detail = self._forecast_repository.get_forecast_run_detail(forecast_run_id, horizon=horizon)
        if detail is None:
            return None
        if detail.get("status") != "reconciled":
            raise ValueError(f"Report dataset not finalized for {report_id}")

        forecast_points = detail.get("forecast_points", [])
        periods = [point["period"] for point in forecast_points if point.get("period")]
        period_range = f"{periods[0]} to {periods[-1]}" if periods else ""

        residuals: list[float] = []
        pct_variances: list[float] = []
        for point in forecast_points:
            actual_value = point.get("actual_value")
            forecast_value = point.get("forecast_value")
            if actual_value is None or forecast_value is None:
                continue
            residual = actual_value - forecast_value
            residuals.append(residual)
            if forecast_value != 0:
                pct_variances.append((residual / forecast_value) * 100.0)

        current_forecast_explanation = self._forecast_repository.get_explanation_draft(forecast_run_id, horizon)

        return {
            "report_id": report_id,
            "report_type": "forecasting",
            "forecast_run_id": forecast_run_id,
            "horizon": horizon,
            "period": period_range,
            "metric": detail.get("metric", "txn_count"),
            "unit": detail.get("unit", "count"),
            "batch_execution_id": detail.get("batch_execution_id", ""),
            "produced_at": detail.get("produced_at", ""),
            "status": detail.get("status", ""),
            "forecast_points": forecast_points,
            "actuals": detail.get("actuals", []),
            "drivers": detail.get("drivers", []),
            "aggregates": {
                "mae": mean(abs(value) for value in residuals) if residuals else None,
                "net_residual": sum(residuals) if residuals else None,
                "variance_pct": pct_variances[-1] if pct_variances else None,
            },
            "current_forecast_explanation": current_forecast_explanation,
            "explanation_draft": current_forecast_explanation,
            "source_datasets": [
                forecast_run_id,
                "reconciled_actuals",
                "driver_attribution_table",
                *(["forecast_explanation_draft"] if current_forecast_explanation else []),
            ],
        }

    def get_metric_definitions(self, report_id: str) -> list[dict]:
        dataset = self.get_report_dataset(report_id)
        if dataset is None:
            return []
        metric_name = str(dataset.get("metric", "txn_count"))
        definition = METRIC_DEFINITIONS.get(metric_name)
        if definition is None:
            return [
                {
                    "metric_id": metric_name,
                    "name": metric_name,
                    "description": f"Authoritative metric {metric_name} from finalized report dataset.",
                    "unit": dataset.get("unit", ""),
                    "category": "report",
                }
            ]
        return [definition]

    def save_narrative_draft(
        self,
        report_id: str,
        output: dict,
        *,
        updated_by: str = "reporting-agent",
    ) -> None:
        conn = get_conn(self._db_path)
        try:
            timestamp = _utc_now_iso()
            serialized = json.dumps(output)
            conn.execute(
                f"""
                INSERT INTO report_narrative_draft (
                    report_id, draft_json, updated_at, updated_by
                ) VALUES (
                    {sql_literal(report_id)},
                    {sql_literal(serialized)},
                    {sql_literal(timestamp)},
                    {sql_literal(updated_by)}
                )
                ON CONFLICT(report_id) DO UPDATE SET
                    draft_json = excluded.draft_json,
                    updated_at = excluded.updated_at,
                    updated_by = excluded.updated_by
                """
            )
            conn.commit()
        finally:
            conn.close()

    def get_narrative_draft(self, report_id: str) -> dict | None:
        conn = get_conn(self._db_path)
        try:
            row = conn.execute(
                f"""
                SELECT draft_json
                FROM report_narrative_draft
                WHERE report_id = {sql_literal(report_id)}
                """
            ).fetchone()
            if row is None or row["draft_json"] is None:
                return None
            return json.loads(row["draft_json"])
        finally:
            conn.close()

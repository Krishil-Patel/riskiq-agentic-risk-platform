from __future__ import annotations

from risk_intelligence_ai.contexts.reporting.domain.models import KeyMovement, ReportMetric, ReportNarrativeOutput
from risk_intelligence_ai.platform.db.repositories.report_repository import (
    ReportRepository,
    build_report_id,
    parse_report_id,
)
from risk_intelligence_ai.shared.policies.report_grounding import validate_report_output


def test_parse_report_id():
    run_id, horizon = parse_report_id("forecast_run_daily_002:daily")
    assert run_id == "forecast_run_daily_002"
    assert horizon == "daily"


def test_build_report_id_round_trip():
    report_id = build_report_id("forecast_run_daily_002", "daily")
    assert report_id == "forecast_run_daily_002:daily"


def test_get_report_dataset_from_forecast_tables(tmp_db):
    repo = ReportRepository(tmp_db["db_path"])
    dataset = repo.get_report_dataset("forecast_run_daily_002:daily")

    assert dataset is not None
    assert dataset["report_type"] == "forecasting"
    assert dataset["metric"] == "txn_count"
    assert len(dataset["forecast_points"]) == 3
    assert "reconciled_actuals" in dataset["source_datasets"]


def test_get_metric_definitions_for_txn_count(tmp_db):
    repo = ReportRepository(tmp_db["db_path"])
    definitions = repo.get_metric_definitions("forecast_run_daily_002:daily")

    assert len(definitions) == 1
    assert definitions[0]["metric_id"] == "txn_count"


def test_list_reports_includes_reconciled_runs(tmp_db):
    repo = ReportRepository(tmp_db["db_path"])
    reports = repo.list_reports()

    report_ids = {item["report_id"] for item in reports}
    assert "forecast_run_daily_002:daily" in report_ids


def test_validate_report_output_requires_citations():
    output = ReportNarrativeOutput(
        narrative="Transaction count was 9840 on 2025-06-18.",
        key_movements=[
            KeyMovement(
                metric_id="txn_count",
                direction="down",
                magnitude="9840 vs prior 12400 count",
                period="2025-06-18",
                narrative="Actual count was 9840.",
            )
        ],
        cited_datasets=[],
        period="2025-06-16 to 2025-06-18",
        report_id="forecast_run_daily_002:daily",
    )
    metrics = [
        ReportMetric(
            metric_id="txn_count",
            name="txn_count",
            value=9840,
            unit="count",
            period="2025-06-18",
            prior_value=12400,
        )
    ]
    report_dataset = {
        "source_datasets": ["forecast_run_daily_002", "reconciled_actuals", "driver_attribution_table"],
    }

    errors = validate_report_output(output, metrics=metrics, report_dataset=report_dataset)

    assert any("cited_datasets" in error for error in errors)


def test_validate_report_output_flags_unknown_figures():
    output = ReportNarrativeOutput(
        narrative="Volume reached 999999 transactions.",
        key_movements=[
            KeyMovement(
                metric_id="txn_count",
                direction="up",
                magnitude="999999 count",
                period="2025-06-18",
                narrative="Unexpected spike.",
            )
        ],
        cited_datasets=["forecast_run_daily_002", "reconciled_actuals", "driver_attribution_table"],
        period="2025-06-16 to 2025-06-18",
        report_id="forecast_run_daily_002:daily",
    )
    metrics = [
        ReportMetric(
            metric_id="txn_count",
            name="txn_count",
            value=9840,
            unit="count",
            period="2025-06-18",
            prior_value=12400,
        )
    ]
    report_dataset = {
        "source_datasets": ["forecast_run_daily_002", "reconciled_actuals", "driver_attribution_table"],
    }

    errors = validate_report_output(output, metrics=metrics, report_dataset=report_dataset)

    assert any("uncited figures" in error for error in errors)

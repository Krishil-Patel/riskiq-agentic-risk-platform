from risk_intelligence_ai.platform.db.repositories.forecast_repository import ForecastRepository


def test_forecast_repository_loads_seeded_daily_run(tmp_db):
    repo = ForecastRepository(tmp_db["db_path"])

    forecast_run = repo.get_forecast_run("forecast_run_daily_002", "daily")
    points = repo.get_forecast_points("forecast_run_daily_002")
    actuals = repo.get_actuals("forecast_run_daily_002")
    drivers = repo.get_drivers("forecast_run_daily_002")

    assert forecast_run is not None
    assert forecast_run.batch_execution_id == "batch_2025-06-18"
    assert len(points) == 3
    assert len(actuals) == 3
    assert drivers[0].driver_name == "web_channel_surge"


def test_forecast_repository_draft_round_trip(tmp_db):
    repo = ForecastRepository(tmp_db["db_path"])
    output = {
        "forecast_run_id": "forecast_run_daily_002",
        "horizon": "daily",
        "variance_summary": "test summary",
        "narrative": "test narrative",
        "non_authoritative": True,
        "review_status": "approved",
    }

    repo.save_explanation_draft("forecast_run_daily_002", "daily", output)
    loaded = repo.get_explanation_draft("forecast_run_daily_002", "daily")

    assert loaded is not None
    assert loaded["variance_summary"] == "test summary"

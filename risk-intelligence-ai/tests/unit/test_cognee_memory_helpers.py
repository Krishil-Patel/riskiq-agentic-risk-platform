from __future__ import annotations

from unittest.mock import patch

from risk_intelligence_ai.platform.cognee import memory as cognee_memory


def test_truncate_memory_context_short_text_unchanged():
    text = "Short prior context."
    assert cognee_memory.truncate_memory_context(text) == text


def test_truncate_memory_context_long_text(monkeypatch):
    monkeypatch.setenv("COGNEE_MEMORY_CONTEXT_MAX_CHARS", "600")
    text = "x" * 1000
    truncated = cognee_memory.truncate_memory_context(text)
    assert truncated is not None
    assert len(truncated) < len(text)
    assert truncated.endswith("[memory context truncated]")


def test_recall_top_k_reads_env(monkeypatch):
    monkeypatch.setenv("COGNEE_RECALL_TOP_K", "3")
    assert cognee_memory.recall_top_k() == 3


def test_recall_top_k_minimum_one(monkeypatch):
    monkeypatch.setenv("COGNEE_RECALL_TOP_K", "0")
    assert cognee_memory.recall_top_k() == 1


def test_recall_top_k_default_is_one(monkeypatch):
    monkeypatch.delenv("COGNEE_RECALL_TOP_K", raising=False)
    assert cognee_memory.recall_top_k() == 1


def test_filter_results_excluding_case_skips_same_forecast_run_id():
    results = [
        {
            "text": (
                'Forecast explanation reference for forecast_run_daily_001.\n'
                '{"forecast_run_id": "forecast_run_daily_001"}'
            )
        },
        {
            "text": (
                'Forecast explanation reference for forecast_run_daily_002.\n'
                '{"forecast_run_id": "forecast_run_daily_002"}'
            )
        },
    ]
    filtered = cognee_memory.filter_results_excluding_case(results, "forecast_run_daily_001")
    assert len(filtered) == 1
    assert cognee_memory._extract_recall_text(filtered[0]) is not None
    assert "forecast_run_daily_002" in cognee_memory._extract_recall_text(filtered[0])


def test_filter_results_excluding_case_skips_same_case_id():
    results = [
        {"text": 'Fraud investigation reference for case case_001.\n{"case_id": "case_001"}'},
        {"text": 'Fraud investigation reference for case case_002.\n{"case_id": "case_002"}'},
    ]
    filtered = cognee_memory.filter_results_excluding_case(results, "case_001")
    assert len(filtered) == 1
    assert cognee_memory._extract_recall_text(filtered[0]) is not None
    assert "case_002" in cognee_memory._extract_recall_text(filtered[0])


def test_recall_prior_returns_none_for_missing_dataset(monkeypatch):
    monkeypatch.setenv("COGNEE_ENABLED", "true")
    monkeypatch.setenv("COGNEE_AUTO_BOOTSTRAP", "false")

    async def raise_missing(*, query: str, top_k: int, dataset_name: str):
        raise RuntimeError("DatasetNotFoundError: No datasets found. (Status code: 404)")

    with patch(
        "risk_intelligence_ai.platform.cognee.memory._recall_async",
        side_effect=raise_missing,
    ):
        recalled = cognee_memory.recall_prior(
            dataset_name="anomaly_investigation",
            query="test",
            case_id="case_001",
        )

    assert recalled is None


def test_recall_prior_bootstraps_missing_dataset(monkeypatch):
    monkeypatch.setenv("COGNEE_ENABLED", "true")
    monkeypatch.setenv("COGNEE_AUTO_BOOTSTRAP", "true")

    calls = {"count": 0}

    async def recall(*, query: str, top_k: int, dataset_name: str):
        calls["count"] += 1
        if calls["count"] == 1:
            raise RuntimeError("DatasetNotFoundError: No datasets found. (Status code: 404)")
        return [{"text": "Prior anomaly reference for case case_002."}]

    with (
        patch("risk_intelligence_ai.platform.cognee.memory._recall_async", side_effect=recall),
        patch(
            "risk_intelligence_ai.platform.cognee.bootstrap.bootstrap_dataset",
            return_value=True,
        ) as bootstrap,
    ):
        recalled = cognee_memory.recall_prior(
            dataset_name="anomaly_investigation",
            query="test",
            case_id="case_001",
        )

    bootstrap.assert_called_once_with("anomaly_investigation", case_id="case_001")
    assert recalled is not None
    assert "Prior anomaly reference" in recalled

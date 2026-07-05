from __future__ import annotations

from risk_intelligence_ai.platform.cognee.influence import (
    ADVISORY_PREFIX,
    build_memory_influence_summary,
    extract_prior_references,
)


def test_extract_prior_references_finds_case_ids():
    text = "Prior workflow for case_001 escalated SLA breach; case_002 was similar."
    refs = extract_prior_references(text)
    assert refs == ["case_001", "case_002"]


def test_extract_prior_references_finds_forecast_runs():
    text = "Forecast context from forecast_run_june_daily informed drivers."
    refs = extract_prior_references(text)
    assert refs == ["forecast_run_june_daily"]


def test_extract_prior_references_deduplicates():
    text = "case_001 and case_001 again"
    refs = extract_prior_references(text)
    assert refs == ["case_001"]


def test_extract_prior_references_empty_input():
    assert extract_prior_references(None) == []
    assert extract_prior_references("") == []
    assert extract_prior_references("   ") == []


def test_build_memory_influence_summary_from_llm_note():
    result = build_memory_influence_summary(
        memory_context="Prior case_001 workflow.",
        influence_note="Prior SLA breach pattern informed escalation emphasis.",
    )
    assert result == f"{ADVISORY_PREFIX} Prior SLA breach pattern informed escalation emphasis."


def test_build_memory_influence_summary_normalizes_existing_prefix():
    note = f"{ADVISORY_PREFIX} Already prefixed."
    result = build_memory_influence_summary(
        memory_context="case_001 context",
        influence_note=note,
    )
    assert result == note


def test_build_memory_influence_summary_fallback_with_refs():
    result = build_memory_influence_summary(
        memory_context="Approved workflow for case_001 with SLA breach escalation.",
    )
    assert result is not None
    assert result.startswith(ADVISORY_PREFIX)
    assert "case_001" in result


def test_build_memory_influence_summary_fallback_without_refs():
    result = build_memory_influence_summary(
        memory_context="Generic prior workflow guidance without explicit IDs.",
    )
    assert result is not None
    assert result.startswith(ADVISORY_PREFIX)
    assert "Prior workflow memory" in result


def test_build_memory_influence_summary_returns_none_without_context_or_note():
    assert build_memory_influence_summary(memory_context=None) is None
    assert build_memory_influence_summary(memory_context="") is None
    assert build_memory_influence_summary(memory_context=None, influence_note=None) is None

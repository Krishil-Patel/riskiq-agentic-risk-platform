from unittest.mock import MagicMock, patch

from risk_intelligence_ai.contexts.case_workflow.agents._deps import (
    reset_coordinator_deps,
    set_upstream_graphs,
)
from risk_intelligence_ai.contexts.case_workflow.agents.coordinator import build_coordinator_agent


def test_build_coordinator_agent_is_summary_only_without_subagents(tmp_db, fraud_graph, anomaly_graph):
    reset_coordinator_deps()
    set_upstream_graphs(
        fraud_graph_getter=lambda: fraud_graph,
        anomaly_graph_getter=lambda: anomaly_graph,
    )

    with patch("deepagents.create_deep_agent") as mock_create:
        mock_create.return_value = MagicMock()
        build_coordinator_agent()

    assert mock_create.called
    kwargs = mock_create.call_args.kwargs
    assert "subagents" not in kwargs or kwargs.get("subagents") in (None, [])
    assert kwargs["response_format"].__name__ == "CoordinationSummaryDraft"
    assert "update_case_status_tool" in kwargs["interrupt_on"]

import json

from langchain_core.messages import HumanMessage

from risk_intelligence_ai.contexts.case_workflow.agents.subagents._bridge import (
    extract_case_id,
    extract_parent_thread_id,
)
from risk_intelligence_ai.contexts.case_workflow.agents.subagents.fraud_adapter import (
    build_fraud_adapter_graph,
)


def test_extract_case_id_from_json():
    text = json.dumps({"case_id": "case_001", "parent_thread_id": "thread-1"})
    assert extract_case_id(text) == "case_001"
    assert extract_parent_thread_id(text) == "thread-1"


def test_fraud_adapter_invokes_graph_and_returns_messages(fraud_graph):
    adapter = build_fraud_adapter_graph(graph_getter=lambda: fraud_graph)
    result = adapter.invoke(
        {
            "messages": [
                HumanMessage(
                    content=json.dumps(
                        {"case_id": "case_001", "parent_thread_id": "workflow-thread"}
                    )
                )
            ]
        }
    )

    assert result["messages"]
    payload = json.loads(result["messages"][-1].content)
    assert payload["summary"]
    assert result["structured_response"] is not None


def test_anomaly_adapter_invokes_graph_and_returns_messages(anomaly_graph):
    from risk_intelligence_ai.contexts.case_workflow.agents.subagents.anomaly_adapter import (
        build_anomaly_adapter_graph,
    )

    adapter = build_anomaly_adapter_graph(graph_getter=lambda: anomaly_graph)
    result = adapter.invoke(
        {
            "messages": [
                HumanMessage(
                    content=json.dumps(
                        {"case_id": "case_001", "parent_thread_id": "workflow-thread"}
                    )
                )
            ]
        }
    )

    assert result["messages"]
    payload = json.loads(result["messages"][-1].content)
    assert payload["explanation"]
    assert result["structured_response"] is not None

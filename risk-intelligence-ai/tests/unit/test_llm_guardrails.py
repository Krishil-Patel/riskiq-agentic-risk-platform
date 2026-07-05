from unittest.mock import MagicMock, patch

from langchain.agents.middleware import PIIMiddleware
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from risk_intelligence_ai.contexts.fraud_investigation.agents.narrative import (
    fraud_narrative_system_prompt,
    narrative_middleware,
)
from risk_intelligence_ai.platform.llm.invoke import (
    AgentInvocationContext,
    audit_llm_call_complete,
    audit_llm_call_start,
    invoke_structured,
)


class SampleResponse(BaseModel):
    summary: str


def test_narrative_middleware_includes_runtime_and_pii_rules():
    middleware = narrative_middleware()

    assert len(middleware) == 6
    assert middleware[0] is audit_llm_call_start
    assert middleware[1] is audit_llm_call_complete
    assert middleware[2] is fraud_narrative_system_prompt

    pii_rules = [item for item in middleware if isinstance(item, PIIMiddleware)]
    assert len(pii_rules) == 3

    configs = [
        (m.pii_type, m.strategy, m.apply_to_input, m.apply_to_output) for m in pii_rules
    ]
    assert ("email", "redact", True, True) in configs
    assert ("credit_card", "mask", True, False) in configs
    assert ("ip", "redact", True, False) in configs


def test_invoke_structured_passes_runtime_context_to_create_agent_and_invoke():
    llm = MagicMock()
    messages = [HumanMessage(content="contact user@example.com")]
    expected = SampleResponse(summary="ok")
    context = AgentInvocationContext(
        case_id="case_001",
        run_id="run_abc",
        thread_id="thread_xyz",
        prompt_version="v1",
    )

    mock_agent = MagicMock()
    mock_agent.invoke.return_value = {"structured_response": expected}

    with patch(
        "risk_intelligence_ai.platform.llm.invoke.create_agent",
        return_value=mock_agent,
    ) as create_agent_mock:
        result = invoke_structured(
            llm,
            SampleResponse,
            messages,
            context=context,
            middleware=narrative_middleware(),
        )

    create_agent_mock.assert_called_once()
    _, kwargs = create_agent_mock.call_args
    assert kwargs["context_schema"] is AgentInvocationContext
    assert kwargs["system_prompt"] is None
    assert len(kwargs["middleware"]) == 6

    mock_agent.invoke.assert_called_once()
    invoke_args, invoke_kwargs = mock_agent.invoke.call_args
    assert invoke_args[0] == {"messages": messages}
    assert invoke_args[1] == {"configurable": {"thread_id": "thread_xyz"}}
    assert invoke_kwargs["context"] == context
    assert result == expected


def test_invoke_structured_defaults_to_no_middleware():
    llm = MagicMock()
    messages = [HumanMessage(content="hello")]
    expected = SampleResponse(summary="ok")

    mock_agent = MagicMock()
    mock_agent.invoke.return_value = {"structured_response": expected}

    with patch(
        "risk_intelligence_ai.platform.llm.invoke.create_agent",
        return_value=mock_agent,
    ) as create_agent_mock:
        invoke_structured(llm, SampleResponse, messages)

    _, kwargs = create_agent_mock.call_args
    assert kwargs["middleware"] == []


def test_invoke_structured_allows_custom_middleware_override():
    llm = MagicMock()
    messages = [HumanMessage(content="hello")]
    expected = SampleResponse(summary="ok")
    custom = [PIIMiddleware("url", strategy="block")]

    mock_agent = MagicMock()
    mock_agent.invoke.return_value = {"structured_response": expected}

    with patch(
        "risk_intelligence_ai.platform.llm.invoke.create_agent",
        return_value=mock_agent,
    ) as create_agent_mock:
        result = invoke_structured(
            llm,
            SampleResponse,
            messages,
            middleware=custom,
        )

    _, kwargs = create_agent_mock.call_args
    assert kwargs["middleware"] == custom
    assert result == expected


def test_invoke_structured_keeps_explicit_system_prompt():
    llm = MagicMock()
    messages = [
        SystemMessage(content="custom system"),
        HumanMessage(content="hello"),
    ]
    expected = SampleResponse(summary="ok")

    mock_agent = MagicMock()
    mock_agent.invoke.return_value = {"structured_response": expected}

    with patch(
        "risk_intelligence_ai.platform.llm.invoke.create_agent",
        return_value=mock_agent,
    ) as create_agent_mock:
        invoke_structured(llm, SampleResponse, messages)

    _, kwargs = create_agent_mock.call_args
    assert kwargs["system_prompt"] == "custom system"


def test_audit_llm_call_start_logs_with_execution_context():
    ctx = AgentInvocationContext(
        case_id="case_001",
        run_id="run_abc",
        thread_id="thread_xyz",
        prompt_version="v1",
    )
    runtime = MagicMock()
    runtime.context = ctx
    runtime.execution_info = MagicMock(
        thread_id="thread_xyz",
        run_id="inner_run",
        attempt=1,
    )
    audit_logger = MagicMock()

    with patch(
        "risk_intelligence_ai.app.bootstrap.get_container",
        return_value=MagicMock(audit_logger=audit_logger),
    ):
        audit_llm_call_start.before_model({}, runtime)

    audit_logger.log.assert_called_once_with(
        "case_001",
        "llm_call_start",
        payload={
            "run_id": "run_abc",
            "status": "started",
            "prompt_version": "v1",
            "thread_id": "thread_xyz",
            "attempt": 1,
            "execution_run_id": "inner_run",
        },
    )

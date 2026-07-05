from __future__ import annotations

import json
import re
import uuid
from collections.abc import Callable
from typing import Annotated, Any, NotRequired, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, BaseMessage
from langchain_core.runnables import Runnable
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel


class SubagentBridgeState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    structured_response: NotRequired[dict[str, Any] | None]


_CASE_ID_PATTERN = re.compile(r'"case_id"\s*:\s*"([^"]+)"')
_PARENT_THREAD_PATTERN = re.compile(r'"parent_thread_id"\s*:\s*"([^"]+)"')


def _message_text(message: BaseMessage) -> str:
    content = message.content
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text", "")))
        return "\n".join(parts)
    return str(content)


def extract_case_id(text: str) -> str:
    try:
        payload = json.loads(text)
        if isinstance(payload, dict) and payload.get("case_id"):
            return str(payload["case_id"])
    except json.JSONDecodeError:
        pass

    match = _CASE_ID_PATTERN.search(text)
    if match:
        return match.group(1)

    for token in text.split():
        if token.startswith("case_"):
            return token.strip(",.")

    raise ValueError("case_id not found in subagent task description")


def extract_parent_thread_id(text: str) -> str | None:
    try:
        payload = json.loads(text)
        if isinstance(payload, dict) and payload.get("parent_thread_id"):
            return str(payload["parent_thread_id"])
    except json.JSONDecodeError:
        pass

    match = _PARENT_THREAD_PATTERN.search(text)
    if match:
        return match.group(1)
    return None


def build_upstream_thread_id(
    *,
    case_id: str,
    parent_thread_id: str | None,
    suffix: str,
) -> str:
    if parent_thread_id:
        return f"{parent_thread_id}:{suffix}"
    return f"{case_id}:{suffix}:{uuid.uuid4().hex[:8]}"


def invoke_upstream_investigation(
    *,
    case_id: str,
    parent_thread_id: str | None,
    suffix: str,
    graph_getter: Callable[[], Any],
    state_cls: type[BaseModel],
) -> dict[str, Any]:
    thread_id = build_upstream_thread_id(
        case_id=case_id,
        parent_thread_id=parent_thread_id,
        suffix=suffix,
    )
    graph = graph_getter()
    result = graph.invoke(
        state_cls(case_id=case_id, thread_id=thread_id),
        {"configurable": {"thread_id": thread_id}},
    )
    validated = state_cls.model_validate(result)
    output = getattr(validated, "output", None)
    if output is not None:
        return output.model_dump()
    return {"status": "no_output"}


def build_upstream_adapter_graph(
    *,
    suffix: str,
    graph_getter: Callable[[], Any],
    state_cls: type[BaseModel],
) -> Runnable:
    def invoke_upstream(state: SubagentBridgeState) -> SubagentBridgeState:
        messages = state["messages"]
        if not messages:
            raise ValueError("Subagent bridge requires at least one message")

        text = _message_text(messages[-1])
        case_id = extract_case_id(text)
        parent_thread_id = extract_parent_thread_id(text)
        payload = invoke_upstream_investigation(
            case_id=case_id,
            parent_thread_id=parent_thread_id,
            suffix=suffix,
            graph_getter=graph_getter,
            state_cls=state_cls,
        )

        return {
            "messages": [AIMessage(content=json.dumps(payload, default=str))],
            "structured_response": payload,
        }

    builder = StateGraph(SubagentBridgeState)
    builder.add_node("invoke_upstream", invoke_upstream)
    builder.add_edge(START, "invoke_upstream")
    builder.add_edge("invoke_upstream", END)
    return builder.compile()

from __future__ import annotations

import os
from typing import Any

from langchain_core.tools import tool

from risk_intelligence_ai.contexts.case_workflow.domain.models import CoordinationSummaryDraft
from risk_intelligence_ai.contexts.case_workflow.graph.state import WorkflowState
from risk_intelligence_ai.contexts.case_workflow.prompts.coordinator import (
    build_coordinator_messages,
    build_coordinator_system_prompt,
)
from risk_intelligence_ai.contexts.case_workflow.tools.workflow import (
    get_case,
    request_evidence,
    update_case_status,
)
from risk_intelligence_ai.platform.db.repositories.policy_repository import PolicyRepository
from risk_intelligence_ai.platform.llm.factory import get_chat_model
from risk_intelligence_ai.shared.observability.kill_switch import is_kill_switch_active

_coordinator_agent: Any | None = None
_harness_registered = False


def _deny_filesystem_permissions():
    from deepagents.middleware.filesystem import FilesystemPermission

    return [
        FilesystemPermission(operations=["read", "write"], paths=["/**"], mode="deny"),
    ]


def _ensure_workflow_harness_profile(model_name: str) -> None:
    global _harness_registered
    if _harness_registered:
        return

    from deepagents import GeneralPurposeSubagentProfile, HarnessProfileConfig, register_harness_profile

    register_harness_profile(
        f"openai:{model_name}",
        HarnessProfileConfig(
            general_purpose_subagent=GeneralPurposeSubagentProfile(enabled=False),
            excluded_tools=frozenset(
                {
                    "write_todos",
                    "ls",
                    "read_file",
                    "write_file",
                    "edit_file",
                    "glob",
                    "grep",
                    "execute",
                }
            ),
        ),
    )
    _harness_registered = True


def reset_coordinator_agent() -> None:
    global _coordinator_agent, _harness_registered
    _coordinator_agent = None
    _harness_registered = False


@tool
def get_case_tool(case_id: str) -> str:
    """Load workflow case and upstream fraud/anomaly drafts."""
    import json

    return json.dumps(get_case(case_id))


@tool
def request_evidence_tool(case_id: str, evidence_type: str) -> str:
    """Request missing evidence for a case."""
    return request_evidence(case_id, evidence_type).model_dump_json()


@tool
def update_case_status_tool(case_id: str, fields_json: str) -> str:
    """Update scoped workflow fields on a case."""
    return update_case_status(case_id, fields_json).model_dump_json()


def build_coordinator_agent():
    """Build deep agent coordinator (lazy singleton)."""
    global _coordinator_agent
    if _coordinator_agent is not None:
        return _coordinator_agent

    from deepagents import create_deep_agent

    model_name = os.environ["DEFAULT_MODEL_NAME"]
    _ensure_workflow_harness_profile(model_name)
    llm = get_chat_model(model_name)

    policy = PolicyRepository().get_policy_text("workflow_coordinator_v1")
    system_prompt = "\n\n".join([build_coordinator_system_prompt(), policy])

    _coordinator_agent = create_deep_agent(
        model=llm,
        tools=[get_case_tool, request_evidence_tool, update_case_status_tool],
        system_prompt=system_prompt,
        response_format=CoordinationSummaryDraft,
        interrupt_on={
            "update_case_status_tool": True,
            "request_evidence_tool": True,
        },
        permissions=_deny_filesystem_permissions(),
    )
    return _coordinator_agent


def run(state: WorkflowState) -> CoordinationSummaryDraft:
    if is_kill_switch_active():
        from risk_intelligence_ai.contexts.case_workflow.graph.nodes._helpers import (
            build_fallback_summary,
        )

        return CoordinationSummaryDraft(summary=build_fallback_summary(state))

    policy = PolicyRepository().get_policy_text("workflow_coordinator_v1")
    messages = build_coordinator_messages(state, policy_text=policy)
    agent = build_coordinator_agent()

    config: dict[str, Any] = {}
    if state.thread_id:
        config = {"configurable": {"thread_id": state.thread_id}}

    result = agent.invoke({"messages": messages}, config)
    structured = result.get("structured_response")
    if structured is not None:
        return CoordinationSummaryDraft.model_validate(structured)

    for message in reversed(result.get("messages", [])):
        content = getattr(message, "content", None)
        if isinstance(content, str) and content.strip():
            return CoordinationSummaryDraft(summary=content.strip())

    raise ValueError("Deep agent coordinator returned no coordination summary")

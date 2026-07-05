import json
import uuid
from unittest.mock import MagicMock, patch

from risk_intelligence_ai.interfaces.cli._runner import AgentCli, resume_command, run
from risk_intelligence_ai.interfaces.cli.customer import CUSTOMER_CLI
from risk_intelligence_ai.interfaces.cli.workflow import WORKFLOW_CLI


def test_resume_command_uses_make_syntax() -> None:
    thread_id = "abc123"
    assert resume_command(WORKFLOW_CLI, thread_id) == (
        f"make workflow-resume THREAD_ID={thread_id} DECISION=approve"
    )


def test_workflow_run_streams_node_progress_to_stderr_by_default(capsys) -> None:
    mock_graph = MagicMock()
    mock_graph.stream.return_value = [
        {"preflight": {"case_id": "case_001"}},
        {
            "run_upstream_investigations": {
                "case_id": "case_001",
                "fraud_draft": {"summary": "Fraud summary"},
                "anomaly_draft": {"explanation": "Anomaly explanation"},
            }
        },
        {"run_coordinator": {"case_id": "case_001", "coordination_summary": "Ready for review."}},
    ]
    mock_snapshot = MagicMock()
    mock_snapshot.next = ("human_review",)
    mock_snapshot.values = {
        "case_id": "case_001",
        "coordination_summary": "Ready for review.",
        "output": None,
        "validation_status": "valid",
    }
    mock_graph.get_state.return_value = mock_snapshot

    cli = AgentCli(
        name="workflow",
        description="test",
        run_help="test",
        get_graph=lambda: mock_graph,
        state_type=WORKFLOW_CLI.state_type,
        supports_streaming=True,
        stream_by_default=True,
    )

    args = MagicMock(case_id="case_001", thread_id=None, stream=False, no_stream=False)

    with patch(
        "risk_intelligence_ai.interfaces.cli._runner.uuid.uuid4",
        return_value=uuid.UUID("00000000-0000-0000-0000-000000000001"),
    ):
        exit_code = run(cli, args)

    captured = capsys.readouterr()
    stderr_lines = [line for line in captured.err.splitlines() if line.strip()]
    assert any('"event": "node_complete"' in line for line in stderr_lines)
    assert any('"node": "run_upstream_investigations"' in line for line in stderr_lines)

    stdout_payload = json.loads(captured.out)
    assert stdout_payload["thread_id"] == "00000000000000000000000000000001"
    assert stdout_payload["interrupted"] is True
    assert exit_code == 0


def test_customer_run_streams_node_progress_to_stderr_by_default(capsys) -> None:
    mock_graph = MagicMock()
    mock_graph.stream.return_value = [
        {"preflight": {"case_id": "case_001"}},
        {
            "select_template": {
                "case_id": "case_001",
                "template_id": "verify-activity-v1",
                "channel": "email",
            }
        },
        {
            "fill_draft": {
                "case_id": "case_001",
                "subject": "Please verify recent activity",
            }
        },
        {"guardrail_check": {"case_id": "case_001", "validation_status": "valid"}},
    ]
    mock_snapshot = MagicMock()
    mock_snapshot.next = ("business_approval",)
    mock_snapshot.values = {
        "case_id": "case_001",
        "template_id": "verify-activity-v1",
        "subject": "Please verify recent activity",
        "validation_status": "valid",
        "output": None,
    }
    mock_graph.get_state.return_value = mock_snapshot

    cli = AgentCli(
        name="customer",
        description="test",
        run_help="test",
        get_graph=lambda: mock_graph,
        state_type=CUSTOMER_CLI.state_type,
        supports_streaming=True,
        stream_by_default=True,
        supports_hil=True,
    )

    args = MagicMock(case_id="case_001", thread_id=None, stream=False, no_stream=False)

    with patch(
        "risk_intelligence_ai.interfaces.cli._runner.uuid.uuid4",
        return_value=uuid.UUID("00000000-0000-0000-0000-000000000002"),
    ):
        exit_code = run(cli, args)

    captured = capsys.readouterr()
    stderr_lines = [line for line in captured.err.splitlines() if line.strip()]
    assert any('"node": "select_template"' in line for line in stderr_lines)
    assert any('"template_id": "verify-activity-v1"' in line for line in stderr_lines)
    assert any('"node": "fill_draft"' in line for line in stderr_lines)

    stdout_payload = json.loads(captured.out)
    assert stdout_payload["thread_id"] == "00000000000000000000000000000002"
    assert stdout_payload["interrupted"] is True
    assert exit_code == 0

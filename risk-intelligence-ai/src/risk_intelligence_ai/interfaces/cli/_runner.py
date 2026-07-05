from __future__ import annotations

import argparse
import json
import sys
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from langchain_core.runnables import RunnableConfig
from langgraph.types import Command
from pydantic import BaseModel

import risk_intelligence_ai.app.settings  # noqa: F401 — load .env

from risk_intelligence_ai.shared.kernel.diagnostics import AgentDiagnostics, blocking_error, diagnostic_messages


@dataclass(frozen=True)
class AgentCli:
    name: str
    description: str
    run_help: str
    get_graph: Callable[[], Any]
    state_type: type[BaseModel]
    extra_payload: Callable[[BaseModel], dict[str, Any]] | None = None
    build_initial_state: Callable[[argparse.Namespace, str], BaseModel] | None = None
    configure_run_parser: Callable[[argparse.ArgumentParser], None] | None = None
    supports_hil: bool = False
    supports_streaming: bool = False
    stream_by_default: bool = False
    resume_decisions: tuple[str, ...] = ("approve", "reject")


def resume_command(cli: AgentCli, thread_id: str, *, decision: str = "approve") -> str:
    return f"make {cli.name}-resume THREAD_ID={thread_id} DECISION={decision}"


def _build_initial_state(cli: AgentCli, args: argparse.Namespace, thread_id: str) -> BaseModel:
    if cli.build_initial_state is not None:
        return cli.build_initial_state(args, thread_id)
    return cli.state_type(case_id=args.case_id, thread_id=thread_id)


def _extra_payload(cli: AgentCli, state: BaseModel) -> dict[str, Any]:
    if cli.extra_payload is None:
        return {}
    return cli.extra_payload(state)


def _print_diagnostics(state: AgentDiagnostics) -> None:
    for message in diagnostic_messages(state):
        print(f"Warning: {message}", file=sys.stderr)


def _extract_node_progress(node_name: str, update: dict[str, Any]) -> dict[str, Any]:
    event: dict[str, Any] = {
        "event": "node_complete",
        "node": node_name,
        "case_id": update.get("case_id"),
    }

    fraud_draft = update.get("fraud_draft")
    if isinstance(fraud_draft, dict) and fraud_draft.get("summary"):
        event["fraud_summary"] = fraud_draft["summary"]
    elif fraud_draft is not None and not isinstance(fraud_draft, dict) and hasattr(fraud_draft, "summary"):
        event["fraud_summary"] = getattr(fraud_draft, "summary")

    anomaly_draft = update.get("anomaly_draft")
    if isinstance(anomaly_draft, dict) and anomaly_draft.get("explanation"):
        event["anomaly_explanation"] = anomaly_draft["explanation"]
    elif (
        anomaly_draft is not None
        and not isinstance(anomaly_draft, dict)
        and hasattr(anomaly_draft, "explanation")
    ):
        event["anomaly_explanation"] = getattr(anomaly_draft, "explanation")

    if update.get("coordination_summary"):
        event["coordination_summary"] = update["coordination_summary"]

    if update.get("validation_status"):
        event["validation_status"] = update["validation_status"]

    if update.get("review_status"):
        event["review_status"] = update["review_status"]

    if update.get("template_id"):
        event["template_id"] = update["template_id"]

    if update.get("channel"):
        event["channel"] = update["channel"]

    if update.get("forecast_run_id"):
        event["forecast_run_id"] = update["forecast_run_id"]

    if update.get("horizon"):
        event["horizon"] = update["horizon"]

    if update.get("variance_summary"):
        event["variance_summary"] = update["variance_summary"]

    return event


def _emit_progress_event(node_name: str, update: dict[str, Any]) -> None:
    if not isinstance(update, dict):
        return
    event = _extract_node_progress(node_name, update)
    print(json.dumps(event, default=str), file=sys.stderr, flush=True)


def _build_run_payload(
    cli: AgentCli,
    *,
    thread_id: str,
    state: BaseModel,
    interrupted: bool,
) -> dict[str, Any]:
    diagnostics = AgentDiagnostics.model_validate(state.model_dump())
    payload: dict[str, Any] = {
        "thread_id": thread_id,
        "interrupted": interrupted,
        "review_status": getattr(state, "review_status", None),
        **_extra_payload(cli, state),
    }
    output = getattr(state, "output", None)
    if output is not None:
        payload["output"] = output.model_dump()
    elif blocking_error(diagnostics):
        payload["error"] = blocking_error(diagnostics)
    return payload


def _resolve_stream_mode(cli: AgentCli, args: argparse.Namespace) -> bool:
    if not cli.supports_streaming:
        return False
    if getattr(args, "no_stream", False):
        return False
    if getattr(args, "stream", False):
        return True
    return cli.stream_by_default


def run(cli: AgentCli, args: argparse.Namespace) -> int:
    graph = cli.get_graph()
    thread_id = args.thread_id or uuid.uuid4().hex
    config: RunnableConfig = {"configurable": {"thread_id": thread_id}}
    initial_state = _build_initial_state(cli, args, thread_id)

    if _resolve_stream_mode(cli, args):
        for chunk in graph.stream(initial_state, config, stream_mode="updates"):
            if isinstance(chunk, dict):
                for node_name, update in chunk.items():
                    if isinstance(update, dict):
                        _emit_progress_event(node_name, update)
        snapshot = graph.get_state(config)
        state = cli.state_type.model_validate(snapshot.values)
    else:
        result = graph.invoke(initial_state, config)
        state = cli.state_type.model_validate(result)
        snapshot = graph.get_state(config)

    diagnostics = AgentDiagnostics.model_validate(state.model_dump())
    _print_diagnostics(diagnostics)

    interrupted = bool(snapshot.next)
    payload = _build_run_payload(cli, thread_id=thread_id, state=state, interrupted=interrupted)
    print(json.dumps(payload, indent=2))

    if interrupted and cli.supports_hil:
        print(
            f"\nPaused for human review. Resume with:\n  {resume_command(cli, thread_id)}",
            file=sys.stderr,
        )
        return 0

    output = getattr(state, "output", None)
    return 1 if blocking_error(diagnostics) and output is None else 0


def resume(cli: AgentCli, args: argparse.Namespace) -> int:
    graph = cli.get_graph()
    thread_id = str(args.thread_id)
    config: RunnableConfig = {"configurable": {"thread_id": thread_id}}

    result = graph.invoke(
        Command(resume={"decision": args.decision, "feedback": args.feedback}),
        config,
    )
    state = cli.state_type.model_validate(result)
    diagnostics = AgentDiagnostics.model_validate(state.model_dump())
    _print_diagnostics(diagnostics)

    output = getattr(state, "output", None)
    review_status = getattr(state, "review_status", None)

    payload: dict[str, Any] = {
        "thread_id": thread_id,
        "review_status": review_status,
        "interrupted": False,
        **_extra_payload(cli, state),
    }
    if output is not None:
        payload["output"] = output.model_dump()

    print(json.dumps(payload, indent=2))
    return 0 if review_status == "approved" or output is not None else 1


def run_seed_memory_cli(
    *,
    argv: list[str],
    seed_fn: Callable[[list[str] | None], list[dict]],
    description: str,
) -> int:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument(
        "--case-id",
        action="append",
        dest="case_ids",
        help="Case ID to seed (repeatable). Defaults to case_001 and case_002.",
    )
    args = parser.parse_args(argv)
    print(json.dumps(seed_fn(args.case_ids), indent=2))
    return 0


def main(cli: AgentCli) -> None:
    parser = argparse.ArgumentParser(description=cli.description)
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help=cli.run_help)
    if cli.configure_run_parser is not None:
        cli.configure_run_parser(run_parser)
    else:
        run_parser.add_argument("--case-id", required=True, help="Case ID to investigate")
    run_parser.add_argument("--thread-id", help="Optional thread ID for checkpointing")
    if cli.supports_streaming:
        stream_group = run_parser.add_mutually_exclusive_group()
        stream_group.add_argument(
            "--stream",
            action="store_true",
            help="Emit node progress events on stderr while the graph runs",
        )
        stream_group.add_argument(
            "--no-stream",
            action="store_true",
            help="Disable node progress streaming",
        )

    if cli.supports_hil:
        resume_parser = subparsers.add_parser("resume", help="Resume after human review")
        resume_parser.add_argument("--thread-id", required=True, help="Thread ID from run")
        resume_parser.add_argument(
            "--decision",
            required=True,
            choices=list(cli.resume_decisions),
            help="Analyst decision",
        )
        resume_parser.add_argument("--feedback", help="Optional analyst feedback")

    args = parser.parse_args()

    if args.command == "run":
        sys.exit(run(cli, args))
    if args.command == "resume":
        sys.exit(resume(cli, args))

    parser.error(f"unknown command: {args.command}")

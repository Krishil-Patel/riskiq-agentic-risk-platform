from __future__ import annotations

import sqlite3

from langgraph._internal._serde import build_serde_allowlist
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.checkpoint.sqlite import SqliteSaver

from risk_intelligence_ai.app.settings import resolve_env_path
from risk_intelligence_ai.contexts.anomaly_investigation.graph.state import AnomalyState
from risk_intelligence_ai.contexts.case_workflow.graph.state import WorkflowState
from risk_intelligence_ai.contexts.customer_communication.graph.state import CustomerCommState
from risk_intelligence_ai.contexts.customer_communication.graph.state import CustomerCommState
from risk_intelligence_ai.contexts.forecast_explanation.graph.state import ForecastState
from risk_intelligence_ai.contexts.fraud_investigation.graph.state import FraudState

_conn: sqlite3.Connection | None = None
_sqlite_checkpointer: SqliteSaver | None = None


def _checkpoint_serde() -> JsonPlusSerializer:
    allowlist = build_serde_allowlist(
        schemas=[FraudState, AnomalyState, WorkflowState, CustomerCommState, ForecastState]
    )
    return JsonPlusSerializer(allowed_msgpack_modules=tuple(allowlist))


def get_sqlite_checkpointer() -> SqliteSaver:
    global _conn, _sqlite_checkpointer
    if _sqlite_checkpointer is None:
        checkpoint_path = resolve_env_path("CHECKPOINT_PATH")
        checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        _conn = sqlite3.connect(str(checkpoint_path), check_same_thread=False)
        _sqlite_checkpointer = SqliteSaver(_conn, serde=_checkpoint_serde())
    return _sqlite_checkpointer


def get_checkpointer() -> SqliteSaver:
    return get_sqlite_checkpointer()


def reset_checkpointer() -> None:
    global _conn, _sqlite_checkpointer
    if _conn is not None:
        _conn.close()
    _conn = None
    _sqlite_checkpointer = None

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[3]

load_dotenv(PROJECT_ROOT / ".env")

_COGNEE_ENABLED_VALUES = {"1", "true", "yes", "on"}


def _apply_cognee_defaults() -> None:
    if os.environ.get("COGNEE_ENABLED", "false").strip().lower() not in _COGNEE_ENABLED_VALUES:
        return
    # Cognee 1.x enables session-memory LLM caching by default; disable unless opted in.
    os.environ.setdefault("CACHING", "false")


_apply_cognee_defaults()


def resolve_env_path(key: str) -> Path:
    path = Path(os.environ[key])
    if not path.is_absolute():
        return PROJECT_ROOT / path
    return path

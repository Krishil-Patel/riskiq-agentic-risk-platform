import os

import risk_intelligence_ai.app.settings  # noqa: F401 — load .env


class LLMKillSwitchActive(Exception):
    pass


def is_kill_switch_active() -> bool:
    return os.environ["LLM_KILL_SWITCH"].strip().lower() in {"1", "true", "yes", "on"}


def assert_llm_allowed() -> None:
    if is_kill_switch_active():
        raise LLMKillSwitchActive("LLM kill switch is active; all LLM calls are blocked")

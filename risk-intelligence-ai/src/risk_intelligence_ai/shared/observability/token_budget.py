import os

import risk_intelligence_ai.app.settings  # noqa: F401 — load .env


class TokenBudgetExceeded(Exception):
    pass


class TokenBudget:
    def __init__(self, limit: int | None = None) -> None:
        self._limit = limit if limit is not None else int(os.environ["TOKEN_BUDGET_PER_RUN"])
        self._used = 0

    @property
    def used(self) -> int:
        return self._used

    @property
    def remaining(self) -> int:
        return max(0, self._limit - self._used)

    def charge(self, tokens: int) -> None:
        self._used += tokens
        if self._used > self._limit:
            raise TokenBudgetExceeded(
                f"Token budget exceeded: {self._used} > {self._limit}"
            )

    def estimate_and_charge(self, text: str) -> None:
        self.charge(max(1, len(text) // 4))

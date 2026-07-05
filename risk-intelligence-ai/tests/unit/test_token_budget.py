import pytest

from risk_intelligence_ai.shared.observability.token_budget import TokenBudget, TokenBudgetExceeded


def test_token_budget_allows_within_limit():
    budget = TokenBudget(limit=100)
    budget.charge(50)
    assert budget.remaining == 50


def test_token_budget_raises_when_exceeded():
    budget = TokenBudget(limit=10)
    with pytest.raises(TokenBudgetExceeded):
        budget.charge(20)

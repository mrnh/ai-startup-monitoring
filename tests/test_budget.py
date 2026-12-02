import pytest

from startup_monitoring.budget import BudgetGuard, CompanyBudgetExceeded, RunBudgetExceeded
from startup_monitoring.config import Prices

PRICES = Prices(input_per_mtok_eur=1.0, output_per_mtok_eur=5.0, search_per_call_eur=0.01)


def test_cost_of_one_million_input_tokens_is_one_euro():
    g = BudgetGuard(10.0, 5.0, PRICES)
    g.record("a", 1_000_000, 0, 0)
    assert g.spent_eur == pytest.approx(1.0)
    assert g.company_spent("a") == pytest.approx(1.0)


def test_per_company_cap_raises_but_other_company_can_continue():
    g = BudgetGuard(10.0, 0.5, PRICES)
    with pytest.raises(CompanyBudgetExceeded):
        g.record("a", 1_000_000, 0, 0)
    g.record("b", 100_000, 0, 0)
    assert g.company_spent("b") == pytest.approx(0.1)


def test_run_cap_raises():
    g = BudgetGuard(1.5, 5.0, PRICES)
    g.record("a", 1_000_000, 0, 0)
    with pytest.raises(RunBudgetExceeded):
        g.record("b", 1_000_000, 0, 0)


def test_spent_sums_tokens_and_searches():
    g = BudgetGuard(10.0, 5.0, PRICES)
    g.record("a", 1000, 500, 2)
    g.record("b", 1000, 500, 3)
    assert g.total_tokens == 3000
    assert g.total_searches == 5
    assert g.spent_eur == pytest.approx(2 * (0.001 + 0.0025) + 0.05)

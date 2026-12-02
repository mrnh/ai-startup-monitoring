"""Budget guard: tracks API spend and aborts when per-company or per-run caps are crossed."""

from collections import defaultdict

from startup_monitoring.config import Prices


class CompanyBudgetExceeded(Exception):
    pass


class RunBudgetExceeded(Exception):
    pass


class BudgetGuard:
    def __init__(self, run_cap_eur: float, per_company_cap_eur: float, prices: Prices):
        self.run_cap_eur = run_cap_eur
        self.per_company_cap_eur = per_company_cap_eur
        self.prices = prices
        self.spent_eur = 0.0
        self.total_tokens = 0
        self.total_searches = 0
        self._by_company: dict[str, float] = defaultdict(float)

    def company_spent(self, slug: str) -> float:
        return self._by_company[slug]

    def record(self, slug: str, input_tokens: int, output_tokens: int, searches: int) -> None:
        cost = (
            input_tokens / 1e6 * self.prices.input_per_mtok_eur
            + output_tokens / 1e6 * self.prices.output_per_mtok_eur
            + searches * self.prices.search_per_call_eur
        )
        self.spent_eur += cost
        self._by_company[slug] += cost
        self.total_tokens += input_tokens + output_tokens
        self.total_searches += searches
        if self.spent_eur > self.run_cap_eur:
            raise RunBudgetExceeded(f"run cap {self.run_cap_eur} EUR exceeded ({self.spent_eur:.2f})")
        if self._by_company[slug] > self.per_company_cap_eur:
            raise CompanyBudgetExceeded(f"{slug}: cap {self.per_company_cap_eur} EUR exceeded")

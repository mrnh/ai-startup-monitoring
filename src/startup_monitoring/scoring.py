"""Deterministic scoring: facts -> category scores (rubric thresholds) -> ranking."""

from dataclasses import dataclass

from startup_monitoring.config import CategoryRule, Rubric
from startup_monitoring.models import CATEGORIES, Fact, State


@dataclass
class CategoryScore:
    category: str
    score: int | None
    state: State


@dataclass
class RankingRow:
    slug: str
    name: str
    total: int
    rescaled_total: float | None
    coverage: float
    rank: int | None
    ranked: bool


def score_category(rule: CategoryRule, fact: Fact | None, category: str | None = None) -> CategoryScore:
    cat = category or (fact.category if fact else "")
    if fact is None or fact.state == "missing" or not isinstance(fact.value, (int, float)):
        return CategoryScore(cat, None, "missing")
    score = rule.bands[0].score
    for band in rule.bands:
        if fact.value >= band.min:
            score = band.score
    return CategoryScore(cat, score, fact.state)


def score_company(rubric: Rubric, facts: list[Fact]) -> list[CategoryScore]:
    out = []
    for cat in CATEGORIES:
        rule = rubric.categories[cat]
        fact = next((f for f in facts if f.key == rule.metric), None)
        out.append(score_category(rule, fact, cat))
    return out


def rank_companies(scores: dict[str, list[CategoryScore]], names: dict[str, str],
                   min_categories: int) -> list[RankingRow]:
    rows: list[RankingRow] = []
    for slug, cats in scores.items():
        known = [c.score for c in cats if c.score is not None]
        n = len(CATEGORIES)
        rescaled = (sum(known) / len(known) * n) if known else None
        rows.append(RankingRow(slug, names[slug], sum(known), rescaled, len(known) / n, None,
                               len(known) >= min_categories and bool(known)))
    ranked = sorted((r for r in rows if r.ranked), key=lambda r: (-r.rescaled_total, r.name))
    unranked = sorted((r for r in rows if not r.ranked), key=lambda r: r.name)
    for i, r in enumerate(ranked, 1):  # equal totals share a rank (1, 2, 2, 4)
        tied = i > 1 and round(r.rescaled_total, 6) == round(ranked[i - 2].rescaled_total, 6)
        r.rank = ranked[i - 2].rank if tied else i
    return ranked + unranked

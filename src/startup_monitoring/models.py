"""Domain models. Extended with Fact/CompanyFacts in Task 2."""

from typing import Literal

CATEGORIES: tuple[str, ...] = (
    "funding_valuation",
    "revenue_traction",
    "headcount_growth",
    "investor_quality",
    "team_track_record",
    "product_momentum",
    "news_presence",
    "public_perception",
)

State = Literal["reported", "estimated", "missing"]

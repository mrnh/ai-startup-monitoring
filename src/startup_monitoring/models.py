"""Domain models: categories, fact states, validated facts returned by the research agent."""

from typing import Literal
import math
from urllib.parse import urlparse

from pydantic import BaseModel, field_validator, model_validator

CATEGORIES: tuple[str, ...] = (
    "funding_valuation",
    "headcount_growth",
    "investor_quality",
    "team_track_record",
    "product_momentum",
    "news_presence",
)

State = Literal["reported", "estimated", "missing"]


class Fact(BaseModel):
    category: str
    key: str
    value: float | str | None
    unit: str | None = None
    state: State
    source_urls: list[str] = []
    confidence: Literal["low", "medium", "high"] | None = None
    rationale: str | None = None

    @field_validator("value")
    @classmethod
    def _finite(cls, v):
        if isinstance(v, float) and not math.isfinite(v):
            raise ValueError("value must be a finite number")
        return v

    @field_validator("source_urls")
    @classmethod
    def _http_urls_only(cls, urls: list[str]) -> list[str]:
        for u in urls:
            parsed = urlparse(u)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                raise ValueError(f"source URL must be http(s): {u!r}")
        return urls

    @model_validator(mode="after")
    def _check_state(self) -> "Fact":
        if self.state == "reported" and not self.source_urls:
            raise ValueError("reported fact requires at least one source URL")
        if self.state == "estimated" and not (self.rationale and self.confidence):
            raise ValueError("estimated fact requires rationale and confidence")
        if self.state == "missing" and self.value is not None:
            raise ValueError("missing fact must have value None")
        return self


class CompanyFacts(BaseModel):
    @field_validator("description")
    @classmethod
    def _tidy_description(cls, v: str | None) -> str | None:
        v = (v or "").strip()
        if len(v) > 400:
            v = v[:399].rsplit(" ", 1)[0].rstrip(",;: ") + "…"
        return v or None


    slug: str
    website_resolved: str | None
    description: str | None = None  # 1-3 sentences, what the company does (optional)
    facts: list[Fact]
    retrieved_urls: list[str] = []  # URLs the search tool actually returned (set by the client)

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field


DEFAULT_MIN_CATEGORIES = 5


class Startup(BaseModel):
    slug: str
    name: str
    website: str
    hq: str
    sector_label: str
    status: Literal["active", "candidate"] = "active"


class Prices(BaseModel):
    input_per_mtok_eur: float
    output_per_mtok_eur: float
    search_per_call_eur: float


class Settings(BaseModel):
    run_cap_eur: float = 10.0
    target_eur: float = 5.0
    per_company_cap_eur: float = 0.30
    min_categories: int = DEFAULT_MIN_CATEGORIES
    research_model: str
    max_searches_per_company: int
    prices: Prices


class Band(BaseModel):
    min: float
    score: int = Field(ge=0, le=10)


class CategoryRule(BaseModel):
    metric: str
    description: str = ""
    count: bool = False  # count metric: 'searched, found none' becomes an estimated 0, not missing
    bands: list[Band]


class Rubric(BaseModel):
    version: str
    categories: dict[str, CategoryRule]


def _load(path: Path) -> dict:
    return yaml.safe_load(Path(path).read_text())


def load_startups(path: Path) -> list[Startup]:
    return [Startup(**row) for row in _load(path)["startups"]]


def load_settings(path: Path) -> Settings:
    return Settings(**_load(path))


def load_rubric(path: Path) -> Rubric:
    return Rubric(**_load(path))

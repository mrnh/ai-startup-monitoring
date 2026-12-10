import pytest
from pydantic import ValidationError

from startup_monitoring.models import CATEGORIES, CompanyFacts, Fact


def test_categories_order_and_count():
    assert len(CATEGORIES) == 6
    assert "revenue_traction" not in CATEGORIES and "public_perception" not in CATEGORIES
    assert CATEGORIES[0] == "funding_valuation"


def test_reported_fact_requires_source():
    with pytest.raises(ValidationError):
        Fact(category="headcount_growth", key="headcount", value=40, state="reported", source_urls=[])


def test_estimated_fact_requires_rationale_and_confidence():
    with pytest.raises(ValidationError):
        Fact(category="revenue_traction", key="arr_eur_m", value=2.0, state="estimated", rationale=None)
    with pytest.raises(ValidationError):
        Fact(category="revenue_traction", key="arr_eur_m", value=2.0, state="estimated", rationale="x", confidence=None)


def test_missing_fact_must_have_no_value():
    with pytest.raises(ValidationError):
        Fact(category="revenue_traction", key="arr_eur_m", value=5, state="missing")


def test_valid_fact_roundtrip():
    fact = Fact(category="headcount_growth", key="headcount", value=40.0, state="reported",
                source_urls=["https://example.com/about"])
    cf = CompanyFacts(slug="x", website_resolved="https://x.com", facts=[fact])
    assert CompanyFacts.model_validate_json(cf.model_dump_json()) == cf


@pytest.mark.parametrize("bad", ["n/a", "javascript:alert(1)", "ftp://x.com/a", "https://"])
def test_source_urls_must_be_http_urls(bad):
    with pytest.raises(ValidationError):
        Fact(category="headcount_growth", key="headcount", value=1, state="reported", source_urls=[bad])


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_values_are_rejected(bad):
    with pytest.raises(ValidationError):
        Fact(category="funding_valuation", key="total_funding_eur_m", value=bad, state="estimated",
             rationale="x", confidence="low")

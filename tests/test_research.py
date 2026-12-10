from pathlib import Path
from types import SimpleNamespace

import pytest

from startup_monitoring.budget import BudgetGuard, RunBudgetExceeded
from startup_monitoring.config import Startup, load_rubric, load_settings
from startup_monitoring.research import ClaudeResearchClient, ResearchError, parse_company_facts

ROOT = Path(__file__).resolve().parent.parent
SETTINGS = load_settings(ROOT / "config" / "settings.yaml")
RUBRIC = load_rubric(ROOT / "config" / "rubric.yaml")
STARTUP = Startup(slug="x", name="X", website="https://x.com", hq="Berlin", sector_label="AI")
KEY = "sk-secret-123"

VALID = ('{"website_resolved": "https://x.com", "facts": [{"category": "headcount_growth", '
         '"key": "headcount", "value": 40, "state": "reported", "source_urls": ["https://x.com/about"]}]}')
NO_SOURCE = VALID.replace('["https://x.com/about"]', "[]")


def resp(text, stop="end_turn", inp=100, out=50, searches=1, retrieved=()):
    blocks = []
    if retrieved:
        blocks.append(SimpleNamespace(type="web_search_tool_result",
                                      content=[SimpleNamespace(url=u) for u in retrieved]))
    return SimpleNamespace(
        content=blocks + [SimpleNamespace(type="text", text=text)], stop_reason=stop,
        usage=SimpleNamespace(input_tokens=inp, output_tokens=out,
                              server_tool_use=SimpleNamespace(web_search_requests=searches)))


class FakeSDK:
    def __init__(self, items):
        self.items = list(items)
        self.calls = []
        self.messages = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        item = self.items.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def client(items):
    sdk = FakeSDK(items)
    return ClaudeResearchClient(SETTINGS, KEY, RUBRIC, sdk_client=sdk), sdk


def guard(run_cap=10.0):
    return BudgetGuard(run_cap, 5.0, SETTINGS.prices)


def test_parse_rejects_reported_fact_without_source():
    with pytest.raises(ResearchError):
        parse_company_facts(NO_SOURCE, "x")


def test_parse_rejects_non_json():
    with pytest.raises(ResearchError):
        parse_company_facts("I could not find anything.", "x")


def test_parse_accepts_fenced_json_and_sets_slug():
    cf = parse_company_facts("```json\n" + VALID + "\n```", "x")
    assert cf.slug == "x" and cf.facts[0].value == 40


def test_request_uses_basic_web_search_with_max_uses_and_no_sampling_params():
    c, sdk = client([resp(VALID)])
    c.research(STARTUP, guard())
    kw = sdk.calls[0]
    assert kw["model"] == SETTINGS.research_model
    tool = kw["tools"][0]
    assert tool["type"] == "web_search_20250305" and tool["max_uses"] == SETTINGS.max_searches_per_company
    assert "temperature" not in kw and "top_p" not in kw


def test_invalid_then_valid_returns_facts_and_records_both_calls():
    c, sdk = client([resp(NO_SOURCE), resp(VALID)])
    g = guard()
    cf = c.research(STARTUP, g)
    assert cf.facts[0].key == "headcount"
    assert g.total_tokens == 300 and g.total_searches == 2
    assert len(sdk.calls) == 2


def test_invalid_twice_raises_research_error():
    c, _ = client([resp(NO_SOURCE), resp(NO_SOURCE)])
    with pytest.raises(ResearchError):
        c.research(STARTUP, guard())


def test_run_budget_exceeded_propagates_unchanged():
    c, _ = client([resp(VALID, inp=1_000_000)])
    with pytest.raises(RunBudgetExceeded):
        c.research(STARTUP, guard(run_cap=0.0001))


def test_api_key_never_in_exception_message():
    c, _ = client([RuntimeError(f"boom {KEY}")])
    with pytest.raises(ResearchError) as ei:
        c.research(STARTUP, guard())
    assert KEY not in str(ei.value)


def test_pause_turn_is_continued():
    c, sdk = client([resp("", stop="pause_turn"), resp(VALID)])
    cf = c.research(STARTUP, guard())
    assert cf.slug == "x" and len(sdk.calls) == 2
    assert sdk.calls[1]["messages"][-1]["role"] == "assistant"


def test_refusal_raises_research_error():
    c, _ = client([resp("", stop="refusal")])
    with pytest.raises(ResearchError):
        c.research(STARTUP, guard())


def test_fact_citing_unretrieved_url_is_downgraded_to_estimated():
    c, _ = client([resp(VALID, retrieved=["https://other.com/page"])])
    f = c.research(STARTUP, guard()).facts[0]
    assert f.state == "estimated" and f.confidence == "low"
    assert "not among the retrieved" in f.rationale


def test_fact_citing_retrieved_url_stays_reported():
    c, _ = client([resp(VALID, retrieved=["https://x.com/about/"])])
    f = c.research(STARTUP, guard()).facts[0]
    assert f.state == "reported"


def test_retrieved_urls_are_passed_on_for_the_identity_check():
    c, _ = client([resp(VALID, retrieved=["https://x.com/about", "https://news.example/a"])])
    cf = c.research(STARTUP, guard())
    assert cf.retrieved_urls == ["https://news.example/a", "https://x.com/about"]


def test_prompt_asks_to_search_the_own_website_first():
    c, sdk = client([resp(VALID)])
    c.research(STARTUP, guard())
    first = sdk.calls[0]["messages"][0]["content"]
    assert "own website" in first and "x.com" in first


COUNT_MISSING = VALID.replace(
    '"facts": [', '"facts": [{"category": "news_presence", "key": "news_outlets_12m", "value": null, '
    '"state": "missing"}, {"category": "team_track_record", "key": "founder_prior_exits", "value": null, '
    '"state": "missing"}, ', 1)


def test_count_metric_not_found_becomes_estimated_zero_but_others_stay_missing():
    c, _ = client([resp(COUNT_MISSING)])
    facts = {f.key: f for f in c.research(STARTUP, guard()).facts}
    news = facts["news_outlets_12m"]
    assert (news.state, news.value, news.confidence) == ("estimated", 0, "low")
    assert "no linkable" in news.rationale
    assert facts["founder_prior_exits"].state == "missing"


def test_omitted_count_metric_is_added_as_estimated_zero():
    c, _ = client([resp(VALID)])
    facts = {f.key: f for f in c.research(STARTUP, guard()).facts}
    for key in ("institutional_investors", "product_signals_90d", "news_outlets_12m"):
        assert (facts[key].state, facts[key].value) == ("estimated", 0)
    assert "founder_prior_exits" not in facts


def test_description_is_parsed_trimmed_and_capped():
    raw = VALID.replace('{"website_resolved"', '{"description": "  ' + "Builds robots. " * 60 + '", "website_resolved"', 1)
    cf = parse_company_facts(raw, "x")
    assert cf.description and not cf.description.startswith(" ") and len(cf.description) <= 400


def test_description_is_optional():
    assert parse_company_facts(VALID, "x").description is None


def test_system_prompt_asks_for_a_short_factual_description():
    c, _ = client([resp(VALID)])
    assert '"description"' in c._system and "what the company does" in c._system


def test_nan_in_model_output_is_a_schema_error():
    raw = VALID.replace('"value": 40', '"value": NaN', 1)
    with pytest.raises(ResearchError):
        parse_company_facts(raw, "x")


def test_unknown_metrics_and_duplicates_are_dropped_first_one_wins():
    extra = ('{"category": "made_up", "key": "whatever", "value": 1, "state": "estimated", "rationale": "r", '
             '"confidence": "low"}, {"category": "funding_valuation", "key": "total_funding_eur_m", "value": 999, '
             '"state": "estimated", "rationale": "r", "confidence": "low"}, ')
    c, _ = client([resp(VALID.replace('"facts": [', '"facts": [' + extra, 1))])
    cf = c.research(STARTUP, guard())
    keys = [f.key for f in cf.facts]
    assert "whatever" not in keys
    assert keys.count("total_funding_eur_m") == 1

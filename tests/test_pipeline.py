from pathlib import Path

import pytest

from startup_monitoring import db
from startup_monitoring.budget import BudgetGuard, RunBudgetExceeded
from startup_monitoring.config import Startup, load_rubric, load_settings
from startup_monitoring.models import CATEGORIES, CompanyFacts, Fact

N = len(CATEGORIES)
from startup_monitoring.pipeline import run_weekly
from startup_monitoring.research import ResearchError

ROOT = Path(__file__).resolve().parent.parent
SETTINGS = load_settings(ROOT / "config" / "settings.yaml")
RUBRIC = load_rubric(ROOT / "config" / "rubric.yaml")


def st(slug, status="active"):
    return Startup(slug=slug, name=slug.upper(), website=f"https://{slug}.com", hq="Berlin",
                   sector_label="AI", status=status)


def facts_for(slug, resolved=None, value=10.0):
    facts = [Fact(category=c, key=RUBRIC.categories[c].metric, value=value, state="reported",
                  source_urls=[f"https://{slug}.com/src"]) for c in CATEGORIES]
    return CompanyFacts(slug=slug, website_resolved=resolved or f"https://www.{slug}.com", facts=facts)


class FakeClient:
    def __init__(self, behaviour):
        self.behaviour = behaviour
        self.called = []

    def research(self, startup, guard):
        self.called.append(startup.slug)
        b = self.behaviour[startup.slug]
        if isinstance(b, Exception):
            raise b
        return b


@pytest.fixture
def conn(tmp_path):
    c = db.connect(tmp_path / "t.db")
    db.init_schema(c)
    return c


def test_happy_path_ranks_everyone(conn):
    startups = [st("a"), st("b"), st("c")]
    client = FakeClient({s.slug: facts_for(s.slug) for s in startups})
    summary = run_weekly(conn, startups, client, RUBRIC, SETTINGS)
    assert (summary.status, summary.ok, summary.failed, summary.skipped) == ("ok", 3, 0, 0)
    assert conn.execute("SELECT COUNT(*) FROM ranking WHERE run_id=?", (summary.run_id,)).fetchone()[0] == 3
    assert conn.execute("SELECT status FROM run WHERE id=?", (summary.run_id,)).fetchone()[0] == "ok"


def test_identity_mismatch_is_failed_and_stores_no_facts(conn):
    startups = [st("plato")]
    client = FakeClient({"plato": facts_for("plato", resolved="https://plato-pizza.example")})
    summary = run_weekly(conn, startups, client, RUBRIC, SETTINGS)
    assert summary.failed == 1 and summary.ok == 0
    assert conn.execute("SELECT COUNT(*) FROM fact").fetchone()[0] == 0
    reason = conn.execute("SELECT reason FROM company_status WHERE slug='plato'").fetchone()[0]
    assert "identity mismatch" in reason


def test_unresolved_website_is_failed(conn):
    f = facts_for("a")
    f.website_resolved = None
    summary = run_weekly(conn, [st("a")], FakeClient({"a": f}), RUBRIC, SETTINGS)
    assert summary.failed == 1


def test_research_error_does_not_stop_the_run(conn):
    startups = [st("a"), st("b"), st("c")]
    client = FakeClient({"a": facts_for("a"), "b": ResearchError("bad json"), "c": facts_for("c")})
    summary = run_weekly(conn, startups, client, RUBRIC, SETTINGS)
    assert (summary.status, summary.ok, summary.failed) == ("ok", 2, 1)


def test_run_budget_exceeded_aborts_and_keeps_completed_companies(conn):
    startups = [st("a"), st("b"), st("c")]
    client = FakeClient({"a": facts_for("a"), "b": RunBudgetExceeded("cap"), "c": facts_for("c")})
    summary = run_weekly(conn, startups, client, RUBRIC, SETTINGS)
    assert summary.status == "aborted_budget"
    assert (summary.ok, summary.skipped) == (1, 2)
    assert client.called == ["a", "b"]
    assert conn.execute("SELECT COUNT(*) FROM fact WHERE slug='a'").fetchone()[0] == N
    assert conn.execute("SELECT COUNT(*) FROM ranking").fetchone()[0] == 1


def test_candidates_are_not_researched(conn):
    startups = [st("a"), st("q", status="candidate")]
    client = FakeClient({"a": facts_for("a"), "q": facts_for("q")})
    run_weekly(conn, startups, client, RUBRIC, SETTINGS)
    assert client.called == ["a"]


def test_two_runs_are_retained_and_cost_is_recorded(conn):
    class Spender(FakeClient):
        def research(self, startup, guard):
            guard.record(startup.slug, 1_000_000, 0, 0)
            return super().research(startup, guard)

    startups = [st("a")]
    client = Spender({"a": facts_for("a")})
    s1 = run_weekly(conn, startups, client, RUBRIC, SETTINGS)
    s2 = run_weekly(conn, startups, client, RUBRIC, SETTINGS)
    assert conn.execute("SELECT COUNT(*) FROM run").fetchone()[0] == 2
    assert s2.run_id == s1.run_id + 1
    assert s1.cost_eur == pytest.approx(SETTINGS.prices.input_per_mtok_eur)


def test_echoed_domain_without_own_source_is_failed(conn):
    f = facts_for("plato")
    for fact in f.facts:
        fact.source_urls = ["https://techcrunch.com/some-article"]
    summary = run_weekly(conn, [st("plato")], FakeClient({"plato": f}), RUBRIC, SETTINGS)
    assert summary.failed == 1
    reason = conn.execute("SELECT reason FROM company_status WHERE slug='plato'").fetchone()[0]
    assert "identity unverified" in reason
    assert conn.execute("SELECT COUNT(*) FROM fact").fetchone()[0] == 0


def test_all_companies_failing_marks_run_failed(conn):
    startups = [st("a"), st("b")]
    client = FakeClient({"a": ResearchError("x"), "b": ResearchError("y")})
    summary = run_weekly(conn, startups, client, RUBRIC, SETTINGS)
    assert summary.status == "failed"
    assert conn.execute("SELECT status FROM run WHERE id=?", (summary.run_id,)).fetchone()[0] == "failed"


def test_unexpected_exception_fails_only_that_company(conn):
    startups = [st("a"), st("b")]
    client = FakeClient({"a": KeyError("surprise"), "b": facts_for("b")})
    summary = run_weekly(conn, startups, client, RUBRIC, SETTINGS)
    assert (summary.ok, summary.failed, summary.status) == (1, 1, "ok")
    reason = conn.execute("SELECT reason FROM company_status WHERE slug='a'").fetchone()[0]
    assert "unexpected error" in reason and "KeyError" in reason


def test_crash_after_loop_still_records_run_with_cost(conn, monkeypatch):
    from startup_monitoring import pipeline

    class Spender(FakeClient):
        def research(self, startup, guard):
            guard.record(startup.slug, 1_000_000, 0, 0)
            return super().research(startup, guard)

    def boom(*a, **k):
        raise RuntimeError("db exploded")

    monkeypatch.setattr(pipeline, "rank_companies", boom)
    with pytest.raises(RuntimeError):
        run_weekly(conn, [st("a")], Spender({"a": facts_for("a")}), RUBRIC, SETTINGS)
    row = conn.execute("SELECT status, cost_eur FROM run").fetchone()
    assert row["status"] == "error" and row["cost_eur"] > 0


def test_five_of_six_categories_are_ranked_four_are_not(conn):
    def partial(slug, known):
        f = facts_for(slug)
        for fact in f.facts[known:]:
            fact.state, fact.value, fact.source_urls = "missing", None, []
        f.facts[0].source_urls = [f"https://{slug}.com/src"]
        return f

    startups = [st("five"), st("four")]
    client = FakeClient({"five": partial("five", 5), "four": partial("four", 4)})
    run_weekly(conn, startups, client, RUBRIC, SETTINGS)
    ranked = {r["slug"]: r["ranked"] for r in conn.execute("SELECT slug, ranked FROM ranking")}
    assert ranked == {"five": 1, "four": 0}


def test_identity_passes_when_search_results_contain_the_own_domain(conn):
    f = facts_for("alpha")
    for fact in f.facts:
        fact.source_urls = ["https://techcrunch.com/some-article"]
    f.retrieved_urls = ["https://www.alpha.com/about"]
    summary = run_weekly(conn, [st("alpha")], FakeClient({"alpha": f}), RUBRIC, SETTINGS)
    assert (summary.ok, summary.failed) == (1, 0)


def test_identity_unverified_reason_names_the_cited_hosts(conn):
    f = facts_for("alpha")
    for fact in f.facts:
        fact.source_urls = ["https://techcrunch.com/some-article"]
    run_weekly(conn, [st("alpha")], FakeClient({"alpha": f}), RUBRIC, SETTINGS)
    reason = conn.execute("SELECT reason FROM company_status WHERE slug='alpha'").fetchone()[0]
    assert "cited hosts: techcrunch.com" in reason


def test_description_is_stored_for_ok_companies(conn):
    cf = facts_for("a").model_copy(update={"description": "Makes widgets."})
    run_weekly(conn, [st("a")], FakeClient({"a": cf}), RUBRIC, SETTINGS)
    assert db.latest_descriptions(conn, db.latest_run_id(conn)) == {"a": "Makes widgets."}


def test_website_field_with_agent_commentary_is_reduced_to_the_url(conn):
    noisy = "https://www.a.com (not verified: my searches did not return any page from a.com)"
    cf = facts_for("a", resolved=noisy)
    cf = cf.model_copy(update={"retrieved_urls": ["https://a.com/about"]})
    summary = run_weekly(conn, [st("a")], FakeClient({"a": cf}), RUBRIC, SETTINGS)
    assert summary.ok == 1


def test_noisy_website_without_own_domain_evidence_is_unverified_not_mismatch(conn):
    noisy = "https://www.a.com (not verified: no page returned)"
    cf = facts_for("a", resolved=noisy)
    cf = cf.model_copy(update={"facts": [f.model_copy(update={"source_urls": ["https://other.com/x"]}) for f in cf.facts]})
    run_weekly(conn, [st("a")], FakeClient({"a": cf}), RUBRIC, SETTINGS)
    reason = conn.execute("SELECT reason FROM company_status WHERE slug='a'").fetchone()[0]
    assert reason.startswith("identity unverified")

import re
from pathlib import Path

import pytest

from startup_monitoring import db
from startup_monitoring.config import Startup, load_rubric, load_settings
from startup_monitoring.models import CATEGORIES, CompanyFacts, Fact
from startup_monitoring.pipeline import run_weekly
from startup_monitoring.site.build import build_site

ROOT = Path(__file__).resolve().parent.parent
SETTINGS = load_settings(ROOT / "config" / "settings.yaml")
RUBRIC = load_rubric(ROOT / "config" / "rubric.yaml")


def st(slug, name=None):
    return Startup(slug=slug, name=name or slug.upper(), website=f"https://{slug}.com", hq="Berlin", sector_label="AI")


def facts(slug, value, states=None):
    states = states or {}
    out = []
    for c in CATEGORIES:
        kind = states.get(c, "reported")
        key = RUBRIC.categories[c].metric
        if kind == "reported":
            out.append(Fact(category=c, key=key, value=value, state="reported",
                            source_urls=[f"https://{slug}.com/source-{c}"]))
        elif kind == "estimated":
            out.append(Fact(category=c, key=key, value=value, state="estimated",
                            rationale="guessed from headcount x 100k", confidence="low"))
        else:
            out.append(Fact(category=c, key=key, value=None, state="missing"))
    return CompanyFacts(slug=slug, website_resolved=f"https://{slug}.com", facts=out)


class Fake:
    def __init__(self, data):
        self.data = data

    def research(self, startup, guard):
        return self.data[startup.slug]


@pytest.fixture
def conn(tmp_path):
    c = db.connect(tmp_path / "t.db")
    db.init_schema(c)
    return c


def seed(conn, runs=1):
    startups = [st("alpha", "Alpha"), st("beta", "Beta"), st("sparse", "Sparse")]
    sparse_states = {c: "missing" for c in CATEGORIES[:4]}
    data = {
        "alpha": facts("alpha", 500, {"product_momentum": "estimated", "news_presence": "missing"}),
        "beta": facts("beta", 20),
        "sparse": facts("sparse", 20, sparse_states),
    }
    for _ in range(runs):
        run_weekly(conn, startups, Fake(data), RUBRIC, SETTINGS)


def build(conn, tmp_path):
    out = tmp_path / "site"
    build_site(conn, out)
    return out


def test_index_lists_ranked_companies_in_rank_order(conn, tmp_path):
    seed(conn)
    html = (build(conn, tmp_path) / "index.html").read_text()
    assert html.index("Alpha") < html.index("Beta")


def test_estimated_and_missing_states_are_styled_and_explained(conn, tmp_path):
    seed(conn)
    out = build(conn, tmp_path)
    index = (out / "index.html").read_text()
    assert "state-estimated" in index and "state-missing" in index
    company = (out / "companies" / "alpha.html").read_text()
    assert "state-estimated" in company and "guessed from headcount x 100k" in company


def test_insufficient_data_company_is_listed_separately(conn, tmp_path):
    seed(conn)
    html = (build(conn, tmp_path) / "index.html").read_text()
    assert "Insufficient data" in html
    ranking_part, _, insufficient_part = html.partition("Insufficient data")
    assert "Sparse" not in ranking_part and "Sparse" in insufficient_part


def test_company_page_links_every_source(conn, tmp_path):
    seed(conn)
    html = (build(conn, tmp_path) / "companies" / "beta.html").read_text()
    assert 'href="https://beta.com/source-funding_valuation"' in html


def test_empty_db_builds_with_not_enough_history_note(conn, tmp_path):
    out = build(conn, tmp_path)
    assert "not enough history yet" in (out / "index.html").read_text()


def test_single_run_shows_not_enough_history(conn, tmp_path):
    seed(conn, runs=1)
    assert "not enough history yet" in (build(conn, tmp_path) / "index.html").read_text()


def test_two_runs_render_a_trend_chart(conn, tmp_path):
    seed(conn, runs=2)
    html = (build(conn, tmp_path) / "index.html").read_text()
    assert "not enough history yet" not in html and "plotly-graph-div" in html


def test_no_external_requests(conn, tmp_path):
    seed(conn, runs=2)
    out = build(conn, tmp_path)
    for page in out.rglob("*.html"):
        text = page.read_text()
        assert not re.search(r'<script[^>]+src="https?://', text)
        assert not re.search(r'<link[^>]+href="https?://', text)


def test_methodology_page_disclaimers(conn, tmp_path):
    text = (build(conn, tmp_path) / "methodology.html").read_text().lower()
    assert "not investment advice" in text
    assert "only the listed companies" in text


def test_failed_latest_run_does_not_replace_last_good_ranking(conn, tmp_path):
    seed(conn)
    bad = db.start_run(conn, "v")
    db.save_company_status(conn, bad, "alpha", "failed", "boom")
    db.finish_run(conn, bad, "failed", 0.1, 1, 0)
    html = (build(conn, tmp_path) / "index.html").read_text()
    assert "Alpha" in html and "Beta" in html


def test_staleness_banner_is_rendered_client_side(conn, tmp_path):
    seed(conn)
    html = (build(conn, tmp_path) / "index.html").read_text()
    assert 'id="stale"' in html and "data-started=" in html


def test_aborted_budget_run_still_builds_and_lists_skipped(conn, tmp_path):
    startups = [st("alpha", "Alpha"), st("beta", "Beta")]
    from startup_monitoring.budget import RunBudgetExceeded

    class Aborting(Fake):
        def research(self, startup, guard):
            if startup.slug == "beta":
                raise RunBudgetExceeded("cap")
            return super().research(startup, guard)

    run_weekly(conn, startups, Aborting({"alpha": facts("alpha", 500), "beta": facts("beta", 1)}),
               RUBRIC, SETTINGS)
    html = (build(conn, tmp_path) / "index.html").read_text()
    assert "Failed or skipped this run" in html and "Beta" in html and "aborted_budget" in html


def test_minimum_category_text_follows_the_setting(conn, tmp_path):
    seed(conn)
    out = tmp_path / "site"
    build_site(conn, out, min_categories=5)
    assert "5 of 6" in (out / "index.html").read_text()
    assert "5 of 6" in (out / "methodology.html").read_text()


def test_trend_ignores_runs_made_with_another_rubric_version(conn, tmp_path):
    startups = [st("alpha", "Alpha"), st("beta", "Beta")]
    data = {"alpha": facts("alpha", 500), "beta": facts("beta", 20)}
    run_weekly(conn, startups, Fake(data), RUBRIC.model_copy(update={"version": "old-rubric"}), SETTINGS)
    run_weekly(conn, startups, Fake(data), RUBRIC, SETTINGS)
    html = (build(conn, tmp_path) / "index.html").read_text()
    assert "not enough history yet" in html

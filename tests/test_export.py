import json
from pathlib import Path

import pytest

from startup_monitoring import db
from startup_monitoring.config import Startup, load_rubric, load_settings
from startup_monitoring.models import CATEGORIES, CompanyFacts, Fact
from startup_monitoring.pipeline import run_weekly
from startup_monitoring.site.export import build_site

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


def export(conn, tmp_path, **kw):
    out = tmp_path / "site"
    build_site(conn, out, **kw)
    return json.loads((out / "data.json").read_text()), out


def test_imputed_points_sum_to_rescaled_total(conn, tmp_path):
    seed(conn)
    data, _ = export(conn, tmp_path)
    assert data["ranked"]
    for item in data["ranked"]:
        assert abs(sum(c["points"] for c in item["cells"]) - item["rescaled_total"]) < 1e-6


def test_missing_cell_is_imputed_with_null_score_and_estimated_keeps_state(conn, tmp_path):
    seed(conn)
    data, _ = export(conn, tmp_path)
    alpha = next(i for i in data["ranked"] if i["slug"] == "alpha")
    cells = {c["category"]: c for c in alpha["cells"]}
    assert cells["news_presence"]["imputed"] is True and cells["news_presence"]["score"] is None
    assert cells["news_presence"]["points"] > 0
    assert cells["product_momentum"]["state"] == "estimated" and cells["product_momentum"]["imputed"] is False
    assert cells["funding_valuation"]["imputed"] is False


def test_sparse_company_is_in_insufficient_not_ranked(conn, tmp_path):
    seed(conn)
    data, _ = export(conn, tmp_path)
    assert [i["slug"] for i in data["insufficient"]] == ["sparse"]
    assert "sparse" not in [i["slug"] for i in data["ranked"]]


def test_facts_run_and_meta_are_exported(conn, tmp_path):
    seed(conn)
    data, _ = export(conn, tmp_path)
    assert data["run"]["rubric_version"] == RUBRIC.version
    assert data["categories"] == list(CATEGORIES) and data["max_total"] == 60
    f = next(x for x in data["facts"]["beta"] if x["state"] == "reported")
    assert f["source_urls"][0].startswith("https://beta.com/")


def test_empty_db_exports_run_null(conn, tmp_path):
    data, _ = export(conn, tmp_path)
    assert data["run"] is None and data["ranked"] == [] and data["insufficient"] == []


def test_history_only_from_same_rubric_version(conn, tmp_path):
    seed(conn, runs=2)
    data, _ = export(conn, tmp_path)
    assert len(data["history"]["Alpha"]) == 2


def test_web_dist_is_copied_next_to_data_json(conn, tmp_path):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html></html>")
    (dist / "assets" / "a.js").write_text("x")
    _, out = export(conn, tmp_path, web_dist=dist)
    assert (out / "index.html").exists() and (out / "assets" / "a.js").exists()


def test_cells_carry_value_unit_and_rationale_for_tooltips(conn, tmp_path):
    seed(conn)
    data, _ = export(conn, tmp_path)
    alpha = next(i for i in data["ranked"] if i["slug"] == "alpha")
    cells = {c["category"]: c for c in alpha["cells"]}
    assert cells["product_momentum"]["rationale"] == "guessed from headcount x 100k"
    assert cells["funding_valuation"]["value"] is not None
    assert cells["news_presence"]["rationale"] is None or isinstance(cells["news_presence"]["rationale"], str)


def test_description_exported_and_falls_back_to_earlier_run(conn, tmp_path):
    seed(conn)
    db.save_description(conn, 1, "alpha", "Alpha builds things.")
    seed(conn)  # second run has no description for alpha
    data, _ = export(conn, tmp_path)
    alpha = next(i for i in data["ranked"] if i["slug"] == "alpha")
    beta = next(i for i in data["ranked"] if i["slug"] == "beta")
    assert alpha["description"] == "Alpha builds things." and beta["description"] is None


def test_not_ok_reasons_do_not_publish_raw_provider_text(conn, tmp_path):
    seed(conn)
    rid = db.latest_run_id(conn)
    db.save_company_status(conn, rid, "beta", "failed", "RateLimitError: Error code 429 {'org': 'acme-secret-org'}")
    db.save_company_status(conn, rid, "sparse", "failed", "identity unverified: no page on x.com; cited hosts: y.com")
    data, _ = export(conn, tmp_path)
    reasons = {n["slug"]: n["reason"] for n in data["not_ok"]}
    assert "acme-secret-org" not in json.dumps(data)
    assert reasons["beta"].startswith("research error")
    assert reasons["sparse"].startswith("identity unverified")

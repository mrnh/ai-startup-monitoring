"""Static dashboard generator: reads the SQLite DB, writes self-contained HTML."""

import json
import sqlite3
from pathlib import Path

import plotly.graph_objects as go
from jinja2 import Environment, FileSystemLoader, select_autoescape
from plotly.offline import get_plotlyjs

from startup_monitoring import __version__
from startup_monitoring.config import DEFAULT_MIN_CATEGORIES
from startup_monitoring.models import CATEGORIES

TEMPLATES = Path(__file__).parent / "templates"


def _env() -> Environment:
    return Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape(["j2", "html"]))


def _trend_html(history: dict[str, list[tuple[str, float]]]) -> str | None:
    """history: name -> [(run label, rescaled_total)]. None if there is not enough history."""
    if not any(len(points) >= 2 for points in history.values()):
        return None
    fig = go.Figure()
    for name, points in sorted(history.items()):
        fig.add_scatter(x=[p[0] for p in points], y=[p[1] for p in points], mode="lines+markers", name=name)
    fig.update_layout(height=420, margin=dict(l=40, r=10, t=10, b=40), yaxis_title=f"rescaled total (max {len(CATEGORIES) * 10})")
    return fig.to_html(full_html=False, include_plotlyjs=False)


def build_site(conn: sqlite3.Connection, out_dir: Path,
               min_categories: int = DEFAULT_MIN_CATEGORIES) -> None:
    out_dir = Path(out_dir)
    (out_dir / "companies").mkdir(parents=True, exist_ok=True)
    (out_dir / "plotly.min.js").write_text(get_plotlyjs())
    env = _env()
    common = {"version": __version__, "categories": CATEGORIES, "min_categories": min_categories,
              "n_categories": len(CATEGORIES), "max_total": len(CATEGORIES) * 10}

    run = conn.execute(
        "SELECT * FROM run WHERE status IN ('ok','aborted_budget') AND EXISTS "
        "(SELECT 1 FROM company_status c WHERE c.run_id=run.id AND c.status='ok') "
        "ORDER BY id DESC LIMIT 1").fetchone()
    ranked, insufficient, not_ok, scores, notes = [], [], [], {}, {}
    history: dict[str, list[tuple[str, float]]] = {}
    facts_by_slug: dict[str, list[dict]] = {}
    if run:
        rid = run["id"]
        for r in conn.execute("SELECT slug, category, score, state FROM score WHERE run_id=?", (rid,)):
            scores.setdefault(r["slug"], {})[r["category"]] = {"score": r["score"], "state": r["state"]}
        for f in conn.execute("SELECT * FROM fact WHERE run_id=? ORDER BY id", (rid,)):
            d = dict(f)
            d["source_urls"] = json.loads(d["source_urls"] or "[]")
            facts_by_slug.setdefault(f["slug"], []).append(d)
            if f["state"] == "estimated":
                notes[(f["slug"], f["category"])] = f"estimated ({f['confidence']}): {f['rationale']}"
        for row in conn.execute(
                "SELECT * FROM ranking WHERE run_id=? ORDER BY ranked DESC, rank, name", (rid,)):
            item = dict(row)
            item["coverage_pct"] = round(row["coverage"] * 100)
            item["cells"] = [
                {"category": c, **scores.get(row["slug"], {}).get(c, {"score": None, "state": "missing"}),
                 "note": notes.get((row["slug"], c), "")} for c in CATEGORIES]
            item["rescaled_flag"] = row["coverage"] < 1.0
            (ranked if row["ranked"] else insufficient).append(item)
        not_ok = [dict(r) for r in conn.execute(
            "SELECT c.slug, s.name, c.status, c.reason FROM company_status c JOIN startup s USING(slug) "
            "WHERE c.run_id=? AND c.status!='ok' ORDER BY s.name", (rid,))]
        for r in conn.execute(
                "SELECT k.slug, k.name, k.rescaled_total, u.started_at FROM ranking k JOIN run u ON u.id=k.run_id "
                "WHERE k.ranked=1 AND u.rubric_version=? ORDER BY k.run_id", (run["rubric_version"],)):
            history.setdefault(r["name"], []).append((r["started_at"], r["rescaled_total"]))

    trend = _trend_html(history)
    (out_dir / "index.html").write_text(env.get_template("index.html.j2").render(
        **common, run=run, ranked=ranked, insufficient=insufficient, not_ok=not_ok, trend=trend, root=""))
    (out_dir / "methodology.html").write_text(
        env.get_template("methodology.html.j2").render(**common, run=run, root=""))

    for item in ranked + insufficient:
        slug = item["slug"]
        own = {item["name"]: history.get(item["name"], [])}
        (out_dir / "companies" / f"{slug}.html").write_text(env.get_template("company.html.j2").render(
            **common, run=run, item=item, facts=facts_by_slug.get(slug, []), trend=_trend_html(own), root="../"))

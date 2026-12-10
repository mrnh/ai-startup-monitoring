"""Static dashboard export: SQLite -> data.json (+ the prebuilt React app copied alongside)."""

import json
import shutil
import sqlite3
from pathlib import Path

from startup_monitoring import __version__, db
from startup_monitoring.config import DEFAULT_MIN_CATEGORIES
from startup_monitoring.models import CATEGORIES


def _cells(scores: dict[str, dict], facts: list[dict]) -> list[dict]:
    """Per-category points. Missing categories are imputed with the mean of the known ones,
    so the points always add up to the stored rescaled total (display only)."""
    known = [scores[c]["score"] for c in CATEGORIES if c in scores and scores[c]["score"] is not None]
    mean = sum(known) / len(known) if known else 0.0
    by_cat: dict[str, dict] = {}
    for f in facts:
        by_cat.setdefault(f["category"], f)
    cells = []
    for c in CATEGORIES:
        s = scores.get(c, {"score": None, "state": "missing"})
        imputed = s["score"] is None
        cells.append({"category": c, "score": s["score"], "state": "missing" if imputed else s["state"],
                      "imputed": imputed, "points": mean if imputed else float(s["score"]),
                      "value": by_cat.get(c, {}).get("value"), "unit": by_cat.get(c, {}).get("unit"),
                      "rationale": by_cat.get(c, {}).get("rationale")})
    return cells


_PUBLIC_REASONS = ("identity mismatch", "identity unverified", "run budget exceeded", "schema validation failed",
                   "invalid JSON", "no JSON object", "model output")


def _public_reason(reason: str | None) -> str:
    """Failure reasons are published; only our own messages are, never raw provider/SDK error text."""
    if reason and reason.startswith(_PUBLIC_REASONS):
        return reason[:400]
    return "research error (details in the run logs)"


def _data(conn: sqlite3.Connection, min_categories: int) -> dict:
    data: dict = {"version": __version__, "run": None, "categories": list(CATEGORIES),
                  "min_categories": min_categories, "max_total": len(CATEGORIES) * 10,
                  "ranked": [], "insufficient": [], "not_ok": [], "facts": {}, "history": {}}
    run = conn.execute(
        "SELECT * FROM run WHERE status IN ('ok','aborted_budget') AND EXISTS "
        "(SELECT 1 FROM company_status c WHERE c.run_id=run.id AND c.status='ok') "
        "ORDER BY id DESC LIMIT 1").fetchone()
    if not run:
        return data
    rid = run["id"]
    data["run"] = {k: run[k] for k in ("id", "started_at", "finished_at", "status", "cost_eur",
                                       "searches", "rubric_version")}
    scores: dict[str, dict] = {}
    for r in conn.execute("SELECT slug, category, score, state FROM score WHERE run_id=?", (rid,)):
        scores.setdefault(r["slug"], {})[r["category"]] = {"score": r["score"], "state": r["state"]}
    for f in conn.execute("SELECT * FROM fact WHERE run_id=? ORDER BY id", (rid,)):
        data["facts"].setdefault(f["slug"], []).append({
            "category": f["category"], "key": f["key"], "value": f["value"], "unit": f["unit"],
            "state": f["state"], "source_urls": json.loads(f["source_urls"] or "[]"),
            "confidence": f["confidence"], "rationale": f["rationale"]})
    descriptions = db.latest_descriptions(conn, rid)
    for row in conn.execute(
            "SELECT k.*, s.website, s.hq, s.sector_label FROM ranking k JOIN startup s USING(slug) "
            "WHERE k.run_id=? ORDER BY k.ranked DESC, k.rank, k.name", (rid,)):
        item = {"slug": row["slug"], "name": row["name"], "website": row["website"], "hq": row["hq"],
                "sector": row["sector_label"], "description": descriptions.get(row["slug"]),
                "rank": row["rank"], "total": row["total"],
                "rescaled_total": row["rescaled_total"], "coverage": row["coverage"],
                "cells": _cells(scores.get(row["slug"], {}), data["facts"].get(row["slug"], []))}
        data["ranked" if row["ranked"] else "insufficient"].append(item)
    data["not_ok"] = [
        {"slug": r["slug"], "name": r["name"], "status": r["status"], "reason": _public_reason(r["reason"])}
        for r in conn.execute(
            "SELECT c.slug, s.name, c.status, c.reason FROM company_status c JOIN startup s USING(slug) "
            "WHERE c.run_id=? AND c.status!='ok' ORDER BY s.name", (rid,))]
    for r in conn.execute(
            "SELECT k.name, k.rescaled_total, u.started_at FROM ranking k JOIN run u ON u.id=k.run_id "
            "WHERE k.ranked=1 AND u.rubric_version=? ORDER BY k.run_id", (run["rubric_version"],)):
        data["history"].setdefault(r["name"], []).append([r["started_at"], r["rescaled_total"]])
    return data


def build_site(conn: sqlite3.Connection, out_dir: Path, min_categories: int = DEFAULT_MIN_CATEGORIES,
               web_dist: Path | None = None) -> None:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if web_dist is not None:
        shutil.copytree(web_dist, out_dir, dirs_exist_ok=True)
    (out_dir / "data.json").write_text(json.dumps(_data(conn, min_categories), indent=1))

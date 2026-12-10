"""SQLite persistence. Append-only: every weekly run is kept, history lives inside the DB."""

import json
import sqlite3
from pathlib import Path

from startup_monitoring.config import Startup
from startup_monitoring.models import Fact

SCHEMA = """
CREATE TABLE IF NOT EXISTS startup(
  slug TEXT PRIMARY KEY, name TEXT, website TEXT, hq TEXT, sector_label TEXT);
CREATE TABLE IF NOT EXISTS run(
  id INTEGER PRIMARY KEY AUTOINCREMENT, started_at TEXT, finished_at TEXT, status TEXT,
  cost_eur REAL, tokens INTEGER, searches INTEGER, rubric_version TEXT);
CREATE TABLE IF NOT EXISTS company_status(
  run_id INTEGER, slug TEXT, status TEXT, reason TEXT, PRIMARY KEY(run_id, slug));
CREATE TABLE IF NOT EXISTS fact(
  id INTEGER PRIMARY KEY AUTOINCREMENT, run_id INTEGER, slug TEXT, category TEXT, key TEXT,
  value TEXT, unit TEXT, state TEXT, source_urls TEXT,
  retrieved_at TEXT, /* insert time, not page fetch time */
  confidence TEXT,
  rationale TEXT, verification_status TEXT NOT NULL DEFAULT 'unverified');
CREATE TABLE IF NOT EXISTS score(
  run_id INTEGER, slug TEXT, category TEXT, score INTEGER, state TEXT,
  PRIMARY KEY(run_id, slug, category));
CREATE TABLE IF NOT EXISTS company_description(
  run_id INTEGER, slug TEXT, description TEXT, PRIMARY KEY(run_id, slug));
CREATE TABLE IF NOT EXISTS ranking(
  run_id INTEGER, slug TEXT, name TEXT, total INTEGER, rescaled_total REAL, coverage REAL,
  rank INTEGER, ranked INTEGER, PRIMARY KEY(run_id, slug));
"""


def connect(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()


def start_run(conn: sqlite3.Connection, rubric_version: str) -> int:
    cur = conn.execute(
        "INSERT INTO run(started_at, status, rubric_version) VALUES (datetime('now'), 'running', ?)",
        (rubric_version,),
    )
    conn.commit()
    return int(cur.lastrowid)


def finish_run(conn: sqlite3.Connection, run_id: int, status: str, cost_eur: float,
               tokens: int, searches: int) -> None:
    conn.execute(
        "UPDATE run SET finished_at=datetime('now'), status=?, cost_eur=?, tokens=?, searches=? WHERE id=?",
        (status, cost_eur, tokens, searches, run_id),
    )
    conn.commit()


def save_startups(conn: sqlite3.Connection, startups: list[Startup]) -> None:
    conn.executemany(
        "INSERT OR REPLACE INTO startup(slug, name, website, hq, sector_label) VALUES (?,?,?,?,?)",
        [(s.slug, s.name, s.website, s.hq, s.sector_label) for s in startups],
    )
    conn.commit()


def save_facts(conn: sqlite3.Connection, run_id: int, slug: str, facts: list[Fact]) -> None:
    conn.executemany(
        "INSERT INTO fact(run_id, slug, category, key, value, unit, state, source_urls, retrieved_at,"
        " confidence, rationale) VALUES (?,?,?,?,?,?,?,?,datetime('now'),?,?)",
        [(run_id, slug, f.category, f.key, None if f.value is None else str(f.value), f.unit, f.state,
          json.dumps(f.source_urls), f.confidence, f.rationale) for f in facts],
    )
    conn.commit()


def save_company_status(conn: sqlite3.Connection, run_id: int, slug: str, status: str,
                        reason: str | None) -> None:
    conn.execute("INSERT OR REPLACE INTO company_status(run_id, slug, status, reason) VALUES (?,?,?,?)",
                 (run_id, slug, status, reason))
    conn.commit()


def save_description(conn: sqlite3.Connection, run_id: int, slug: str, description: str | None) -> None:
    if not description:
        return
    conn.execute("INSERT OR REPLACE INTO company_description(run_id, slug, description) VALUES (?,?,?)",
                 (run_id, slug, description))
    conn.commit()


def latest_descriptions(conn: sqlite3.Connection, run_id: int) -> dict[str, str]:
    """Most recent description per company up to and including run_id."""
    rows = conn.execute(
        "SELECT slug, description FROM company_description WHERE run_id<=? ORDER BY run_id", (run_id,))
    return {r["slug"]: r["description"] for r in rows}


def latest_run_id(conn: sqlite3.Connection) -> int | None:
    row = conn.execute("SELECT MAX(id) FROM run").fetchone()
    return row[0]


def save_scores(conn: sqlite3.Connection, run_id: int, slug: str, scores) -> None:
    conn.executemany(
        "INSERT OR REPLACE INTO score(run_id, slug, category, score, state) VALUES (?,?,?,?,?)",
        [(run_id, slug, s.category, s.score, s.state) for s in scores],
    )
    conn.commit()


def save_ranking(conn: sqlite3.Connection, run_id: int, rows) -> None:
    conn.executemany(
        "INSERT OR REPLACE INTO ranking(run_id, slug, name, total, rescaled_total, coverage, rank, ranked)"
        " VALUES (?,?,?,?,?,?,?,?)",
        [(run_id, r.slug, r.name, r.total, r.rescaled_total, r.coverage, r.rank, int(r.ranked)) for r in rows],
    )
    conn.commit()

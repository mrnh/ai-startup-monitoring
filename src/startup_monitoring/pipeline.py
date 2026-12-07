"""Weekly pipeline: research -> identity check -> store facts -> score -> rank."""

import sqlite3
from dataclasses import dataclass
from urllib.parse import urlparse

from startup_monitoring import db
from startup_monitoring.budget import BudgetGuard, CompanyBudgetExceeded, RunBudgetExceeded
from startup_monitoring.config import Rubric, Settings, Startup
from startup_monitoring.research import ResearchClient, ResearchError
from startup_monitoring.scoring import CategoryScore, rank_companies, score_company


@dataclass
class RunSummary:
    run_id: int
    status: str
    cost_eur: float
    ok: int
    failed: int
    skipped: int


def _host(url: str | None) -> str:
    if not url or not url.strip():
        return ""
    url = url.split()[0]  # the agent sometimes appends commentary after the URL
    parsed = urlparse(url if "//" in url else f"//{url}")
    host = (parsed.hostname or "").lower()
    return host.removeprefix("www.")


def _same_company(configured: str, resolved: str | None) -> bool:
    want, got = _host(configured), _host(resolved)
    return bool(want and got and (got == want or got.endswith("." + want)))


def _on_domain(url: str, want: str) -> bool:
    host = _host(url)
    return host == want or host.endswith("." + want)


def _has_own_domain_evidence(configured: str, cf) -> bool:
    """Evidence the research really touched the company's own site: a page on its domain among the
    search results the tool returned, or among the sources of a reported fact."""
    want = _host(configured)
    if any(_on_domain(u, want) for u in cf.retrieved_urls):
        return True
    return any(_on_domain(u, want) for f in cf.facts if f.state == "reported" for u in f.source_urls)


def _cited_hosts(cf) -> str:
    hosts = sorted({_host(u) for f in cf.facts for u in f.source_urls} - {""})
    return ", ".join(hosts[:5]) or "none"


def run_weekly(conn: sqlite3.Connection, startups: list[Startup], client: ResearchClient,
               rubric: Rubric, settings: Settings) -> RunSummary:
    db.init_schema(conn)
    active = [s for s in startups if s.status == "active"]
    db.save_startups(conn, active)
    run_id = db.start_run(conn, rubric.version)
    guard = BudgetGuard(settings.run_cap_eur, settings.per_company_cap_eur, settings.prices)

    scores: dict[str, list[CategoryScore]] = {}
    ok = failed = skipped = 0
    aborted = False
    status = "error"  # overwritten on a normal finish; an unexpected crash still records the run
    try:
        for s in active:
            if aborted:
                db.save_company_status(conn, run_id, s.slug, "skipped", "run budget exceeded")
                skipped += 1
                continue
            try:
                facts = client.research(s, guard)
                if not _same_company(s.website, facts.website_resolved):
                    raise ResearchError(
                        f"identity mismatch: expected {s.website}, agent resolved {facts.website_resolved}")
                if not _has_own_domain_evidence(s.website, facts):
                    raise ResearchError(
                        f"identity unverified: no page on {_host(s.website)} in the search results or "
                        f"reported sources; cited hosts: {_cited_hosts(facts)}")
                db.save_facts(conn, run_id, s.slug, facts.facts)
                db.save_description(conn, run_id, s.slug, facts.description)
                scores[s.slug] = score_company(rubric, facts.facts)
                db.save_scores(conn, run_id, s.slug, scores[s.slug])
                db.save_company_status(conn, run_id, s.slug, "ok", None)
                ok += 1
            except RunBudgetExceeded:
                aborted = True
                db.save_company_status(conn, run_id, s.slug, "skipped", "run budget exceeded")
                skipped += 1
            except (ResearchError, CompanyBudgetExceeded) as e:
                db.save_company_status(conn, run_id, s.slug, "failed", str(e))
                failed += 1
            except Exception as e:  # one bad company must not lose the whole run
                db.save_company_status(conn, run_id, s.slug, "failed",
                                       f"unexpected error: {type(e).__name__}")
                failed += 1

        rows = rank_companies(scores, {s.slug: s.name for s in active}, settings.min_categories)
        db.save_ranking(conn, run_id, rows)
        status = "aborted_budget" if aborted else ("failed" if active and ok == 0 else "ok")
    finally:
        db.finish_run(conn, run_id, status, guard.spent_eur, guard.total_tokens, guard.total_searches)
    return RunSummary(run_id, status, guard.spent_eur, ok, failed, skipped)

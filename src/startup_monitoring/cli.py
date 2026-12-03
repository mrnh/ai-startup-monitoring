"""Command line: `python -m startup_monitoring run|build`."""

import argparse
import os
import sys
from pathlib import Path
from typing import Callable

from startup_monitoring import db
from startup_monitoring.config import load_rubric, load_settings, load_startups
from startup_monitoring.pipeline import run_weekly
from startup_monitoring.research import ClaudeResearchClient
from startup_monitoring.site.export import build_site


def _default_factory(api_key, settings, rubric):
    return ClaudeResearchClient(settings, api_key, rubric)


def main(argv: list[str] | None = None, client_factory: Callable = _default_factory) -> int:
    parser = argparse.ArgumentParser(prog="startup_monitoring")
    sub = parser.add_subparsers(dest="cmd", required=True)
    run_p = sub.add_parser("run", help="research, score and store one weekly run")
    run_p.add_argument("--db", required=True, type=Path)
    run_p.add_argument("--config-dir", type=Path, default=Path("config"))
    run_p.add_argument("--run-cap-eur", type=float, default=None,
                       help="override the per-run hard cap (e.g. for a cheap pilot run)")
    build_p = sub.add_parser("build", help="build the static dashboard from the database")
    build_p.add_argument("--db", required=True, type=Path)
    build_p.add_argument("--out", required=True, type=Path)
    build_p.add_argument("--web", type=Path, default=None, help="prebuilt web app (web/dist) to publish")
    build_p.add_argument("--config-dir", type=Path, default=Path("config"))
    args = parser.parse_args(argv)

    if args.cmd == "run":
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            print("error: ANTHROPIC_API_KEY is not set", file=sys.stderr)
            return 2
        cfg = args.config_dir
        settings = load_settings(cfg / "settings.yaml")
        if args.run_cap_eur is not None:
            settings = settings.model_copy(update={"run_cap_eur": args.run_cap_eur})
        rubric = load_rubric(cfg / "rubric.yaml")
        startups = load_startups(cfg / "startups.yaml")
        args.db.parent.mkdir(parents=True, exist_ok=True)
        conn = db.connect(args.db)
        summary = run_weekly(conn, startups, client_factory(api_key, settings, rubric), rubric, settings)
        print(f"run {summary.run_id}: {summary.status}, ok={summary.ok} failed={summary.failed} "
              f"skipped={summary.skipped}, cost={summary.cost_eur:.2f} EUR")
        if summary.status != "ok":
            print(f"::warning::run finished with status {summary.status}")
        return 1 if summary.status == "failed" else 0

    args.out.mkdir(parents=True, exist_ok=True)
    conn = db.connect(args.db)
    db.init_schema(conn)
    build_site(conn, args.out, load_settings(args.config_dir / "settings.yaml").min_categories, args.web)
    return 0

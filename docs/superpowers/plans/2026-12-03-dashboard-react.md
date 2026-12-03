# Dashboard v0.2.0 (React) Implementation Plan

> **For agentic workers:** use superpowers:executing-plans. Checkbox steps.

**Goal:** Replace the Jinja/Plotly site with a static React dashboard led by a top-10 stacked bar chart.
**Architecture:** Python exports `data.json` from SQLite; a Vite/React/TS/Tailwind app in `web/` reads it; Pages artifact = built app + data.json.
**Tech Stack:** Python 3.12, pytest; Node 22, Vite, React, TypeScript, Tailwind, Vitest.
**Spec:** docs/superpowers/specs/2026-12-03-dashboard-react-design.md

## Global Constraints
- Scoring/DB/research untouched; version 0.2.0 in `pyproject.toml` and `__version__`.
- Secret only in the research job; ci.yml read-only, no secrets (tests pin this).
- Imputed points = mean of known category scores; `sum(points) == rescaled_total`.

## Review Focus
- Company with all categories known: no imputed segments. Company at exactly `min_categories`: imputed fills the rest.
- Empty DB / no run: `data.json` has `run: null`, app shows an empty-state, no crash.
- Fewer than 10 ranked companies: chart shows what exists.
- Source URLs rendered with `rel="noopener noreferrer"`, only http(s).
- Hash routes for unknown slug show "not found".

### Task 1: Python export (`site/export.py`, CLI `build`)
**Files:** Create `src/startup_monitoring/site/export.py`, `tests/test_export.py`; modify `cli.py`, delete `site/build.py`, `site/templates/`, `tests/test_site.py`, plotly/jinja2 deps.
**Interfaces:** Produces `build_site(conn, out_dir, min_categories=5, web_dist: Path|None=None) -> None` writing `out_dir/data.json` (and copying `web_dist` contents if given). `data.json` keys: `version, run, categories, min_categories, max_total, ranked, insufficient, not_ok, facts, history`; each ranking item has `cells[{category, score, state, imputed, points}]`.
- [ ] Tests: imputed points sum equals `rescaled_total`; missing cell has `imputed` true and `score` null; estimated cell keeps state; empty DB gives `run: null`; `web_dist` copied; CLI `build` writes `data.json` and never the API key.
- [ ] Implement; run `uv run pytest -q`; commit.

### Task 2: Web app (`web/`)
**Files:** `web/` Vite+React+TS+Tailwind; `src/lib/chart.ts` (+ `chart.test.ts`), `src/App.tsx`, `components/{TopChart,RankingTable,CompanyPage,Methodology,Legend}.tsx`.
**Interfaces:** `topTen(ranked): Ranked[]`; `segments(cells): {category,start,width,state}[]` (pure, Vitest-tested); hash routes `#/`, `#/company/<slug>`, `#/methodology`.
- [ ] Vitest for `segments` (stacking, imputed width) and `topTen`; implement; `npm run build`; commit.

### Task 3: CI, workflow, docs, release
- [ ] `weekly.yml` research job: setup-node 22, `npm ci && npm run build` in `web/`, build step passes `--web web/dist`; `ci.yml` adds web test+build; extend `tests/test_workflows.py` (no secret in ci, still only schedule/dispatch).
- [ ] README + version 0.2.0 + changelog line; full test run; push; tag v0.2.0.

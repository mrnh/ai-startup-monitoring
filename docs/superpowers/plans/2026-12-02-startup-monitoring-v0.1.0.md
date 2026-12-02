# startup-monitoring v0.1.0 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A weekly GitHub Action researches 27 German AI/robotics startups with a Claude web-search agent, scores them deterministically in code, stores everything in SQLite and publishes a static Plotly dashboard on GitHub Pages.

**Architecture:** Approach A from the spec: one pipeline, research agent per company returns schema-validated facts, plain-Python scoring from a versioned rubric, append-only SQLite (history inside the DB), static site generated from the DB. A budget guard wraps all LLM calls. The DB lives as a single force-pushed commit on the `data` branch.

**Tech Stack:** Python 3.12, uv, anthropic SDK, pydantic v2, PyYAML, sqlite3 (stdlib), Plotly, Jinja2, pytest, GitHub Actions + Pages.

**Spec:** `docs/superpowers/specs/2026-12-02-startup-monitoring-design.md` (approved 2026-12-02). Read it first; section numbers below refer to it.

## Global Constraints

- License MIT; open source; code only. **No Dealroom valuation bands or "signal" scores anywhere in the repo** (seed file: name, website, HQ, sector label only).
- Cost: **hard cap €10 per weekly run, target ≤ €5.** Prices live in `config/settings.yaml`, not in code (current API/web-search pricing is unverified; verify in Task 5).
- 8 categories, each 0–10: `funding_valuation`, `revenue_traction`, `headcount_growth`, `investor_quality`, `team_track_record`, `product_momentum`, `news_presence`, `public_perception`.
- Fact states: `reported | estimated | missing`. `estimated` requires `rationale` + `confidence`; `reported` requires ≥1 source URL.
- Scoring is code, never LLM. Absolute thresholds in `config/rubric.yaml`; `rubric_version` stored per run.
- Missing data: `rescaled_total = mean(known category scores) × 8`; **ranked only if ≥ 4 of 8 categories are reported/estimated**, else "Insufficient data" list. Equal weights.
- Workflows trigger only on `schedule` and `workflow_dispatch`; **never `pull_request_target`**; PR CI never sees secrets or runs the agent.
- Weekly cron Monday early UTC. Persistence: `startups.db` force-pushed as one commit on branch `data`; `main` holds code only.
- Version starts at `0.1.0` (`pyproject.toml` + `startup_monitoring.__version__`); patch bump per release.
- Commits end with the attribution trailers given by the session. Work in `/home/user/startup-monitoring`.

## Review Focus

Most likely first; each has a pinning test in the owning task.
1. **Generic company names** ("Plato", "Theo", "Born"): agent returns facts for a different company → resolved website domain must match the configured one, else the company is marked failed (Task 6).
2. **Malformed/hallucinated model output** (e.g. `reported` fact without source) → rejected, one retry, then failed marker; never stored as a fact (Task 5).
3. **Company with zero usable categories** → unranked, no division by zero (Task 4).
4. **Budget exceeded mid-run** → completed companies kept, remaining marked skipped, run status `aborted_budget`, dashboard still builds (Task 6, 7).
5. **First run with no prior DB/history** and **equal totals** → empty trend chart renders; tie order deterministic (by name) (Task 4, 7).

## File Structure

```
pyproject.toml  LICENSE  README.md  .gitignore
config/{startups.yaml, rubric.yaml, settings.yaml}
src/startup_monitoring/
  __init__.py       __version__
  config.py         load startups/rubric/settings
  models.py         Fact, CompanyFacts, CATEGORIES
  db.py             schema + read/write helpers
  budget.py         BudgetGuard
  scoring.py        category scores, ranking
  research.py       ResearchClient protocol + ClaudeResearchClient
  pipeline.py       run_weekly
  site/build.py     build_site; site/templates/*.j2
  cli.py            `python -m startup_monitoring run|build`
tests/              one test file per module + tests/test_workflows.py
.github/workflows/{ci.yml, weekly.yml}
```

---

### Task 1: Scaffold, config loading, seed data

**Files:** Create `pyproject.toml`, `LICENSE`, `.gitignore`, `src/startup_monitoring/{__init__,config}.py`, `config/{startups,rubric,settings}.yaml`, `tests/test_config.py`.

**Interfaces — Produces:**
- `class Startup(BaseModel): slug: str; name: str; website: str; hq: str; sector_label: str; status: Literal["active","candidate"] = "active"`
- `class Settings(BaseModel): run_cap_eur: float = 10.0; target_eur: float = 5.0; per_company_cap_eur: float = 0.30; min_categories: int = 4; research_model: str; max_searches_per_company: int; prices: Prices`
- `class Prices(BaseModel): input_per_mtok_eur: float; output_per_mtok_eur: float; search_per_call_eur: float`
- `class CategoryRule(BaseModel): metric: str; bands: list[Band]` with `Band(min: float, score: int)`; `class Rubric(BaseModel): version: str; categories: dict[str, CategoryRule]`
- `load_startups(path: Path) -> list[Startup]`, `load_settings(path: Path) -> Settings`, `load_rubric(path: Path) -> Rubric`

- [ ] **Step 1:** `git init` (branch `main`), add `.gitignore` (`.venv/`, `*.db`, `site_out/`, `__pycache__/`), MIT `LICENSE`, `pyproject.toml` (name `startup-monitoring`, version `0.1.0`, deps above, dev deps pytest, `requires-python >=3.12`).
- [ ] **Step 2: Write failing tests** in `tests/test_config.py`:
  - `test_startups_seed_has_27_active`: `len([s for s in load_startups(P) if s.status=="active"]) == 27`; slugs unique; every `website` starts with `https://`.
  - `test_candidates_flagged`: slugs `project-q`, `twentyfour-industries`, `alpine-eagle` have `status == "candidate"`.
  - `test_rubric_covers_all_categories`: `set(load_rubric(P).categories) == set(CATEGORIES)`; each rule's bands sorted ascending by `min`.
  - `test_seed_has_no_dealroom_data`: raw text of `config/startups.yaml` contains none of `"dealroom"`, `"valuation"`, `"signal"`.
- [ ] **Step 3:** Run `uv run pytest tests/test_config.py -v` → FAIL (modules missing).
- [ ] **Step 4:** Implement `config.py`. Seed `startups.yaml` with the 27 spec §3 companies + 3 candidates; websites are best-known official domains and **must be confirmed by the owner** (spec call C1; mark unverified ones with a `# TODO confirm` comment and list them in the README). `rubric.yaml`: version `2026.12-draft`, one `metric` per category (e.g. `headcount` → bands 0/1/10/25/50/100/200…, `sentiment_score` in [-1,1]); values are first guesses, tuned in Task 9. `settings.yaml`: prices as placeholders marked `# verify`.
- [ ] **Step 5:** Run tests → PASS. Commit `chore: scaffold project, config and seed data`.

### Task 2: Fact models and SQLite layer

**Files:** Create `src/startup_monitoring/{models,db}.py`, `tests/{test_models,test_db}.py`.

**Interfaces — Produces:**
- `CATEGORIES: tuple[str, ...]` (the 8 ids, in spec order); `State = Literal["reported","estimated","missing"]`
- `class Fact(BaseModel): category: str; key: str; value: float | str | None; unit: str | None = None; state: State; source_urls: list[str] = []; confidence: Literal["low","medium","high"] | None = None; rationale: str | None = None`
- `class CompanyFacts(BaseModel): slug: str; website_resolved: str | None; facts: list[Fact]`
- `db.connect(path: Path) -> sqlite3.Connection`; `db.init_schema(conn) -> None` (idempotent)
- `db.start_run(conn, rubric_version: str) -> int`; `db.finish_run(conn, run_id: int, status: str, cost_eur: float, tokens: int, searches: int) -> None` (status ∈ `ok|aborted_budget|failed`)
- `db.save_startups(conn, startups: list[Startup]) -> None`; `db.save_facts(conn, run_id: int, slug: str, facts: list[Fact]) -> None`; `db.save_company_status(conn, run_id: int, slug: str, status: str, reason: str | None) -> None` (status ∈ `ok|failed|skipped`)
- `db.latest_run_id(conn) -> int | None` (`score`/`ranking` tables are created here; their save helpers come in Task 4)
- Tables per spec §6, including `fact.verification_status` default `'unverified'`.

- [ ] **Step 1: Write failing tests.** `test_models`: `Fact(state="reported", source_urls=[])` raises `ValidationError`; `Fact(state="estimated", rationale=None, ...)` raises; `Fact(state="missing", value=5)` raises (missing ⇒ `value is None`); a valid reported fact round-trips via `model_dump_json`. `test_db`: `init_schema` twice does not raise; two runs saved to one DB are both retained (`SELECT COUNT(*) FROM run` = 2); `latest_run_id` is `None` on empty DB; saved fact has `verification_status == "unverified"`.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement (validators on `Fact`; plain SQL, no ORM). **Step 4:** Run → PASS. **Step 5:** Commit `feat: fact models and sqlite schema`.

### Task 3: Budget guard

**Files:** Create `src/startup_monitoring/budget.py`, `tests/test_budget.py`.

**Interfaces — Consumes:** `Prices`, `Settings`. **Produces:**
- `class CompanyBudgetExceeded(Exception)`, `class RunBudgetExceeded(Exception)`
- `class BudgetGuard: __init__(self, run_cap_eur: float, per_company_cap_eur: float, prices: Prices)`; `record(self, slug: str, input_tokens: int, output_tokens: int, searches: int) -> None` (raises after adding the cost if a cap is crossed); `spent_eur: float`; `total_tokens: int`; `total_searches: int`; `company_spent(slug: str) -> float`

- [ ] **Step 1: Write failing tests** with prices `1.0/5.0/0.01` (€/Mtok in, €/Mtok out, €/search): cost of `record("a", 1_000_000, 0, 0)` is exactly 1.0; crossing the per-company cap raises `CompanyBudgetExceeded` and a *different* company can still record; crossing the run cap raises `RunBudgetExceeded`; `spent_eur` sums across companies.
- [ ] **Step 2–4:** Run → FAIL; implement; run → PASS. **Step 5:** Commit `feat: budget guard`.

### Task 4: Scoring and ranking

**Files:** Create `src/startup_monitoring/scoring.py`, `tests/test_scoring.py`.

**Interfaces — Consumes:** `Rubric`, `Fact`, `CATEGORIES`. **Produces:**
- `@dataclass CategoryScore: category: str; score: int | None; state: State` (score `None` iff state `missing`)
- `@dataclass RankingRow: slug: str; name: str; total: int; rescaled_total: float | None; coverage: float; rank: int | None; ranked: bool`
- `score_category(rule: CategoryRule, fact: Fact | None) -> CategoryScore` — highest band whose `min <=` value; below the lowest band → lowest band's score; no fact or `missing` or non-numeric value → missing.
- `score_company(rubric: Rubric, facts: list[Fact]) -> list[CategoryScore]` — one entry per category in `CATEGORIES`, using the fact whose `key == rule.metric`.
- `rank_companies(scores: dict[str, list[CategoryScore]], names: dict[str, str], min_categories: int) -> list[RankingRow]` — sorted by `rescaled_total` desc, ties by name asc; unranked rows after ranked, `rank=None`.
- `db.save_scores(conn, run_id: int, slug: str, scores: list[CategoryScore]) -> None`; `db.save_ranking(conn, run_id: int, rows: list[RankingRow]) -> None` (added to `db.py`; round-trip test in `test_scoring.py`)

- [ ] **Step 1: Write failing tests** with a 2-band toy rubric: `headcount` 30 with bands `[0→1, 50→7, 200→10]` → 1; 50 → 7; 5000 → 10; estimated fact keeps `state == "estimated"`; missing fact → `score is None`. Ranking: 8 known scores of 5 → `rescaled_total == 40.0`; 4 known scores of 5 → `rescaled_total == 40.0`, `coverage == 0.5`; **3 known → `ranked is False`, `rank is None`; 0 known → no exception, `ranked is False`, `rescaled_total is None`** (Review Focus 3); **two companies with equal totals are ordered by name** (Review Focus 5).
- [ ] **Step 2–4:** Run → FAIL; implement; run → PASS. **Step 5:** Commit `feat: deterministic scoring and ranking`.

### Task 5: Research agent

**Files:** Create `src/startup_monitoring/research.py`, `tests/test_research.py`, `tests/fixtures/` (recorded JSON responses).

**Interfaces — Consumes:** `Startup`, `CompanyFacts`, `BudgetGuard`, `Settings`. **Produces:**
- `class ResearchError(Exception)`
- `class ResearchClient(Protocol): def research(self, startup: Startup, guard: BudgetGuard) -> CompanyFacts`
- `class ClaudeResearchClient: __init__(self, settings: Settings, api_key: str, sdk_client: Any | None = None)` implementing the protocol: Claude API with the web search tool (`max_uses = settings.max_searches_per_company`), a system prompt listing the 8 categories and the metric keys from the rubric, instruction to return JSON matching `CompanyFacts` with source URLs, the three states and the estimate rationale; reports usage to `guard.record(...)` after every API call.
- `parse_company_facts(raw: str, slug: str) -> CompanyFacts` (pure function; raises `ResearchError` on invalid JSON/schema)

- [ ] **Step 1: Verify current Anthropic pricing and web-search tool syntax** from the official docs (use the `claude-api` skill); fill `settings.yaml` prices; note the date in a comment.
- [ ] **Step 2: Write failing tests** (no network, `sdk_client` is a fake): `parse_company_facts` rejects a `reported` fact with no source and non-JSON text with `ResearchError` (**Review Focus 2**); fake client returns invalid output once then a valid fixture → `research()` returns facts and the guard recorded **both** calls; invalid twice → raises `ResearchError`; `RunBudgetExceeded` from the guard propagates unchanged; the API key never appears in any exception message.
- [ ] **Step 3–5:** Run → FAIL; implement (one retry on validation failure, no other retries); run → PASS; commit `feat: claude research client`.

### Task 6: Pipeline

**Files:** Create `src/startup_monitoring/pipeline.py`, `tests/test_pipeline.py`.

**Interfaces — Consumes:** everything above. **Produces:**
- `@dataclass RunSummary: run_id: int; status: str; cost_eur: float; ok: int; failed: int; skipped: int`
- `run_weekly(conn, startups: list[Startup], client: ResearchClient, rubric: Rubric, settings: Settings) -> RunSummary` — only `status == "active"` startups; creates its own `BudgetGuard` from settings; per company: research → check `website_resolved` domain equals the configured website's domain (else `failed`, reason `"identity mismatch"`) → save facts → score; `ResearchError` or `CompanyBudgetExceeded` → company `failed`, continue (spec call C5: never reuse stale data); `RunBudgetExceeded` → mark current + remaining `skipped`, run status `aborted_budget`; finally rank, save, `finish_run`.

- [ ] **Step 1: Write failing tests** with `FakeResearchClient` (dict slug → facts or exception): happy path of 3 companies → `ok == 3`, ranking saved; **identity mismatch → company failed, no facts stored** (Review Focus 1); one company raising `ResearchError` → others still complete, run status `ok`, failed count 1; **fake raising `RunBudgetExceeded` on 2nd of 3 → status `aborted_budget`, 1st kept, 2nd failed/skipped, 3rd skipped** (Review Focus 4); candidates are not researched; two consecutive `run_weekly` calls on one DB leave 2 runs.
- [ ] **Step 2–4:** Run → FAIL; implement; run → PASS. **Step 5:** Commit `feat: weekly pipeline`.

### Task 7: Static dashboard

**Files:** Create `src/startup_monitoring/site/{build.py,templates/{index,company,methodology}.html.j2}`, `tests/test_site.py`.

**Interfaces — Consumes:** DB helpers (add read helpers to `db.py` as needed, tested via `test_site`). **Produces:** `build_site(conn: sqlite3.Connection, out_dir: Path) -> None` writing `index.html`, `companies/<slug>.html`, `methodology.html`, self-contained (Plotly JS embedded or one shared file), no external requests.

Content per spec §8: ranking table (rank, total with "rescaled" flag, coverage %, per-category mini bars), state styling (reported solid, estimated hatched + tooltip with method/confidence, missing grey), "Insufficient data" list, company page with facts and source links and score-history chart, methodology page (rubric, states, "not investment advice", "ranking compares only the listed companies"), footer with last run date, cost, rubric version.

- [ ] **Step 1: Write failing tests** on a DB seeded by the pipeline with fakes: `index.html` contains every ranked company name in rank order; an estimated fact renders with CSS class `state-estimated` and its rationale text, a missing one with `state-missing`; unranked company appears under the "Insufficient data" heading and not in the ranking table; a company page lists each source URL as a link; **empty DB / single run builds without error and the trend chart section shows a "not enough history yet" note** (Review Focus 5); built files contain no `http://` or `https://` script/link tags pointing off-site; methodology page contains "not investment advice".
- [ ] **Step 2–4:** Run → FAIL; implement; run → PASS. **Step 5:** Commit `feat: static dashboard`.

### Task 8: CLI and workflows

**Files:** Create `src/startup_monitoring/cli.py`, `src/startup_monitoring/__main__.py`, `.github/workflows/{ci.yml,weekly.yml}`, `tests/test_workflows.py`, `tests/test_cli.py`.

**Interfaces — Produces:** `main(argv: list[str] | None = None) -> int` with subcommands `run --db PATH` (reads `ANTHROPIC_API_KEY` from env, exits 2 with a clear message if unset, never prints it) and `build --db PATH --out DIR`.

Workflow requirements: `ci.yml` on `push` and `pull_request`, runs `uv run pytest`, `permissions: contents: read`, **no `secrets.` reference**. `weekly.yml`: `on: schedule (cron "17 5 * * 1") + workflow_dispatch`; `concurrency` group so runs never overlap; job uses `environment: production` holding `ANTHROPIC_API_KEY`; steps: checkout `main`; fetch `data` branch into `./data-branch` if it exists (first run: none); `uv run python -m startup_monitoring run --db data-branch/startups.db`; `build`; upload Pages artifact + deploy via `actions/deploy-pages`; finally create an orphan commit containing only `startups.db` and `git push --force origin HEAD:data`; step ordering: DB push happens only after a successful run step; job `timeout-minutes: 60`.

- [ ] **Step 1: Write failing tests.** `test_workflows`: parse both YAMLs; no file contains `pull_request_target`; `weekly.yml` triggers are exactly `{schedule, workflow_dispatch}`; `ci.yml` has no `secrets.`; `weekly.yml` has `timeout-minutes`, `concurrency` and `environment`. `test_cli`: `run` without the env var exits 2 and stderr does not contain a key value; with a fake injected client (CLI takes a `client_factory` argument) `run` then `build` produces `index.html`; **when `--db` does not exist yet, `run` creates it** (first run, Review Focus 5).
- [ ] **Step 2–4:** Run → FAIL; implement; run → PASS. **Step 5:** Commit `feat: cli and github workflows`.

### Task 9: Docs, publish, first real run

**Files:** Create/modify `README.md`; owner actions listed below.

- [ ] **Step 1: README** with: what/why, architecture diagram (from spec §5), how to run locally, data states and scoring explanation, security model, cost model, MIT license, "not investment advice", note that scheduled workflows in public repos pause after 60 days without activity (see spec §9; check after ~50 days that `weekly.yml` is still enabled).
- [ ] **Step 2: Confirm with the owner before anything outward-facing:** GitHub username/org, then `gh repo create startup-monitoring --public --source . --push`; enable secret scanning + push protection; set Pages source to GitHub Actions; create Environment `production` and add `ANTHROPIC_API_KEY`. **Owner action: set a hard monthly spend limit on that key at the provider.**
- [ ] **Step 3: Pilot run** via `workflow_dispatch` with the cap temporarily lowered via a `run_cap_eur` input; read the cost per company from the run table; adjust `research_model` and `max_searches_per_company` until a full run projects to ≤ €5.
- [ ] **Step 4: Tune `rubric.yaml` thresholds** against the real first-run facts with the owner; bump `rubric.version`; confirm website TODOs and the three candidate companies (Project Q, Twentyfour Industries, Alpine Eagle) with the owner.
- [ ] **Step 5:** Full run, check the live Pages site (ranking, hatched estimates, insufficient-data list, methodology), tag `v0.1.0`, commit `docs: readme and v0.1.0`.

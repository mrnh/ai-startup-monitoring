# startup-monitoring — Design

Status: DRAFT for approval · Date: 2026-12-02 · Target first release: v0.1.0

## 1. Intent and why

A weekly, fully automated agent researches a fixed list of German AI/robotics startups,
turns the findings into per-category scores (0–10), ranks the startups by total score,
stores everything in SQLite and publishes a public static dashboard.

This is a **private showcase project** to demonstrate building reliable AI/agent
solutions in public — not a business product. It should still deliver *reliable* results:
every number must be traceable to a source, and anything guessed must be visibly labelled.

## 2. Goals / non-goals / anti-goals

**Goals**
- Weekly unattended run; public dashboard reachable by link (GitHub Pages).
- Traceable data: every data point has source URL(s), retrieval date, and a state.
- Deterministic, transparent scoring (rubric in versioned config).
- Cost: **hard cap €10 per weekly run, target ≤ €5.**
- Open source (MIT), good README/architecture docs, tests — it is a portfolio piece.

**Non-goals (v0.1.0)**
- Verifier agent (2-independent-source check) and "preferred sources" list → later iteration,
  but the data model is prepared for them (see §6).
- Startup discovery; the list is fixed.
- User accounts, live/interactive backend, any server.
- Investment advice; the dashboard states this.

**Anti-goals (failure even if it "works")**
- Visitors can trigger the agent or spend the owner's money.
- Any API key exposed in repo, logs, or fork workflows.
- Guessed values presented as facts.
- A run that silently exceeds budget or silently produces garbage.

## 3. Scope: startup list

Fixed list of **27 companies** (Dealroom export, founded 2022+, HQ Germany), seeded in
`config/startups.yaml`:
- 20 tagged AI (18) or Robotics (2): Black Forest Labs, MicroAGI, Peec AI, octonomy, nyonic,
  SynthFlow AI, Almetra, Protea, Kausable, GeneralMind, Interloom Technologies, Atira, telli,
  Rulemapping Solutions, Plato, Manex AI, MakerVerse, Emidat, Finches, Terras.
- 4 AI products tagged otherwise: Blockbrain, Mirelo AI, Cortea AI, Nenna AI.
- 3 defence with robotics/drones: Stark, SWARM Biotactics, TYTAN Technologies.
- Open: Project Q, Twentyfour Industries, Alpine Eagle (defence, unclassified) — checked in
  the first run, then included or dropped by the owner.

The list is a config file; adding/removing companies needs no code change.
Seed file stores **only** name, canonical website, HQ, sector label. **No Dealroom
valuation bands or "signal" scores are committed** (commercial data).
Many names are generic ("Plato", "Theo", "Born"), so each entry needs a canonical website
to disambiguate (see §11, call C1).

## 4. Approaches considered

| | Approach | Trade-off |
|---|---|---|
| **A (chosen)** | One pipeline; research agent per company (LLM + web search) → structured facts → **scoring in plain code** → SQLite → static site | Simple, cheap, testable, deterministic scores; verifier slots in later |
| B | Full multi-agent orchestration from day one | Stronger showcase but harder to debug, costlier, non-deterministic scoring |
| C | Mostly deterministic collectors, LLM for extraction only | Cheap/reliable but weak on private-company revenue/valuation; less agentic |

Chosen by the owner: **A**, because absolute-threshold rubrics belong in code
(same facts → same score) and the LLM should only gather and structure facts.

## 5. Architecture (approach A)

```
GitHub Action (cron weekly + manual dispatch, owner only)
  1. restore startups.db from `data` branch
  2. for each company in config/startups.yaml:
       research agent (Claude API + web search tool)  → facts JSON (schema-validated)
  3. scoring (pure Python, rubric from config/rubric.yaml) → category scores
  4. write run + facts + scores into SQLite (append-only, keyed by run_id)
  5. build static dashboard (React app + data.json; see 2026-12-03 dashboard design) → deploy to GitHub Pages
  6. overwrite startups.db on `data` branch (single squashed commit, force-push)
Budget guard wraps steps 2: token + search counters, per-company and per-run caps,
abort-and-log cleanly when exceeded.
```

Stack (call): Python 3.12, Anthropic SDK, pydantic (schema validation), SQLite (stdlib),
React/Vite/Tailwind static dashboard since v0.2.0, pytest, uv or pip for dependencies.

## 6. Data model (sketch; builder finalises)

- `startup(id, name, website, hq, sector_label)`
- `run(id, started_at, finished_at, status, cost_eur, tokens, searches, rubric_version)`
- `fact(id, run_id, startup_id, category, key, value, unit, state, source_urls, retrieved_at,
  confidence, rationale, verification_status)`
  - `state` ∈ **reported | estimated | missing**
  - `estimated` requires `rationale` (method + inputs) and `confidence`
  - `verification_status` ∈ unverified (v0.1.0 default) | verified | contradicted (later)
- `score(run_id, startup_id, category, score_0_10, state, coverage_inputs)`
- `ranking(run_id, startup_id, total, rescaled_total, coverage, rank, ranked bool)`

History lives **inside** the database (every weekly run appended), which enables trend charts.

## 7. Scoring

- **6 categories** (revised 2026-12-02 after the pilot run; the first draft had 8): 1 Funding & valuation ·
  2 Headcount & hiring growth · 3 Investor quality (count of named institutional investors, objective) ·
  4 Founder/team track record · 5 Product & technical momentum (linkable releases in the last 90 days) ·
  6 News presence (distinct outlets in the last 12 months). Dropped: Revenue & traction and Public perception
  (0 of 14 companies had a reported value). Total = sum of the 6 scores, maximum 60.
- **Absolute thresholds** (owner decision): fixed, versioned in `config/rubric.yaml`,
  e.g. headcount >200 → 10, >50 → 7. Values to be tuned once against real first-run data;
  `rubric_version` is stored per run so changes stay explainable.
- **Scoring is code, not LLM.** The agent supplies facts; code maps facts → scores.
  (Subjective categories like perception use a structured sentiment fact, then thresholds.)
- **Missing data** (owner decision): make an educated guess (state = `estimated`); if no
  reliable basis, state = `missing`, **exclude and rescale**: `rescaled_total = mean(known) × 6`.
- **Minimum coverage** (owner decision 2026-12-02, raised from my proposal of 4 after the pilot run): ≥ 5 of 6 categories must be reported/estimated to be
  ranked; otherwise the company appears in an "Insufficient data" list, unranked.
- **Count metrics** (investors, product releases, news outlets): searched-but-found-nothing becomes an `estimated` 0 with low confidence instead of `missing` (flagged `count: true` in the rubric).
- **Identity check:** a company passes only if a page on its configured domain appears in the search results the tool returned, or in the sources of a reported fact; failures name the cited hosts.
- Trends compare only runs with the same `rubric_version` (scores of different rubrics are not comparable).

## 8. Dashboard (static, GitHub Pages)

- Ranking table: rank, total (rescaled flagged), coverage %, per-category mini bars.
- Data-state styling: **reported = solid, estimated = hatched + tooltip (method/confidence),
  missing = greyed out.** Estimates are never shown as facts.
- Company detail page: facts with source links, scores, history of rank/score over weeks.
- Trend chart across runs; "Insufficient data" list.
- Methodology page (rubric, states, caveats, "not investment advice") and run info
  (date, cost, rubric version). Footer notes the ranking compares only the listed companies.
- Since v0.2.0 a React app (see 2026-12-03-dashboard-react-design.md); the v0.1.0 Python-only site was replaced.

## 9. Security and cost protection

- Workflows trigger only on `schedule` and `workflow_dispatch` (collaborators only).
  **No `pull_request_target`**; fork PR workflows get no secrets by GitHub design
  ([docs](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets)).
  PR CI runs tests only, never the agent.
- API key lives in a protected GitHub Environment secret; **hard spend limit set on the key**
  at the provider (owner action).
- Static site → no endpoint visitors can call; the agent is never reachable from the web.
- Budget guard in code (per-company + per-run cap, €10 hard / €5 target), logs cost per run.
- Logs/artifacts must not contain the key; secret scanning + push protection enabled on the repo.
- Scheduled workflows in public repos are disabled after 60 days without repository activity
  ([docs](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows));
  unverified whether bot commits count → add a keepalive/health check.

## 10. Persistence

Runners are ephemeral. Each run restores `startups.db` from the `data` branch and writes it
back as **one overwritten commit (force-push)**, so the repo does not grow. Full history is
inside the database (§6). `main` holds code only. Fallback if this proves awkward: GitHub
Release asset.

## 11. Decisions, calls, and what's left to the builder

**Owner decisions:** fixed German AI/robotics list (27, extendable); Pages static dashboard
(Option A); open source; absolute thresholds; estimate-or-exclude-and-rescale with visible
labelling; approach A; `data` branch persistence; €10 cap / €5 target; showcase not business.

**My calls (please check):**
- C1 Each company needs a canonical website; the first run resolves it and the owner confirms.
- C2 License MIT. Code only; repo contains no third-party commercial data.
- C3 Minimum coverage is 5/6 (owner decision after pilot, roughly 6/8; was 4/8); equal category weights.
- C4 Weekly cron Monday early UTC; manual dispatch for reruns.
- C5 If a company's research fails in a run: store a `failed` marker, keep it out of that
  week's ranking instead of reusing stale data silently.
- C6 Versioning: starts at v0.1.0; patch bump per release; suggest minor bump for new
  capabilities (verifier, preferred-source list).

**Left to the builder:** exact rubric threshold values (tune on first run), prompts and
fact schema per category, model choice per step (pilot a run, measure cost/quality against
the €5 target; verify current API and web-search pricing, which I have not checked),
search depth per company, DB schema details, test strategy (mock LLM + recorded fixtures),
dashboard layout, CI details.

## 12. Release plan

- **v0.1.0:** everything above except verifier and preferred-sources.
- **v0.2.0 (candidate):** preferred-sources list.
- **v0.3.0 (candidate):** verifier agent (2 independent sources → reliability flag per score).

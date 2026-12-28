# startup-monitoring

A weekly, fully automated agent that researches German AI and robotics startups, scores them
per category (0-10), ranks them, and publishes an interactive dashboard on GitHub Pages
(<https://mrnh.github.io/ai-startup-monitoring/>).

> Private showcase project: it demonstrates a reliable, cost-capped agent pipeline built in the open.
> **Not investment advice.** Data comes from public web sources and may be wrong or outdated.

## How it works

```
weekly.yml  (manual dispatch; Monday schedule currently PAUSED, see the comment in the file; the only workflow that can spend API budget)
  1. restore startups.db from the `data` branch
  2. per company: research agent (Claude + web search) -> schema-validated facts, source URLs, description
  3. scoring in plain Python from a versioned rubric (config/rubric.yaml)  -- the LLM never scores
  4. append run, facts, scores, ranking to SQLite (history lives inside the DB)
  5. export data.json, build the React app, deploy both to GitHub Pages
  6. overwrite startups.db on the `data` branch (one force-pushed commit; the repo does not grow)
A budget guard wraps step 2: per-company and per-run caps (hard cap 10 EUR per run, target 5 EUR).

site.yml    (manual button, or push to `main` touching web/ or the site code)
  restore startups.db -> export data.json -> build React app -> deploy.   No agent, no API key, no cost.

ci.yml      (push / pull request)  Python tests + web tests and build.   No secrets.
```

- **Fact states:** every data point is `reported` (with a source URL the search tool really returned),
  `estimated` (educated guess with method + confidence, shown hatched), or `missing`.
  For count metrics (investors, product releases, news outlets), "searched, found nothing" is stored as an
  estimated 0 with low confidence instead of `missing`.
- **Ranking:** 6 categories x 0-10, equal weights (max 60). A company needs at least 5 of 6 categories
  to be ranked; otherwise it is listed under "Insufficient data". A missing category is rescaled
  (mean of the known ones) and shown on the dashboard as a dashed placeholder.
- **Identity check:** many names are generic ("Plato", "Theo"). A company only passes if a page on its
  configured domain appears in the search results (or a reported source); otherwise it is marked failed
  for that run, and the reason names the hosts the agent cited.
- **Trends:** only runs with the same `rubric_version` are compared.

## Dashboard

Static React app (Vite + TypeScript + Tailwind) that reads a single `data.json` exported from SQLite.

- Top-10 stacked bar chart: one segment per category; solid = reported, hatched = estimated,
  dashed = placeholder. Hover a segment for the finding and a short rationale; click a name for sources.
- Adjustable category weights (display only): drag a handle between two categories to shift weight
  between them. The top 10 and the table re-rank live; the stored data and the weekly ranking always
  use equal weights. The address bar follows the weights (`#/?w=...`), so a link can be shared.
- Company pages with an agent-written description, all facts, sources and confidence. (`retrieved_at` in the
  database is the time a fact was stored, not when its source page was fetched.)
- Footer toggles for light/dark theme and vivid/calm chart colours (the calm palette is the owner's teal/green/slate set) (CSS variables in `web/src/index.css`).
- Favicon and a social preview card for shared links (`web/public/`).
- Info box with a workflow infographic, a methodology page, and a staleness banner when the data is older than 10 days.

## Run locally

```bash
uv sync
uv run pytest
export ANTHROPIC_API_KEY=...   # never commit this
uv run python -m startup_monitoring run --db work/startups.db
```

Build the full site (needs Node 22):

```bash
(cd web && npm ci && npm run build)
uv run python -m startup_monitoring build --db work/startups.db --out site_out --web web/dist
```

Work on the dashboard with hot reload, using the data of an existing database:

```bash
uv run python -m startup_monitoring build --db work/startups.db --out web/public   # writes web/public/data.json (git-ignored)
cd web && npm ci && npm run dev
npm test        # unit tests for the chart and weight logic
```

## Configuration

- `config/startups.yaml` - the fixed company list. Entries commented `confirmed by owner` have a verified
  website; the others are best guesses (`TODO confirm`) that the identity check guards.
  Candidates (`status: candidate`) are not researched.
- `config/rubric.yaml` - absolute scoring thresholds per category (versioned; changes start a new trend).
- `config/settings.yaml` - budget caps, model, searches per company, prices.

## Security model

- The agent runs only inside the scheduled / manually dispatched `weekly.yml`. The site is static,
  so visitors cannot trigger it or spend any API budget.
- The API key lives only in the `production` GitHub Environment secret, used by the research job.
  Fork pull requests get no secrets; the repo never uses `pull_request_target`; `ci.yml` and
  `site.yml` reference no secrets (all enforced by tests).
- Set a hard spend limit on the API key at the provider as a second line of defence.
- Actions are pinned to major versions that run on Node 24 (enforced by a test).
- Scheduled workflows in public repositories are disabled after 60 days without repository
  activity ([docs](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows)).
  Check after ~50 days that `weekly.yml` is still enabled.

## Ideas, not scheduled

Preferred-sources list; verifier agent (two independent sources -> reliability flag); agent-written one-line
summaries per score; weights stored in the URL so links keep them.

Design and plans: [`docs/superpowers/specs`](docs/superpowers/specs) and [`docs/superpowers/plans`](docs/superpowers/plans).

## License

MIT, see [LICENSE](LICENSE).

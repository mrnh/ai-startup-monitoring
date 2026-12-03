# startup-monitoring

A weekly, fully automated agent that researches German AI and robotics startups, scores them
per category (0-10), ranks them, and publishes a static dashboard on GitHub Pages.

> Private showcase project: it demonstrates a reliable, cost-capped agent pipeline built in the open.
> **Not investment advice.** Data comes from public web sources and may be wrong or outdated.

## How it works

```
GitHub Action (weekly cron / manual dispatch)
  1. restore startups.db from the `data` branch
  2. per company: research agent (Claude + web search) -> schema-validated facts (+ source URLs)
  3. scoring in plain Python from a versioned rubric (config/rubric.yaml)  -- the LLM never scores
  4. append run, facts, scores, ranking to SQLite (history lives inside the DB)
  5. build static dashboard (React, data.json) -> GitHub Pages

Dashboard-only changes redeploy for free via `site.yml` (manual button or push to `main` touching `web/`), without running the agent.
  6. overwrite startups.db on the `data` branch (one force-pushed commit; the repo does not grow)
A budget guard wraps step 2: per-company and per-run caps (hard cap 10 EUR per run, target 5 EUR).
```

- **Fact states:** every data point is `reported` (with source URL), `estimated` (educated guess
  with method + confidence, shown hatched), or `missing` (excluded; totals are rescaled).
- **Ranking:** 6 categories x 0-10, equal weights (max 60). A company needs at least 5 of 6 categories to be
  ranked; otherwise it is listed under "Insufficient data".
- **Identity check:** many names are generic ("Plato", "Theo"). If the agent resolves a different
  website than configured, the company is marked failed for that run.

Design and plan: [`docs/superpowers/specs`](docs/superpowers/specs) and [`docs/superpowers/plans`](docs/superpowers/plans).

## Run locally

```bash
uv sync
uv run pytest
export ANTHROPIC_API_KEY=...   # never commit this
uv run python -m startup_monitoring run --db work/startups.db
uv run python -m startup_monitoring build --db work/startups.db --out site_out
```

## Configuration

- `config/startups.yaml` - the fixed company list. **All website entries are unverified guesses**
  (marked `TODO confirm`) and must be confirmed before the first real run.
- `config/rubric.yaml` - absolute scoring thresholds (draft values, tuned after the first real run).
- `config/settings.yaml` - budget caps, model, search depth, prices.

## Security model

- The agent runs only inside a scheduled / manually dispatched GitHub Action. The site is static,
  so visitors cannot trigger it or spend any API budget.
- The API key lives only in the `production` GitHub Environment secret. Fork pull requests get no
  secrets; the repo never uses `pull_request_target` (enforced by a test).
- Set a hard spend limit on the API key at the provider as a second line of defence.
- Scheduled workflows in public repositories are disabled after 60 days without repository
  activity ([docs](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows)).
  Check after ~50 days that `weekly.yml` is still enabled.

## Roadmap

- v0.2.0 (candidate): preferred-sources list. v0.3.0 (candidate): verifier agent (two independent sources -> reliability flag).

## License

MIT, see [LICENSE](LICENSE).

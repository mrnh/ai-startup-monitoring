# Dashboard v0.2.0 — React front end (short design)

Status: approved by owner in chat 2026-12-03 ("approach 1 is fine, release right away, fine-tune later").

## Intent
The current Jinja/Plotly site looks simple and dated. A first-time visitor should grasp in seconds
**which are the 10 most relevant German AI/robotics startups right now**.

## Goals
- Hero: horizontal stacked bar chart of the top 10, sorted by total, each bar split into the 6 category contributions.
- Below: sortable table of all ranked companies, "insufficient data" list, company detail page (facts, sources, trust labels), methodology page.
- Trust labels kept: reported = solid, estimated = hatched (rationale on hover), **imputed** = dotted outline (category missing, filled with the company's mean of known categories).
- Imputation is display-only: `known_sum + missing × mean(known)` equals the stored `rescaled_total`; scoring and DB are unchanged.
- Static site on GitHub Pages; visitors can never trigger the agent.
- Trend chart only when ≥2 runs share a rubric version (hidden for now).

## Non-goals
Trend views as a headline feature, accounts, any server, changing scoring or research.

## Approaches
1. **Hand-built SVG bars in React + d3 scale helpers (chosen)** — full control of the three visual states; a bit more code.
2. Recharts — fast, but custom fills fight the library.
3. ECharts — heavy (~1 MB), harder to make distinctive.

## Architecture
- Python: `startup_monitoring.site.export` writes `data.json` from SQLite (latest run, ranking, per-category points with state and imputed flag, facts with sources, run meta, same-rubric history). `build` command: export JSON, then copy the prebuilt app.
- `web/`: Vite + React + TypeScript + Tailwind, hash routing (works on Pages without server rewrites). Vitest for the imputation/format helpers.
- CI: Node 22 builds `web/` in the research job; the built app and `data.json` form the Pages artifact. ci.yml also builds and tests the web app. The secret stays only in the research job.
- Old Jinja templates and Plotly dependency are removed.

## Calls (mine, adjustable)
Dark, high-contrast look, one colour per category; top 10 as hero; version 0.2.0.

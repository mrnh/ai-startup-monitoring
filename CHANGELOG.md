# Changelog

Versions follow `MAJOR.MINOR.PATCH`; every release bumps at least the patch number.

## 0.3.9 - 2026-12-28

### Changed
- Weekly schedule paused (commented out in `weekly.yml`) so no API costs accrue. Manual dispatch still works;
  uncomment the `schedule:` lines to resume.

## 0.3.8 - 2026-12-14

### Changed
- Footer label reads "latest run".

## 0.3.7 - 2026-12-14

### Changed
- Footer run time is shown in Central European time (CET/CEST).

## 0.3.6 - 2026-12-14

### Changed
- Footer shows the run start as date and time (UTC), not just the date.

## 0.3.5 - 2026-12-13

### Changed
- Missing-data segments use a dashed outline in the chart (matching the legend) instead of a dotted one.

## 0.3.4 - 2026-12-13

### Changed
- Default display is now light theme with the calm palette (saved visitor choices are kept).

## 0.3.3 - 2026-12-11

### Changed
- The full ranking table is now a collapsed accordion, so the first view is the chart.
- Calm palette: news presence uses `primary-300` (#457880); funding moves to `text-200` (#57687c).
- Accordion chevron is larger and points right when closed, down when open.
- Three candidate companies (Project Q, Twentyfour Industries, Alpine Eagle) are now active, 29 in total; Terras dropped (not an AI company).
- New subtitle ("Showcase: ...") and a shorter hint under the weight bar.

## 0.3.2 - 2026-12-11

### Changed
- "Calm" chart colours replaced by the owner's palette (teal, green, slate). Segments get a hairline edge and
  white or dark label text per colour, so every colour stays readable in both themes.

## 0.3.1 - 2026-12-11

### Added
- Two display toggles in the page footer: light/dark theme and vivid/calm chart colours ("calm" was a blue-to-green
  ramp). Choices are remembered in the browser and applied before first paint.

## 0.3.0 - 2026-12-10

### Added
- Adjustable category weights: drag the handles between categories; the top 10 and the table re-rank live. The
  address bar keeps the weights (`#/?w=...`), so a link can be shared; a "Copy link" button helps.
- Collapsible info box with a workflow infographic that marks which step is AI and which is plain code.
- Company descriptions written by the research agent from public sources (stored per run).
- Tooltips on every bar segment: finding, short rationale, and the weight's effect when custom weights are on.
- Favicon and a social preview image (Open Graph / Twitter card) for shared links.
- `CHANGELOG.md`.

### Changed
- Companies with equal scores now share a rank (1, 2, 2, 4) instead of an arbitrary order by name.
- Facts from the agent are validated against the rubric: unknown or duplicate metrics are dropped, NaN/Infinity rejected.
- Failure reasons shown on the site no longer include raw provider/SDK error text.
- Search budget per company raised from 6 to 8.
- Workflow actions bumped to versions that run on Node 24 (enforced by a test); README rewritten.

### Fixed
- Identity check no longer fails on agent commentary appended to the website URL (e.g. `https://x.ai (not verified ...)`).
- Interloom website confirmed.

## 0.2.0 - 0.2.16 - 2026-12-03 to 2026-12-09

- New React dashboard (Vite, TypeScript, Tailwind) fed by a `data.json` exported from SQLite; the Jinja/Plotly site is gone.
- Top-10 stacked bar chart as the centrepiece; missing categories shown as dotted placeholders (display only).
- `site.yml`: redeploy the dashboard from the stored database without running the agent (no key, no cost).
- Identity check based on the search results; "searched but found nothing" for count metrics becomes an estimated 0.
- Six categories (dropped revenue and public perception), rubric `2026.12-draft-2`, minimum 5 of 6 categories to be ranked.

## 0.1.0 - 2026-12-02

- First release: weekly GitHub Action, Claude research agent with web search, scoring in code from a versioned rubric,
  append-only SQLite history persisted on the `data` branch, static dashboard on GitHub Pages, budget guard.

import { label } from "../lib/chart";
import type { Data } from "../lib/types";

export function Methodology({ data }: { data: Data }) {
  return (
    <article className="card max-w-3xl space-y-4 p-6 leading-relaxed text-slate-300">
      <a href="#/" className="text-sm text-slate-400 hover:text-white">← Ranking</a>
      <h1 className="text-2xl font-bold text-white">Methodology</h1>
      <p>Once a week an AI research agent searches the web for each company on a fixed list of German AI and robotics startups and structures what it finds. <b>Scores are computed by code, not by the AI</b>, from fixed thresholds (rubric {data.run?.rubric_version ?? "n/a"}).</p>
      <p>Categories (0–10 each, equal weight, maximum {data.max_total}): {data.categories.map(label).join(", ")}.</p>
      <ul className="list-disc space-y-1 pl-5">
        <li><b>Reported</b>: backed by a source link that the search actually returned.</li>
        <li><b>Estimated</b>: the agent's educated guess with a stated rationale and confidence; shown hatched. For count metrics (investors, product releases, news outlets) "searched and found nothing" becomes an estimated 0.</li>
        <li><b>No data</b>: if a category could not be determined, the total is rescaled using the mean of the known categories. The chart shows this part with a dashed outline, filled with the company's average, so bar height equals the ranking score.</li>
        <li><b>Custom weights:</b> on the ranking page you can change the category weights by dragging the handles between categories. This only re-weights the stored category scores in your browser (score = Σ weight × category points × {data.categories.length}); the stored data and the weekly ranking always use equal weights. If a category without data is weighted above its equal share, the score contains more guesswork; that is marked with ⚠.</li>
        <li>Companies need at least {data.min_categories} of {data.categories.length} categories to be ranked.</li>
      </ul>
      <p className="text-sm text-slate-400">The ranking compares only the listed companies. Automated research can be wrong or outdated. This is a showcase project, not investment advice. Code: <a className="underline" href="https://github.com/mrnh/ai-startup-monitoring">github.com/mrnh/ai-startup-monitoring</a> (MIT).</p>
    </article>
  );
}

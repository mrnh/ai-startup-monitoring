import type { Data } from "../lib/types";
import { WorkflowGraphic } from "./WorkflowGraphic";

export function InfoBox({ data }: { data: Data }) {
  const tracked = data.ranked.length + data.insufficient.length + data.not_ok.length;
  const n = data.categories.length;
  return (
    <details open className="card group p-5 sm:p-6">
      <summary className="flex cursor-pointer list-none items-center justify-between gap-3 text-lg font-semibold">
        <span>What is this?</span>
        <span className="text-xs font-normal text-slate-400 group-open:hidden">show</span>
        <span className="hidden text-xs font-normal text-slate-400 group-open:inline">hide</span>
      </summary>
      <p className="mt-3 max-w-3xl leading-relaxed text-slate-300">
        A weekly, fully automated ranking of {tracked} German AI and robotics startups founded in 2022 or later.
      </p>
      <WorkflowGraphic categories={n} maxTotal={data.max_total} />
      <div className="mt-5 flex flex-wrap items-center gap-x-5 gap-y-2 rounded-xl bg-white/5 px-4 py-3 text-xs text-slate-300">
        <b className="text-white">How to read the bars</b>
        <span className="inline-flex items-center gap-2"><span className="h-3 w-5 rounded-sm bg-slate-400" />reported, with a source</span>
        <span className="inline-flex items-center gap-2"><span className="h-3 w-5 rounded-sm bg-slate-400 seg-hatch" />the agent's estimate</span>
        <span className="inline-flex items-center gap-2"><span className="h-3 w-5 rounded-sm border border-dashed border-slate-400" />no reliable information: the company's average stands in</span>
        <span className="text-slate-400">· ranked from {data.min_categories} of {n} categories</span>
      </div>
      <p className="mt-4 max-w-3xl text-sm leading-relaxed text-slate-400">
        <b className="text-slate-200">Try it:</b> hover a bar for the reasoning behind a score, click a name for the sources, or drag the handles between the weights to rank by what matters to you.
        Automated research can be wrong or outdated; this is a showcase project, not investment advice.{" "}
        <a className="underline hover:text-white" href="#/methodology">Full methodology</a>
      </p>
    </details>
  );
}

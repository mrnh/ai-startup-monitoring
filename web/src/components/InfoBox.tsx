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
        An AI research agent searches the public web for each company; fixed rules then turn what it finds into scores.
      </p>
      <WorkflowGraphic />
      <ol className="mt-4 grid gap-4 text-sm text-slate-300 sm:grid-cols-3">
        <li className="rounded-xl bg-white/5 p-4">
          <b className="block text-white">1 · Research</b>
          The agent looks up funding, headcount, investors, founders' track record, product releases and press coverage, and keeps a source link for every finding.
        </li>
        <li className="rounded-xl bg-white/5 p-4">
          <b className="block text-white">2 · Scoring</b>
          Plain code, not the AI, maps each finding to 0–10 points per category using fixed thresholds. The {n} category scores add up to at most {data.max_total}.
        </li>
        <li className="rounded-xl bg-white/5 p-4">
          <b className="block text-white">3 · Honest labels</b>
          Solid = reported with a source. Hatched = the agent's estimate. Dotted = no reliable information, so the company's average stands in. At least {data.min_categories} of {n} categories are needed to be ranked.
        </li>
      </ol>
      <p className="mt-4 max-w-3xl text-sm leading-relaxed text-slate-400">
        <b className="text-slate-200">Try it:</b> hover a bar for the reasoning behind a score, click a name for the sources, or drag the handles between the weights to rank by what matters to you.
        Automated research can be wrong or outdated; this is a showcase project, not investment advice.{" "}
        <a className="underline hover:text-white" href="#/methodology">Full methodology</a>
      </p>
    </details>
  );
}

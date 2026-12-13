import { COLORS, label } from "../lib/chart";

export function Legend({ categories }: { categories: string[] }) {
  return (
    <div className="space-y-3 text-sm text-slate-300">
      <div className="flex flex-wrap gap-x-4 gap-y-2">
        {categories.map((c) => (
          <span key={c} className="inline-flex items-center gap-2">
            <span className="h-3 w-3 rounded-sm" style={{ background: COLORS[c] }} />{label(c)}
          </span>
        ))}
      </div>
      <div className="flex flex-wrap gap-x-5 gap-y-2 text-xs text-slate-400">
        <span className="inline-flex items-center gap-2"><span className="h-3 w-5 rounded-sm bg-slate-400" />Reported (solid)</span>
        <span className="inline-flex items-center gap-2"><span className="h-3 w-5 rounded-sm bg-slate-400 seg-hatch" />Estimated by the agent (hatched)</span>
        <span className="inline-flex items-center gap-2"><span className="h-3 w-5 rounded-sm border border-dashed border-slate-400" />No data: filled with the company's average (dashed outline)</span>
      </div>
    </div>
  );
}

import { useState } from "react";
import { COLORS, axisMax, label, segments, topTen } from "../lib/chart";
import type { Ranked } from "../lib/types";
import { Legend } from "./Legend";

export function Bar({ item, max, animate = true }: { item: Ranked; max: number; animate?: boolean }) {
  return (
    <div className={`relative flex h-8 ${animate ? "bar" : ""}`} style={{ width: `${(item.rescaled_total / max) * 100}%` }}>
      {segments(item.cells).map((s) => {
        const color = COLORS[s.category];
        const style = { width: `${(s.width / item.rescaled_total) * 100}%`,
          ...(s.kind === "imputed" ? { border: `1.5px dotted ${color}`, background: `${color}22` } : { background: color }) };
        return (
          <div key={s.category} style={style} className={`h-full first:rounded-l-md last:rounded-r-md ${s.kind === "estimated" ? "seg-hatch" : ""}`}
            title={`${label(s.category)}: ${s.width.toFixed(1)} pts (${s.kind === "imputed" ? "no data — company average" : s.kind})`} />
        );
      })}
    </div>
  );
}

export function TopChart({ ranked, categories, maxTotal }: { ranked: Ranked[]; categories: string[]; maxTotal: number }) {
  const [hover, setHover] = useState<string | null>(null);
  const top = topTen(ranked);
  if (!top.length) return <p className="text-slate-400">No ranked companies yet.</p>;
  const max = axisMax(top);
  return (
    <section className="card p-5 sm:p-7">
      <div className="space-y-2.5">
        {top.map((item, i) => (
          <a key={item.slug} href={`#/company/${item.slug}`} onMouseEnter={() => setHover(item.slug)} onMouseLeave={() => setHover(null)}
            className={`grid grid-cols-[1.5rem_1fr_3.2rem] sm:grid-cols-[2rem_12rem_1fr_3.6rem] items-center gap-2 sm:gap-3 rounded-lg px-2 py-1 no-underline transition-colors ${hover === item.slug ? "bg-white/5" : ""}`}>
            <span className="text-slate-500 tabular-nums text-sm">{i + 1}</span>
            <span className="truncate font-medium">{item.name}</span>
            <div className="order-4 col-span-3 sm:order-3 sm:col-span-1">
              <Bar item={item} max={max} />
            </div>
            <span className="order-3 text-right font-semibold tabular-nums sm:order-4">{item.rescaled_total.toFixed(1)}</span>
          </a>
        ))}
      </div>
      <div className="mt-1 hidden grid-cols-[2rem_12rem_1fr_3.6rem] gap-3 px-2 text-xs text-slate-500 sm:grid">
        <span /><span />
        <div className="flex justify-between"><span>0</span><span>{max / 2}</span><span>{max} pts</span></div>
        <span />
      </div>
      <div className="mt-6 border-t border-white/10 pt-5"><Legend categories={categories} /></div>
    </section>
  );
}

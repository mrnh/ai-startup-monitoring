import { useState } from "react";
import type { MouseEvent } from "react";
import { COLORS, axisMax, briefReason, formatInput, label, segments, topTen, type Segment } from "../lib/chart";
import type { Cell, Ranked } from "../lib/types";
import { Legend } from "./Legend";
import { WeightBar } from "./WeightBar";
import { isDefault, moveBoundary, type Weights } from "../lib/weights";

interface Tip { x: number; y: number; seg: Segment; name: string; cell: Cell | undefined }

const KIND_TEXT: Record<Segment["kind"], string> = {
  reported: "Reported", estimated: "Estimated by the agent", imputed: "Placeholder",
};

export function Bar({ item, max, animate = true, weights }: { item: Ranked; max: number; animate?: boolean; weights?: Weights }) {
  const [tip, setTip] = useState<Tip | null>(null);
  const move = (e: MouseEvent, seg: Segment) => setTip({ x: e.clientX, y: e.clientY, seg, name: item.name, cell: item.cells.find((c) => c.category === seg.category) });
  const segs = segments(item.cells, weights);
  const total = segs.reduce((t, x) => t + x.width, 0);
  const custom = !!weights && !isDefault(weights);
  return (
    <>
    <div className={`relative flex h-8 ${animate ? "bar" : ""}`} style={{ width: `${(total / max) * 100}%` }} onMouseLeave={() => setTip(null)}>
      {segs.map((s) => {
        const color = COLORS[s.category];
        const style = { width: `${total > 0 ? (s.width / total) * 100 : 0}%`,
          ...(s.kind === "imputed" ? { border: `1.5px dotted ${color}`, background: `color-mix(in srgb, ${color} 14%, transparent)` } : { background: color, boxShadow: "inset 0 0 0 1px var(--edge)" }) };
        return (
          <div key={s.category} style={style} onMouseEnter={(e) => move(e, s)} onMouseMove={(e) => move(e, s)}
            className={`h-full first:rounded-l-md last:rounded-r-md ${s.kind === "estimated" ? "seg-hatch" : ""}`} />
        );
      })}
    </div>
    {tip && (
        <div role="tooltip" className="pointer-events-none fixed z-50 w-max max-w-[22rem] rounded-xl border border-white/10 bg-(--tooltip-bg) px-3 py-2 text-sm shadow-[0_12px_32px_var(--shadow-color)] backdrop-blur"
          style={{ left: Math.min(tip.x + 14, window.innerWidth - 360), top: tip.y + 16 }}>
          <div className="flex items-center gap-2 font-medium">
            <span className="h-2.5 w-2.5 rounded-sm" style={{ background: COLORS[tip.seg.category] }} />{label(tip.seg.category)}
          </div>
          <div className="mt-0.5 tabular-nums"><span className="text-lg font-semibold">{tip.seg.points.toFixed(1)}</span><span className="text-slate-400"> / 10 pts</span></div>
          {custom && weights && (
            <div className="text-xs text-indigo-300">Weight {Math.round(weights[tip.seg.category] * 100)}% → adds {tip.seg.width.toFixed(1)} to the score</div>
          )}
          <div className="text-xs text-slate-400">
            {tip.seg.kind === "imputed"
              ? `The agent could not find reliable information about ${tip.name} in this category. This value is a placeholder that equals the average score across its other categories.`
              : `${tip.name} · ${KIND_TEXT[tip.seg.kind]}`}
          </div>
          {tip.seg.kind !== "imputed" && formatInput(tip.cell?.value, tip.cell?.unit) && (
            <div className="mt-1.5 text-xs text-slate-300">Finding: <span className="tabular-nums">{formatInput(tip.cell?.value, tip.cell?.unit)}</span></div>
          )}
          {briefReason(tip.cell?.rationale) && (
            <p className="mt-1 border-t border-white/10 pt-1.5 text-xs leading-snug text-slate-300">{briefReason(tip.cell?.rationale)}</p>
          )}
        </div>
      )}
    </>
  );
}

export function TopChart({ ranked, categories, weights, onWeights }:
  { ranked: Ranked[]; categories: string[]; weights: Weights; onWeights: (w: Weights | null) => void }) {
  const [hover, setHover] = useState<string | null>(null);
  const top = topTen(ranked);
  if (!top.length) return <p className="text-slate-400">No ranked companies yet.</p>;
  const max = axisMax(top);
  const custom = !isDefault(weights);
  return (
    <section className="card p-5 sm:p-7">
      <div className="space-y-2.5">
        {top.map((item, i) => (
          <div key={item.slug} onMouseEnter={() => setHover(item.slug)} onMouseLeave={() => setHover(null)}
            className={`grid grid-cols-[1.5rem_1fr_3.2rem] sm:grid-cols-[2rem_12rem_1fr_3.6rem] items-center gap-2 sm:gap-3 rounded-lg px-2 py-1 transition-colors ${hover === item.slug ? "bg-white/5" : ""}`}>
            <span className="text-slate-500 tabular-nums text-sm">{i + 1}</span>
            <a href={`#/company/${item.slug}`} className="truncate font-medium no-underline hover:text-indigo-300 hover:underline">{item.name}</a>
            <div className="order-4 col-span-3 sm:order-3 sm:col-span-1">
              <Bar item={item} max={max} weights={weights} />
            </div>
            <span className="order-3 text-right font-semibold tabular-nums sm:order-4">{item.rescaled_total.toFixed(1)}
              {custom && item.cells.some((c) => c.imputed && weights[c.category] > 1 / categories.length + 0.005) && (
                <span className="ml-0.5 text-amber-300" title="A placeholder value (no data) counts more than usual in this score">⚠</span>)}</span>
          </div>
        ))}
      </div>
      <div className="mt-1 hidden grid-cols-[2rem_12rem_1fr_3.6rem] gap-3 px-2 text-xs text-slate-500 sm:grid">
        <span /><span />
        <div className="flex justify-between"><span>0</span><span>{max / 2}</span><span>{max} pts</span></div>
        <span />
      </div>
      <div className="mt-6 border-t border-white/10 pt-5">
        <WeightBar categories={categories} weights={weights} custom={custom}
          onMove={(l, r, v) => onWeights(moveBoundary(weights, l, r, v))} onReset={() => onWeights(null)} />
      </div>
      <div className="mt-5 border-t border-white/10 pt-5"><Legend categories={categories} /></div>
    </section>
  );
}

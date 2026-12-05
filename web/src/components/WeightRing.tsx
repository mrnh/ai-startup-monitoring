import { useRef } from "react";
import type { KeyboardEvent, PointerEvent } from "react";
import { COLORS, label } from "../lib/chart";
import type { Weights } from "../lib/weights";

interface Props {
  categories: string[]; weights: Weights; custom: boolean;
  onMove: (left: string, right: string, newLeftWeight: number) => void; onReset: () => void;
}

const C = 100, R = 72, W = 30, TAU = Math.PI * 2;
const point = (frac: number, r = R) => ({ x: C + r * Math.sin(frac * TAU), y: C - r * Math.cos(frac * TAU) });

function arc(from: number, to: number): string {
  const end = Math.min(to, from + 0.9999);
  const a = point(from), b = point(end);
  return `M ${a.x} ${a.y} A ${R} ${R} 0 ${end - from > 0.5 ? 1 : 0} 1 ${b.x} ${b.y}`;
}

/** Ring version of the 100% control: drag the handle between two neighbouring categories (or use the
 *  arrow keys); the one before it gains what the one after it loses, all others stay put. */
export function WeightRing({ categories, weights, custom, onMove, onReset }: Props) {
  const svgRef = useRef<SVGSVGElement>(null);
  const drag = useRef<{ index: number; startFrac: number; startLeft: number } | null>(null);
  const pct = (c: string) => Math.round(weights[c] * 100);

  const fracAt = (e: PointerEvent<SVGElement>): number | null => {
    const r = svgRef.current?.getBoundingClientRect();
    if (!r) return null;
    const dx = e.clientX - (r.left + r.width / 2), dy = e.clientY - (r.top + r.height / 2);
    return ((Math.atan2(dx, -dy) / TAU) + 1) % 1;
  };
  const down = (e: PointerEvent<SVGElement>, index: number) => {
    e.currentTarget.setPointerCapture(e.pointerId);
    const f = fracAt(e);
    if (f !== null) drag.current = { index, startFrac: f, startLeft: weights[categories[index]] };
  };
  const move = (e: PointerEvent<SVGElement>) => {
    const d = drag.current, f = fracAt(e);
    if (!d || f === null) return;
    let delta = f - d.startFrac;                 // take the short way round
    if (delta > 0.5) delta -= 1;
    if (delta < -0.5) delta += 1;
    onMove(categories[d.index], categories[d.index + 1], d.startLeft + delta);
  };
  const up = () => { drag.current = null; };
  const key = (e: KeyboardEvent<SVGElement>, index: number) => {
    const step = e.shiftKey ? 0.05 : 0.01, l = categories[index], r = categories[index + 1];
    if (e.key === "ArrowRight" || e.key === "ArrowUp") { e.preventDefault(); onMove(l, r, weights[l] + step); }
    if (e.key === "ArrowLeft" || e.key === "ArrowDown") { e.preventDefault(); onMove(l, r, weights[l] - step); }
  };

  let acc = 0;
  const spans = categories.map((c) => { const from = acc; acc += weights[c]; return { c, from, to: acc }; });
  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-sm font-semibold">Category weights <span className="font-normal text-slate-400">· 100% in total</span></h3>
        <div className="flex items-center gap-2 text-xs">
          {custom
            ? <><span className="rounded bg-indigo-500/20 px-2 py-0.5 text-indigo-200">Custom weights</span>
                <button onClick={onReset} className="rounded border border-white/15 px-2 py-0.5 text-slate-200 hover:bg-white/10">Reset to equal</button></>
            : <span className="text-slate-400">Equal weights (official ranking) · drag a handle on the ring to shift weight between neighbours</span>}
        </div>
      </div>
      <div className="flex flex-wrap items-center justify-center gap-x-10 gap-y-4">
        <svg ref={svgRef} viewBox="0 0 200 200" className="h-60 w-60 select-none" style={{ touchAction: "none" }}>
          {spans.map(({ c, from, to }) => to - from > 0.0005 && (
            <path key={c} d={arc(from, to)} fill="none" stroke={COLORS[c]} strokeWidth={W} />
          ))}
          {spans.map(({ c, from, to }) => to - from >= 0.06 && (
            <text key={c} x={point((from + to) / 2).x} y={point((from + to) / 2).y} textAnchor="middle" dominantBaseline="central"
              className="fill-[#0b0d14] text-[9px] font-bold tabular-nums" pointerEvents="none">{pct(c)}%</text>
          ))}
          <text x={C} y={C - 4} textAnchor="middle" className="fill-slate-100 text-[17px] font-bold">100%</text>
          <text x={C} y={C + 12} textAnchor="middle" className="fill-slate-400 text-[8px]">weights</text>
          {spans.slice(0, -1).map(({ c, to }, i) => {
            const p = point(to), next = categories[i + 1];
            return (
              <circle key={c} cx={p.x} cy={p.y} r={7} role="slider" tabIndex={0}
                aria-label={`Boundary between ${label(c)} and ${label(next)}`} aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct(c)}
                aria-valuetext={`${label(c)} ${pct(c)}%, ${label(next)} ${pct(next)}%`}
                onPointerDown={(e) => down(e, i)} onPointerMove={move} onPointerUp={up} onPointerCancel={up} onKeyDown={(e) => key(e, i)}
                className="cursor-grab fill-white stroke-black/50 outline-none hover:fill-indigo-100 focus-visible:stroke-indigo-400 focus-visible:stroke-[3] active:cursor-grabbing"
                strokeWidth={1.5} />
            );
          })}
        </svg>
        <ul className="grid gap-x-8 gap-y-1.5 text-sm text-slate-300">
          {categories.map((c) => (
            <li key={c} className="flex items-center gap-2">
              <span className="h-3 w-3 rounded-sm" style={{ background: COLORS[c] }} />
              <span className="min-w-[10rem]">{label(c)}</span>
              <span className="tabular-nums font-semibold">{pct(c)}%</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

import { useRef, useState } from "react";
import type { KeyboardEvent, PointerEvent } from "react";
import { COLORS, INK, label } from "../lib/chart";
import type { Weights } from "../lib/weights";

interface Props {
  categories: string[]; weights: Weights; custom: boolean;
  onMove: (left: string, right: string, newLeftWeight: number) => void; onReset: () => void;
}

/** A 100% bar. Drag the handle between two neighbouring categories (or use the arrow keys):
 *  the left one gains what the right one loses, all other weights stay put. */
export function WeightBar({ categories, weights, custom, onMove, onReset }: Props) {
  const barRef = useRef<HTMLDivElement>(null);
  const [copied, setCopied] = useState(false);
  const copy = () => navigator.clipboard?.writeText(window.location.href).then(() => { setCopied(true); setTimeout(() => setCopied(false), 1500); });
  const drag = useRef<{ index: number; startX: number; startLeft: number } | null>(null);

  const down = (e: PointerEvent<HTMLDivElement>, index: number) => {
    e.currentTarget.setPointerCapture(e.pointerId);
    drag.current = { index, startX: e.clientX, startLeft: weights[categories[index]] };
  };
  const move = (e: PointerEvent<HTMLDivElement>) => {
    const d = drag.current, width = barRef.current?.getBoundingClientRect().width;
    if (d && width) onMove(categories[d.index], categories[d.index + 1], d.startLeft + (e.clientX - d.startX) / width);
  };
  const up = () => { drag.current = null; };
  const key = (e: KeyboardEvent<HTMLDivElement>, index: number) => {
    const step = e.shiftKey ? 0.05 : 0.01;
    const l = categories[index], r = categories[index + 1];
    if (e.key === "ArrowRight") { e.preventDefault(); onMove(l, r, weights[l] + step); }
    if (e.key === "ArrowLeft") { e.preventDefault(); onMove(l, r, weights[l] - step); }
  };

  let cumulative = 0;
  return (
    <div>
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-sm font-semibold">Category weights <span className="font-normal text-slate-400">· 100% in total</span></h3>
        <div className="flex items-center gap-2 text-xs">
          {custom
            ? <><span className="rounded bg-indigo-500/20 px-2 py-0.5 text-indigo-200">Custom weights</span>
                <button onClick={copy} className="rounded border border-white/15 px-2 py-0.5 text-slate-200 hover:bg-white/10">{copied ? "Link copied" : "Copy link"}</button>
                <button onClick={onReset} className="rounded border border-white/15 px-2 py-0.5 text-slate-200 hover:bg-white/10">Reset to equal</button></>
            : <span className="text-slate-400">Equal weights (official ranking) · drag a handle between two categories to shift weight</span>}
        </div>
      </div>
      <div ref={barRef} className="relative">
        <div className="flex h-14 select-none overflow-hidden rounded-lg">
          {categories.map((c) => (
            <div key={c} style={{ width: `${weights[c] * 100}%`, background: COLORS[c], color: INK[c], boxShadow: "inset 0 0 0 1px var(--edge)" }}
              className="flex min-w-0 flex-col items-center justify-center border-r border-black/30 last:border-r-0">
              <span className="text-sm font-bold tabular-nums">{Math.round(weights[c] * 100)}%</span>
              <span className="hidden max-w-full truncate px-1 text-[10px] font-medium opacity-80 sm:block">{label(c)}</span>
            </div>
          ))}
        </div>
        {categories.slice(0, -1).map((c, i) => {
          cumulative += weights[c];
          const next = categories[i + 1];
          return (
            <div key={c} role="slider" tabIndex={0} aria-label={`Boundary between ${label(c)} and ${label(next)}`}
              aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(weights[c] * 100)}
              aria-valuetext={`${label(c)} ${Math.round(weights[c] * 100)}%, ${label(next)} ${Math.round(weights[next] * 100)}%`}
              onPointerDown={(e) => down(e, i)} onPointerMove={move} onPointerUp={up} onPointerCancel={up} onKeyDown={(e) => key(e, i)}
              style={{ left: `${cumulative * 100}%`, touchAction: "none" }}
              className="group absolute top-0 flex h-14 w-5 -translate-x-1/2 cursor-ew-resize items-center justify-center outline-none">
              <span className="h-8 w-1.5 rounded-full bg-white/90 shadow ring-1 ring-black/40 transition-transform group-hover:scale-y-110 group-focus-visible:ring-2 group-focus-visible:ring-white" />
            </div>
          );
        })}
      </div>
    </div>
  );
}

import { useRef } from "react";
import type { KeyboardEvent, PointerEvent } from "react";
import { COLORS, label } from "../lib/chart";
import type { Weights } from "../lib/weights";

interface Props {
  categories: string[]; weights: Weights; custom: boolean;
  onChange: (category: string, value: number) => void; onReset: () => void;
}

/** A 100% bar: drag a segment sideways (or use the arrow keys) to change its weight; the others rebalance. */
export function WeightBar({ categories, weights, custom, onChange, onReset }: Props) {
  const barRef = useRef<HTMLDivElement>(null);
  const drag = useRef<{ category: string; startX: number; startWeight: number } | null>(null);

  const down = (e: PointerEvent<HTMLDivElement>, category: string) => {
    e.currentTarget.setPointerCapture(e.pointerId);
    drag.current = { category, startX: e.clientX, startWeight: weights[category] };
  };
  const move = (e: PointerEvent<HTMLDivElement>) => {
    const d = drag.current, width = barRef.current?.getBoundingClientRect().width;
    if (d && width) onChange(d.category, d.startWeight + (e.clientX - d.startX) / width);
  };
  const up = () => { drag.current = null; };
  const key = (e: KeyboardEvent<HTMLDivElement>, category: string) => {
    const step = e.shiftKey ? 0.05 : 0.01;
    if (e.key === "ArrowRight" || e.key === "ArrowUp") { e.preventDefault(); onChange(category, weights[category] + step); }
    if (e.key === "ArrowLeft" || e.key === "ArrowDown") { e.preventDefault(); onChange(category, weights[category] - step); }
  };

  return (
    <div>
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-sm font-semibold">Category weights <span className="font-normal text-slate-400">· 100% in total</span></h3>
        <div className="flex items-center gap-2 text-xs">
          {custom
            ? <><span className="rounded bg-indigo-500/20 px-2 py-0.5 text-indigo-200">Custom weights</span>
                <button onClick={onReset} className="rounded border border-white/15 px-2 py-0.5 text-slate-200 hover:bg-white/10">Reset to equal</button></>
            : <span className="text-slate-400">Equal weights (official ranking) · drag a segment sideways to change it</span>}
        </div>
      </div>
      <div ref={barRef} className="flex h-14 select-none overflow-hidden rounded-lg">
        {categories.map((c) => {
          const pct = Math.round(weights[c] * 100);
          return (
            <div key={c} role="slider" tabIndex={0} aria-label={`Weight of ${label(c)}`} aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct}
              onPointerDown={(e) => down(e, c)} onPointerMove={move} onPointerUp={up} onPointerCancel={up} onKeyDown={(e) => key(e, c)}
              style={{ width: `${weights[c] * 100}%`, background: COLORS[c], touchAction: "none" }}
              className="relative flex min-w-0 cursor-ew-resize flex-col items-center justify-center border-r border-black/30 text-[#0b0d14] outline-none last:border-r-0 focus-visible:ring-2 focus-visible:ring-white focus-visible:ring-inset">
              <span className="text-sm font-bold tabular-nums">{pct}%</span>
              <span className="hidden max-w-full truncate px-1 text-[10px] font-medium opacity-80 sm:block">{label(c)}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

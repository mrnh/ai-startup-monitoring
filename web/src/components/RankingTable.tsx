import { useMemo, useState } from "react";
import { label } from "../lib/chart";
import type { Ranked } from "../lib/types";

type Key = "rank" | "name" | "rescaled_total" | "coverage";

export function RankingTable({ ranked, categories, custom = false }: { ranked: Ranked[]; categories: string[]; custom?: boolean }) {
  const [key, setKey] = useState<Key>("rank");
  const [asc, setAsc] = useState(true);
  const [q, setQ] = useState("");
  const rows = useMemo(() => {
    const f = ranked.filter((r) => r.name.toLowerCase().includes(q.toLowerCase()));
    const dir = asc ? 1 : -1;
    return [...f].sort((a, b) => {
      const x = a[key] ?? 0, y = b[key] ?? 0;
      return (typeof x === "string" ? x.localeCompare(String(y)) : Number(x) - Number(y)) * dir;
    });
  }, [ranked, key, asc, q]);
  const th = (k: Key, text: string) => (
    <th className="cursor-pointer select-none px-3 py-2 text-left font-medium hover:text-white" onClick={() => { if (k === key) setAsc(!asc); else { setKey(k); setAsc(k === "rank" || k === "name"); } }}>
      {text}{key === k ? (asc ? " ▲" : " ▼") : ""}
    </th>
  );
  return (
    <details className="card group overflow-hidden">
      <summary className="flex cursor-pointer list-none items-center justify-between gap-3 p-4 [&::-webkit-details-marker]:hidden">
        <h2 className="text-lg font-semibold">All ranked companies ({ranked.length}){custom && <span className="ml-2 rounded bg-indigo-500/20 px-2 py-0.5 text-xs font-normal text-indigo-200">custom weights</span>}</h2>
        <span aria-hidden className="text-2xl leading-none text-slate-300 transition-transform -rotate-90 group-open:rotate-0">▾</span>
      </summary>
      <div className="flex justify-end px-4 pb-3">
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Filter by name…" aria-label="Filter by name"
          className="w-44 rounded-lg border border-white/10 bg-black/30 px-3 py-1.5 text-sm outline-none focus:border-indigo-400" />
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-white/5 text-slate-400"><tr>
            {th("rank", "#")}{th("name", "Company")}{th("rescaled_total", "Score")}{th("coverage", "Coverage")}
            {categories.map((c) => <th key={c} className="px-3 py-2 text-left font-medium">{label(c)}</th>)}
          </tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.slug} className="border-t border-white/5 hover:bg-white/5">
                <td className="px-3 py-2 tabular-nums text-slate-400">{r.rank}</td>
                <td className="px-3 py-2 font-medium"><a href={`#/company/${r.slug}`}>{r.name}</a></td>
                <td className="px-3 py-2 tabular-nums">{r.rescaled_total.toFixed(1)}{r.coverage < 1 && <span className="ml-1 text-xs text-amber-300" title="Rescaled: not all categories had data">*</span>}</td>
                <td className="px-3 py-2 tabular-nums">{Math.round(r.coverage * 100)}%</td>
                {r.cells.map((c) => (
                  <td key={c.category} className={`px-3 py-2 tabular-nums ${c.imputed ? "text-slate-500 italic" : c.state === "estimated" ? "text-amber-200" : ""}`}
                    title={c.imputed ? "Placeholder: no reliable information found; equals the average of the other categories" : c.state}>
                    {c.imputed ? `~${c.points.toFixed(1)}` : c.score}{c.state === "estimated" ? "ᵉ" : ""}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="p-4 text-xs text-slate-500">* rescaled · ᵉ estimated by the agent · ~ filled with the company's average, no data.</p>
    </details>
  );
}

import { COLORS, label, safeUrl } from "../lib/chart";
import type { Data, Ranked } from "../lib/types";
import { Bar } from "./TopChart";

export function CompanyPage({ data, slug }: { data: Data; slug: string }) {
  const item: Ranked | undefined = [...data.ranked, ...data.insufficient].find((r) => r.slug === slug);
  if (!item) return <p className="text-slate-400">Company not found. <a className="underline" href="#/">Back to the ranking</a></p>;
  const facts = data.facts[slug] ?? [];
  const history = data.history[item.name] ?? [];
  const ranked = item.rank !== null && data.ranked.includes(item);
  return (
    <article className="space-y-6">
      <a href="#/" className="text-sm text-slate-400 hover:text-white">← Ranking</a>
      <header>
        <h1 className="text-3xl font-bold">{item.name}</h1>
        <p className="text-slate-400">{item.sector} · {item.hq} · {safeUrl(item.website) && <a className="underline" rel="noopener noreferrer" href={safeUrl(item.website)!}>{item.website}</a>}</p>
        <p className="mt-2 text-xl">{ranked ? <>Rank <b>{item.rank}</b> · <b>{item.rescaled_total.toFixed(1)}</b> / {data.max_total}</> : "Not ranked: insufficient data"} <span className="text-sm text-slate-400">· coverage {Math.round(item.coverage * 100)}%</span></p>
      </header>
      {item.rescaled_total > 0 && <div className="card p-5"><Bar item={item} max={Math.max(item.rescaled_total, 1)} /></div>}
      <section className="card divide-y divide-white/5">
        {item.cells.map((c) => (
          <div key={c.category} className="flex items-center gap-3 px-4 py-2.5">
            <span className="h-3 w-3 rounded-sm" style={{ background: COLORS[c.category] }} />
            <span className="flex-1">{label(c.category)}</span>
            <span className="tabular-nums">{c.imputed ? <span className="text-slate-500">~{c.points.toFixed(1)} (no data)</span> : <>{c.score}<span className="text-slate-400"> /10 · {c.state}</span></>}</span>
          </div>
        ))}
      </section>
      {item.description && (
        <section className="card px-5 py-4">
          <h2 className="mb-1 text-lg font-semibold">About</h2>
          <p className="leading-relaxed text-slate-300">{item.description}</p>
          <p className="mt-2 text-xs text-slate-500">Summarised by the research agent from public sources; may be incomplete.</p>
        </section>
      )}
      <section>
        <h2 className="mb-2 text-lg font-semibold">Facts and sources</h2>
        <div className="space-y-2">
          {facts.map((f, i) => (
            <div key={i} className="card px-4 py-3 text-sm">
              <div className="flex flex-wrap items-baseline gap-x-3"><b>{label(f.key)}</b>
                <span>{f.state === "missing" ? "—" : `${f.value ?? ""} ${f.unit ?? ""}`}</span>
                <span className={`rounded px-1.5 text-xs ${f.state === "reported" ? "bg-emerald-500/20 text-emerald-300" : f.state === "estimated" ? "bg-amber-500/20 text-amber-200" : "bg-slate-500/20 text-slate-400"}`}>{f.state}{f.confidence ? ` · ${f.confidence} confidence` : ""}</span></div>
              {f.rationale && <p className="mt-1 text-slate-400">{f.rationale}</p>}
              {f.source_urls.map((u) => { const s = safeUrl(u); return s && <a key={u} className="mt-1 block truncate text-indigo-300 underline" rel="noopener noreferrer" target="_blank" href={s}>{s}</a>; })}
            </div>
          ))}
        </div>
      </section>
      {history.length >= 2 && <p className="text-sm text-slate-400">History: {history.map(([d, v]) => `${d.slice(0, 10)}: ${v.toFixed(1)}`).join(" → ")}</p>}
    </article>
  );
}

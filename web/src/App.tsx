import { useEffect, useRef, useState } from "react";
import { DisplayToggles } from "./components/DisplayToggles";
import { InfoBox } from "./components/InfoBox";
import { CompanyPage } from "./components/CompanyPage";
import { Methodology } from "./components/Methodology";
import { RankingTable } from "./components/RankingTable";
import { TopChart } from "./components/TopChart";
import type { Data } from "./lib/types";
import { decodeWeights, encodeWeights, equalWeights, isDefault, reweight, type Weights } from "./lib/weights";
import { formatRunTime } from "./lib/time";

function useHash() {
  const [h, setH] = useState(location.hash || "#/");
  useEffect(() => { const f = () => { setH(location.hash || "#/"); window.scrollTo(0, 0); }; addEventListener("hashchange", f); return () => removeEventListener("hashchange", f); }, []);
  return h;
}

export function App() {
  const [data, setData] = useState<Data | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const hash = useHash();
  const [custom, setCustom] = useState<Weights | null>(null);
  const [ready, setReady] = useState(false);
  const loaded = useRef(false);
  useEffect(() => {  // weights from a shared link: #/?w=20,10,...
    if (!data || loaded.current) return;
    loaded.current = true;
    const w = new URLSearchParams(location.hash.split("?")[1] ?? "").get("w");
    const decoded = w ? decodeWeights(w, data.categories) : null;
    if (decoded && !isDefault(decoded)) setCustom(decoded);
    setReady(true);
  }, [data]);
  useEffect(() => {  // keep the address bar in sync, so the link can be shared
    if (!data || !ready || /^#\/(company|methodology)/.test(hash)) return;
    const wanted = custom && !isDefault(custom) ? `#/?w=${encodeWeights(custom, data.categories)}` : "#/";
    if (location.hash !== wanted && (custom || location.hash.includes("w="))) history.replaceState(null, "", wanted);
  }, [custom, hash, data, ready]);
  useEffect(() => { fetch("./data.json").then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.json(); }).then(setData).catch((e) => setErr(String(e))); }, []);
  if (err) return <p className="p-8 text-red-300">Could not load data ({err}).</p>;
  if (!data) return <p className="p-8 text-slate-400">Loading…</p>;
  const weights = custom ?? equalWeights(data.categories);
  const view = custom ? reweight(data.ranked, custom) : data.ranked;
  const ageDays = data.run ? (Date.now() - Date.parse(data.run.started_at.replace(" ", "T") + "Z")) / 864e5 : null;
  const company = hash.match(/^#\/company\/(.+)$/)?.[1];
  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <a href="#/" className="no-underline"><h1 className="bg-gradient-to-r from-white to-indigo-300 bg-clip-text text-3xl font-extrabold tracking-tight text-transparent sm:text-4xl">Top German AI &amp; Robotics Startups</h1></a>
          <p className="mt-1 text-slate-400">Showcase: how to build agentic AI that researches, scores and labels its own uncertainty</p>
        </div>
        <nav className="text-sm text-slate-400"><a className="hover:text-white" href="#/methodology">Methodology</a></nav>
      </header>
      {ageDays !== null && ageDays > 10 && <p className="rounded-lg border border-amber-400/30 bg-amber-400/10 px-4 py-2 text-sm text-amber-200">Data is {Math.floor(ageDays)} days old — the weekly run may have failed.</p>}
      {!data.run && <p className="card p-6 text-slate-300">No research run has completed yet.</p>}
      {company ? <CompanyPage data={data} slug={decodeURIComponent(company)} />
        : hash === "#/methodology" ? <Methodology data={data} />
        : data.run && <>
          <InfoBox data={data} />
          <TopChart ranked={view} categories={data.categories} weights={weights} onWeights={setCustom} />
          <RankingTable ranked={view} categories={data.categories} custom={!!custom} />
          {data.insufficient.length > 0 && <section className="card p-4 text-sm text-slate-300"><h2 className="mb-2 font-semibold">Insufficient data (not ranked)</h2>{data.insufficient.map((i) => <a key={i.slug} className="mr-4 underline" href={`#/company/${i.slug}`}>{i.name}</a>)}</section>}
          {data.not_ok.length > 0 && <section className="card p-4 text-sm text-slate-400"><h2 className="mb-2 font-semibold text-slate-300">Research failed this run</h2><ul>{data.not_ok.map((n) => <li key={n.slug}>{n.name}: {n.reason ?? n.status}</li>)}</ul></section>}
        </>}
      <footer className="space-y-4 border-t border-white/10 pt-5 text-xs text-slate-500">
        <DisplayToggles />
        <div>v{data.version}{data.run && <> · latest run {formatRunTime(data.run.started_at)} · rubric {data.run.rubric_version} · cost €{data.run.cost_eur?.toFixed(2)}</>} · Not investment advice · compares only the listed companies</div>
      </footer>
    </div>
  );
}

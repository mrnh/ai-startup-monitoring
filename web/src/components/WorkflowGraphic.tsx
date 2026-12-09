import type { ReactNode } from "react";

const icon = (children: ReactNode) => (
  <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{children}</svg>
);

const steps = (n: number, max: number): { title: string; text: string; by: "auto" | "ai" | "code"; icon: ReactNode }[] => [
  { title: "Weekly trigger", text: "A scheduled GitHub Action starts the run", by: "auto",
    icon: icon(<><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>) },
  { title: "Research", text: "An AI agent searches the web for funding, headcount, investors, founders, releases and press, and cites a source for every finding", by: "ai",
    icon: icon(<><circle cx="11" cy="11" r="6.5" /><path d="m20 20-4.2-4.2" /></>) },
  { title: "Scoring", text: `Fixed thresholds turn findings into 0–10 points in each of ${n} categories (max ${max} in total)`, by: "code",
    icon: icon(<><path d="M4 7h10M18 7h2M4 17h2M10 17h10M4 12h4M12 12h8" /><circle cx="16" cy="7" r="2" /><circle cx="8" cy="17" r="2" /><circle cx="10" cy="12" r="2" /></>) },
  { title: "History", text: "Every run is added to a database, so nothing is overwritten", by: "code",
    icon: icon(<><ellipse cx="12" cy="6" rx="7" ry="3" /><path d="M5 6v6c0 1.7 3.1 3 7 3s7-1.3 7-3V6M5 12v6c0 1.7 3.1 3 7 3s7-1.3 7-3v-6" /></>) },
  { title: "This page", text: "A static site is rebuilt from the latest data", by: "code",
    icon: icon(<><rect x="4" y="12" width="4" height="8" rx="1" /><rect x="10" y="5" width="4" height="15" rx="1" /><rect x="16" y="9" width="4" height="11" rx="1" /></>) },
];

const BADGE = {
  auto: ["Automatic", "bg-slate-500/20 text-slate-300"],
  ai: ["AI", "bg-indigo-500/25 text-indigo-200"],
  code: ["Plain code", "bg-emerald-500/20 text-emerald-300"],
} as const;

/** Small infographic of the weekly pipeline; marks which step uses AI and which is plain code. */
export function WorkflowGraphic({ categories, maxTotal }: { categories: number; maxTotal: number }) {
  return (
    <ol className="mt-5 flex flex-col items-stretch gap-1 sm:flex-row sm:items-start sm:gap-0" aria-label="Weekly workflow">
      {steps(categories, maxTotal).map((s, i) => {
        const [badge, cls] = BADGE[s.by];
        return (
          <li key={s.title} className="flex flex-1 flex-col items-center gap-1 sm:flex-row sm:items-start">
            <div className="flex w-full flex-1 flex-row items-center gap-3 text-left sm:flex-col sm:gap-2 sm:text-center">
              <span className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl border ${s.by === "ai" ? "border-indigo-400/60 bg-indigo-500/15 text-indigo-200" : "border-white/15 bg-white/5 text-slate-200"}`}>{s.icon}</span>
              <div className="min-w-0 sm:px-2">
                <div className="flex items-center gap-2 sm:justify-center">
                  <b className="text-sm text-white">{s.title}</b>
                  <span className={`rounded px-1.5 py-px text-[10px] font-medium ${cls}`}>{badge}</span>
                </div>
                <p className="mt-0.5 text-xs leading-snug text-slate-400">{s.text}</p>
              </div>
            </div>
            {i < 4 && (
              <span className="rotate-90 text-slate-600 sm:mt-3.5 sm:rotate-0" aria-hidden="true">
                <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="m9 6 6 6-6 6" /></svg>
              </span>
            )}
          </li>
        );
      })}
    </ol>
  );
}

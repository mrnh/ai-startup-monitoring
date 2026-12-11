import { useEffect, useState } from "react";
import { KEYS, applyPrefs, readPalette, readTheme, writePref, type Palette, type Theme } from "../lib/prefs";

function Segmented<T extends string>({ label, value, options, onChange }:
  { label: string; value: T; options: { id: T; text: string }[]; onChange: (v: T) => void }) {
  return (
    <div className="flex items-center gap-2">
      <span className="text-slate-400">{label}</span>
      <div role="group" aria-label={label} className="flex overflow-hidden rounded-lg border border-white/15">
        {options.map((o) => (
          <button key={o.id} type="button" aria-pressed={value === o.id} onClick={() => onChange(o.id)}
            className={`px-3 py-1 transition-colors ${value === o.id ? "bg-white/15 font-semibold text-white" : "text-slate-300 hover:bg-white/10"}`}>
            {o.text}
          </button>
        ))}
      </div>
    </div>
  );
}

/** Two display toggles for the page footer: light/dark theme and vivid/calm chart colours (remembered per browser). */
export function DisplayToggles() {
  const [theme, setTheme] = useState<Theme>(readTheme);
  const [palette, setPalette] = useState<Palette>(readPalette);
  useEffect(() => applyPrefs(theme, palette), [theme, palette]);
  return (
    <div className="flex flex-wrap items-center gap-x-8 gap-y-3 text-xs">
      <Segmented label="Theme" value={theme} options={[{ id: "dark", text: "Dark" }, { id: "light", text: "Light" }]}
        onChange={(v) => { setTheme(v); writePref(KEYS.theme, v); }} />
      <Segmented label="Chart colours" value={palette} options={[{ id: "vivid", text: "Vivid" }, { id: "calm", text: "Calm" }]}
        onChange={(v) => { setPalette(v); writePref(KEYS.palette, v); }} />
    </div>
  );
}

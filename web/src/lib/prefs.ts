export type Theme = "dark" | "light";
export type Palette = "vivid" | "calm";

type Store = Pick<Storage, "getItem" | "setItem">;

const THEMES: readonly Theme[] = ["dark", "light"];
const PALETTES: readonly Palette[] = ["vivid", "calm"];
export const KEYS = { theme: "sm-theme", palette: "sm-palette" } as const;

function store(): Store | null {
  try { return window.localStorage; } catch { return null; }  // blocked storage (private mode, cookies off)
}

/** A stored preference, or the fallback if it is missing, unknown or storage is unavailable. */
export function readPref<T extends string>(key: string, allowed: readonly T[], fallback: T, s: Store | null = store()): T {
  try {
    const v = s?.getItem(key) as T | null | undefined;
    return v && allowed.includes(v) ? v : fallback;
  } catch { return fallback; }
}

export function writePref(key: string, value: string, s: Store | null = store()): void {
  try { s?.setItem(key, value); } catch { /* not persisted; the choice still applies for this visit */ }
}

export const readTheme = () => readPref<Theme>(KEYS.theme, THEMES, "dark");
export const readPalette = () => readPref<Palette>(KEYS.palette, PALETTES, "vivid");

export function applyPrefs(theme: Theme, palette: Palette): void {
  const root = document.documentElement;
  root.dataset.theme = theme;
  root.dataset.palette = palette;
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", theme === "light" ? "#f6f7fb" : "#0b0d14");
}

import type { Cell, Ranked } from "./types";

export type Kind = "reported" | "estimated" | "imputed";
export interface Segment { category: string; start: number; width: number; kind: Kind }

/** Stack the category points of one company into consecutive segments (in score points). */
export function segments(cells: Cell[]): Segment[] {
  let start = 0;
  return cells.map((c) => {
    const kind: Kind = c.imputed ? "imputed" : c.state === "estimated" ? "estimated" : "reported";
    const seg = { category: c.category, start, width: c.points, kind };
    start += c.points;
    return seg;
  });
}

export function topTen(ranked: Ranked[]): Ranked[] {
  return [...ranked].sort((a, b) => b.rescaled_total - a.rescaled_total || a.name.localeCompare(b.name)).slice(0, 10);
}

/** Axis maximum: the best total rounded up to a multiple of 10 (at least 10). */
export function axisMax(items: Ranked[]): number {
  const best = Math.max(0, ...items.map((i) => i.rescaled_total));
  return Math.max(10, Math.ceil(best / 10) * 10);
}

export function label(category: string): string {
  const s = category.replace(/_/g, " ");
  return s.charAt(0).toUpperCase() + s.slice(1);
}

export function safeUrl(u: string): string | null {
  try { const p = new URL(u); return p.protocol === "http:" || p.protocol === "https:" ? p.href : null; }
  catch { return null; }
}

export const COLORS: Record<string, string> = {
  funding_valuation: "#6366f1", headcount_growth: "#22d3ee", investor_quality: "#a78bfa",
  team_track_record: "#f472b6", product_momentum: "#34d399", news_presence: "#fbbf24",
};

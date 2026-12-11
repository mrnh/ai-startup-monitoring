import type { Cell, Ranked } from "./types";

export type Kind = "reported" | "estimated" | "imputed";
export interface Segment { category: string; start: number; width: number; points: number; kind: Kind }

/** Stack the category contributions of one company into consecutive segments (in score points).
 *  With weights, a segment's width is its weighted contribution; `points` stays the raw category score. */
export function segments(cells: Cell[], weights?: Record<string, number>): Segment[] {
  let start = 0;
  return cells.map((c) => {
    const kind: Kind = c.imputed ? "imputed" : c.state === "estimated" ? "estimated" : "reported";
    const width = weights ? (weights[c.category] ?? 0) * cells.length * c.points : c.points;
    const seg = { category: c.category, start, width, points: c.points, kind };
    start += width;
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

/** Text colour that stays readable on top of a category colour (see index.css). */
export const INK: Record<string, string> = Object.fromEntries(
  ["funding_valuation", "headcount_growth", "investor_quality", "team_track_record", "product_momentum", "news_presence"]
    .map((c) => [c, `var(--ink-${c})`]),
);

/** Category colours as CSS variables, so the palette can be switched (see index.css). */
export const COLORS: Record<string, string> = Object.fromEntries(
  ["funding_valuation", "headcount_growth", "investor_quality", "team_track_record", "product_momentum", "news_presence"]
    .map((c) => [c, `var(--cat-${c})`]),
);

/** First two sentences of the agent's rationale, capped at ~240 characters (cut at a word boundary). */
export function briefReason(text: string | null | undefined, maxLen = 240): string {
  if (!text) return "";
  const sentences = text.trim().split(/(?<=[.!?])\s+/).slice(0, 2).join(" ");
  if (sentences.length <= maxLen) return sentences;
  return sentences.slice(0, maxLen).replace(/\s+\S*$/, "") + "…";
}

/** "402.0" + "EUR_m" -> "402 EUR m" */
export function formatInput(value: string | null | undefined, unit: string | null | undefined): string {
  if (value === null || value === undefined || value === "") return "";
  const n = Number(value);
  const v = Number.isFinite(n) ? String(Math.round(n * 100) / 100) : value;
  return `${v} ${(unit ?? "").replace(/_/g, " ")}`.trim();
}

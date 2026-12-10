import type { Cell, Ranked } from "./types";

/** Category weights as fractions that add up to 1. */
export type Weights = Record<string, number>;

export function equalWeights(categories: string[]): Weights {
  return Object.fromEntries(categories.map((c) => [c, 1 / categories.length]));
}

export function isDefault(weights: Weights): boolean {
  const values = Object.values(weights);
  return values.every((v) => Math.abs(v - 1 / values.length) < 1e-6);
}

/** Move the boundary between two neighbouring categories: one gains what the other loses, all others stay. */
export function moveBoundary(weights: Weights, left: string, right: string, newLeft: number): Weights {
  const pair = weights[left] + weights[right];
  const l = Math.min(pair, Math.max(0, newLeft));
  return { ...weights, [left]: l, [right]: pair - l };
}

/** Score on the same 0..(10 × categories) scale as the stored ranking: equal weights give the stored score. */
export function weightedTotal(cells: Cell[], weights: Weights): number {
  return cells.reduce((s, c) => s + (weights[c.category] ?? 0) * cells.length * c.points, 0);
}

/** Re-score, re-sort and re-rank companies with custom weights (display only). Equal scores share a rank. */
export function reweight(ranked: Ranked[], weights: Weights): Ranked[] {
  const sorted = ranked
    .map((r) => ({ ...r, rescaled_total: weightedTotal(r.cells, weights) }))
    .sort((a, b) => b.rescaled_total - a.rescaled_total || a.name.localeCompare(b.name));
  const out: Ranked[] = [];
  sorted.forEach((r, i) => {
    const tied = i > 0 && Math.abs(r.rescaled_total - sorted[i - 1].rescaled_total) < 1e-6;
    out.push({ ...r, rank: tied ? out[i - 1].rank : i + 1 });
  });
  return out;
}

/** Integer percentages (largest-remainder rounding, always summing to 100) as "20,10,..." in category order. */
export function encodeWeights(weights: Weights, categories: string[]): string {
  const raw = categories.map((c) => weights[c] * 100);
  const floors = raw.map(Math.floor);
  let missing = 100 - floors.reduce((s, v) => s + v, 0);
  const order = raw.map((v, i) => [v - floors[i], i] as const).sort((a, b) => b[0] - a[0]);
  for (const [, i] of order) { if (missing <= 0) break; floors[i] += 1; missing -= 1; }
  return floors.join(",");
}

/** Inverse of encodeWeights; null unless it is exactly one non-negative integer per category adding up to 100. */
export function decodeWeights(text: string, categories: string[]): Weights | null {
  const parts = text.split(",");
  if (parts.length !== categories.length || !parts.every((p) => /^\d{1,3}$/.test(p))) return null;
  const nums = parts.map(Number);
  if (nums.reduce((s, v) => s + v, 0) !== 100) return null;
  return Object.fromEntries(categories.map((c, i) => [c, nums[i] / 100]));
}

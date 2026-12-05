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

/** Re-score, re-sort and re-rank companies with custom weights (display only). */
export function reweight(ranked: Ranked[], weights: Weights): Ranked[] {
  return ranked
    .map((r) => ({ ...r, rescaled_total: weightedTotal(r.cells, weights) }))
    .sort((a, b) => b.rescaled_total - a.rescaled_total || a.name.localeCompare(b.name))
    .map((r, i) => ({ ...r, rank: i + 1 }));
}

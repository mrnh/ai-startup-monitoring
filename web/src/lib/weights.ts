import type { Cell, Ranked } from "./types";

/** Category weights as fractions that add up to 1. */
export type Weights = Record<string, number>;

const EPS = 1e-9;

export function equalWeights(categories: string[]): Weights {
  return Object.fromEntries(categories.map((c) => [c, 1 / categories.length]));
}

export function isDefault(weights: Weights): boolean {
  const values = Object.values(weights);
  return values.every((v) => Math.abs(v - 1 / values.length) < 1e-6);
}

/** Set one weight; the others are scaled proportionally so everything still adds up to 1. */
export function setWeight(weights: Weights, category: string, value: number): Weights {
  const v = Math.min(1, Math.max(0, value));
  const others = Object.keys(weights).filter((c) => c !== category);
  const otherSum = others.reduce((s, c) => s + weights[c], 0);
  const remaining = 1 - v;
  const next: Weights = { [category]: v };
  for (const c of others) {
    next[c] = otherSum < EPS ? (others.length ? remaining / others.length : 0) : (weights[c] / otherSum) * remaining;
  }
  return Object.fromEntries(Object.keys(weights).map((c) => [c, next[c]]));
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

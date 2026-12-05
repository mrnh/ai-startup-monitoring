import { describe, expect, it } from "vitest";
import { equalWeights, isDefault, reweight, setWeight, weightedTotal } from "./weights";
import { segments } from "./chart";
import type { Cell, Ranked } from "./types";

const CATS = ["a", "b", "c", "d"];
const sum = (w: Record<string, number>) => Object.values(w).reduce((s, v) => s + v, 0);
const cells = (pts: number[]): Cell[] => pts.map((p, i) => ({ category: CATS[i], score: p, state: "reported", imputed: false, points: p }));
const co = (name: string, pts: number[]): Ranked =>
  ({ slug: name, name, website: "", hq: "", sector: "", rank: 0, total: 0, rescaled_total: 0, coverage: 1, cells: cells(pts) });

describe("setWeight", () => {
  it("keeps the sum at 1 and scales the others proportionally", () => {
    const w = setWeight({ a: 0.4, b: 0.3, c: 0.2, d: 0.1 }, "a", 0.7);
    expect(sum(w)).toBeCloseTo(1);
    expect(w.a).toBeCloseTo(0.7);
    expect(w.b / w.c).toBeCloseTo(1.5);
    expect(w.c / w.d).toBeCloseTo(2);
  });
  it("clamps to 0..1; 100% drives the others to 0", () => {
    const w = setWeight(equalWeights(CATS), "a", 5);
    expect(w.a).toBe(1);
    expect(w.b).toBeCloseTo(0);
    expect(sum(setWeight(equalWeights(CATS), "a", -1))).toBeCloseTo(1);
  });
  it("spreads equally when all others were 0", () => {
    const w = setWeight({ a: 1, b: 0, c: 0, d: 0 }, "a", 0.4);
    expect(w.b).toBeCloseTo(0.2);
    expect(sum(w)).toBeCloseTo(1);
  });
});
describe("weightedTotal / reweight", () => {
  it("equal weights reproduce the plain sum", () => {
    expect(weightedTotal(cells([8, 4, 6, 2]), equalWeights(CATS))).toBeCloseTo(20);
  });
  it("re-sorts and re-ranks with custom weights", () => {
    const x = co("x", [10, 0, 0, 0]);
    const y = co("y", [0, 8, 8, 8]);
    expect(reweight([x, y], equalWeights(CATS)).map((r) => r.name)).toEqual(["y", "x"]);
    const heavyA = setWeight(equalWeights(CATS), "a", 0.97);
    const out = reweight([x, y], heavyA);
    expect(out.map((r) => [r.name, r.rank])).toEqual([["x", 1], ["y", 2]]);
  });
  it("isDefault detects equal weights", () => {
    expect(isDefault(equalWeights(CATS))).toBe(true);
    expect(isDefault(setWeight(equalWeights(CATS), "a", 0.5))).toBe(false);
  });
});
describe("segments with weights", () => {
  it("scales widths by weight and keeps raw points", () => {
    const w = setWeight(equalWeights(CATS), "a", 0.7);
    const s = segments(cells([10, 10, 10, 10]), w);
    expect(s[0].width).toBeCloseTo(28);
    expect(s[0].points).toBe(10);
    expect(s.reduce((t, x) => t + x.width, 0)).toBeCloseTo(40);
  });
});

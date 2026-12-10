import { describe, expect, it } from "vitest";
import { decodeWeights, encodeWeights, equalWeights, isDefault, moveBoundary, reweight, weightedTotal } from "./weights";
import { segments } from "./chart";
import type { Cell, Ranked } from "./types";

const CATS = ["a", "b", "c", "d"];
const sum = (w: Record<string, number>) => Object.values(w).reduce((s, v) => s + v, 0);
const cells = (pts: number[]): Cell[] => pts.map((p, i) => ({ category: CATS[i], score: p, state: "reported", imputed: false, points: p }));
const co = (name: string, pts: number[]): Ranked =>
  ({ slug: name, name, website: "", hq: "", sector: "", rank: 0, total: 0, rescaled_total: 0, coverage: 1, cells: cells(pts) });

describe("moveBoundary", () => {
  it("only changes the two neighbours and keeps their sum", () => {
    const w = moveBoundary({ a: 0.4, b: 0.3, c: 0.2, d: 0.1 }, "b", "c", 0.4);
    expect(w).toEqual({ a: 0.4, b: 0.4, c: expect.closeTo(0.1), d: 0.1 });
    expect(sum(w)).toBeCloseTo(1);
  });
  it("clamps at 0 and at the pair sum", () => {
    const w = moveBoundary(equalWeights(CATS), "a", "b", 5);
    expect(w.a).toBeCloseTo(0.5);
    expect(w.b).toBeCloseTo(0);
    expect(moveBoundary(equalWeights(CATS), "a", "b", -1).a).toBe(0);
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
    const heavyA = { a: 0.97, b: 0.01, c: 0.01, d: 0.01 };
    const out = reweight([x, y], heavyA);
    expect(out.map((r) => [r.name, r.rank])).toEqual([["x", 1], ["y", 2]]);
  });
  it("isDefault detects equal weights", () => {
    expect(isDefault(equalWeights(CATS))).toBe(true);
    expect(isDefault(moveBoundary(equalWeights(CATS), "a", "b", 0.4))).toBe(false);
  });
});
describe("ties", () => {
  it("equal weighted scores share a rank, the next one skips", () => {
    const out = reweight([co("a", [4, 4, 4, 4]), co("b", [4, 4, 4, 4]), co("c", [1, 1, 1, 1])], equalWeights(CATS));
    expect(out.map((r) => [r.name, r.rank])).toEqual([["a", 1], ["b", 1], ["c", 3]]);
  });
});
describe("segments with weights", () => {
  it("scales widths by weight and keeps raw points", () => {
    const w = { a: 0.7, b: 0.1, c: 0.1, d: 0.1 };
    const s = segments(cells([10, 10, 10, 10]), w);
    expect(s[0].width).toBeCloseTo(28);
    expect(s[0].points).toBe(10);
    expect(s.reduce((t, x) => t + x.width, 0)).toBeCloseTo(40);
  });
});

describe("share link encoding", () => {
  const six = ["a", "b", "c", "d", "e", "f"];
  it("always encodes to percentages that add up to 100", () => {
    const parts = encodeWeights(equalWeights(six), six).split(",").map(Number);
    expect(parts.reduce((s, v) => s + v, 0)).toBe(100);
    expect(Math.max(...parts) - Math.min(...parts)).toBeLessThanOrEqual(1);
  });
  it("round-trips whole percentages", () => {
    const w = { a: 0.4, b: 0.1, c: 0.1, d: 0.1, e: 0.2, f: 0.1 };
    expect(decodeWeights(encodeWeights(w, six), six)).toEqual(w);
  });
  it("rejects malformed input", () => {
    for (const bad of ["", "50,50", "a,b,c,d,e,f", "20,20,20,20,20,21", "-1,21,20,20,20,20", "10,10,10,10,10,1000"]) {
      expect(decodeWeights(bad, six)).toBeNull();
    }
  });
});

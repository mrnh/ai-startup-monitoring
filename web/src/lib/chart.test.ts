import { describe, expect, it } from "vitest";
import { axisMax, briefReason, formatInput, safeUrl, segments, topTen } from "./chart";
import type { Cell, Ranked } from "./types";

const cell = (category: string, points: number, o: Partial<Cell> = {}): Cell =>
  ({ category, score: points, state: "reported", imputed: false, points, ...o });
const item = (name: string, total: number): Ranked =>
  ({ slug: name, name, website: "", hq: "", sector: "", rank: 1, total, rescaled_total: total, coverage: 1, cells: [] });

describe("segments", () => {
  it("stacks consecutively and marks kinds", () => {
    const s = segments([cell("a", 5), cell("b", 3, { state: "estimated" }), cell("c", 4, { imputed: true, score: null, state: "missing" })]);
    expect(s.map((x) => [x.start, x.width, x.kind])).toEqual([[0, 5, "reported"], [5, 3, "estimated"], [8, 4, "imputed"]]);
  });
});
describe("topTen", () => {
  it("sorts by total desc and caps at 10", () => {
    const items = Array.from({ length: 12 }, (_, i) => item(`c${i}`, i));
    const top = topTen(items);
    expect(top).toHaveLength(10);
    expect(top[0].name).toBe("c11");
  });
  it("copes with fewer than 10 and empty", () => {
    expect(topTen([item("a", 1)])).toHaveLength(1);
    expect(topTen([])).toEqual([]);
  });
});
describe("axisMax", () => {
  it("rounds up to a multiple of 10, minimum 10", () => {
    expect(axisMax([item("a", 31.2)])).toBe(40);
    expect(axisMax([])).toBe(10);
  });
});
describe("safeUrl", () => {
  it("allows only http(s)", () => {
    expect(safeUrl("https://a.com/x")).toBe("https://a.com/x");
    expect(safeUrl("javascript:alert(1)")).toBeNull();
    expect(safeUrl("nonsense")).toBeNull();
  });
});
describe("briefReason", () => {
  it("keeps the first two sentences", () => {
    expect(briefReason("One. Two! Three.")).toBe("One. Two!");
  });
  it("truncates long text at a word boundary with an ellipsis", () => {
    const out = briefReason("word ".repeat(100), 50);
    expect(out.length).toBeLessThanOrEqual(51);
    expect(out.endsWith("…")).toBe(true);
  });
  it("handles empty input", () => {
    expect(briefReason(null)).toBe("");
    expect(briefReason("")).toBe("");
  });
});
describe("formatInput", () => {
  it("formats value and unit", () => {
    expect(formatInput("402.0", "EUR_m")).toBe("402 EUR m");
    expect(formatInput(null, "x")).toBe("");
    expect(formatInput("high", null)).toBe("high");
  });
});

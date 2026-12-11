import { describe, expect, it } from "vitest";
import { readPref, writePref } from "./prefs";

const fake = (initial: Record<string, string> = {}) => {
  const data = { ...initial };
  return { data, getItem: (k: string) => data[k] ?? null, setItem: (k: string, v: string) => { data[k] = v; } };
};

describe("prefs", () => {
  it("returns a stored allowed value", () => {
    expect(readPref("k", ["a", "b"] as const, "a", fake({ k: "b" }))).toBe("b");
  });
  it("falls back for missing or unknown values", () => {
    expect(readPref("k", ["a", "b"] as const, "a", fake())).toBe("a");
    expect(readPref("k", ["a", "b"] as const, "a", fake({ k: "<script>" }))).toBe("a");
  });
  it("survives unavailable or throwing storage", () => {
    const broken = { getItem: () => { throw new Error("denied"); }, setItem: () => { throw new Error("denied"); } };
    expect(readPref("k", ["a", "b"] as const, "a", broken)).toBe("a");
    expect(readPref("k", ["a", "b"] as const, "a", null)).toBe("a");
    expect(() => writePref("k", "b", broken)).not.toThrow();
    expect(() => writePref("k", "b", null)).not.toThrow();
  });
  it("writes", () => {
    const s = fake();
    writePref("k", "b", s);
    expect(s.data.k).toBe("b");
  });
});

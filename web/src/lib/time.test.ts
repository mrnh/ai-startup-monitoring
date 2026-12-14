import { describe, expect, it } from "vitest";
import { formatRunTime } from "./time";

describe("formatRunTime", () => {
  it("converts UTC to CET in winter", () => expect(formatRunTime("2026-12-07 17:04:06")).toBe("2026-12-07 18:04 CET"));
  it("uses CEST in summer", () => expect(formatRunTime("2026-07-06 05:17:00")).toBe("2026-07-06 07:17 CEST"));
  it("falls back on garbage", () => expect(formatRunTime("not a date")).toBe("not a date"));
});

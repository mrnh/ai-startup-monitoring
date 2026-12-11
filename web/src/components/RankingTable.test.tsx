import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { RankingTable } from "./RankingTable";

describe("RankingTable", () => {
  it("is a collapsed accordion by default", () => {
    const html = renderToString(<RankingTable ranked={[]} categories={["funding_valuation"]} />);
    expect(html).toContain("<details");
    expect(html).not.toMatch(/<details[^>]*\sopen/);
    expect(html).toContain("All ranked companies");
  });
});

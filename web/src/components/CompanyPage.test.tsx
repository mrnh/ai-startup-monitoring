import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { CompanyPage } from "./CompanyPage";
import type { Data, Ranked } from "../lib/types";

const CATS = ["funding_valuation", "headcount_growth", "investor_quality", "team_track_record", "product_momentum", "news_presence"];
const empty: Ranked = {
  slug: "ghost", name: "Ghost Co", website: "https://ghost.example", hq: "Berlin", sector: "AI", description: null, rank: null,
  total: 0, rescaled_total: 0, coverage: 0,
  cells: CATS.map((category) => ({ category, score: null, state: "missing", imputed: true, points: 0 })),
};
const data = (over: Partial<Data> = {}): Data => ({
  version: "x", run: null, categories: CATS, min_categories: 5, max_total: 60,
  ranked: [], insufficient: [empty], not_ok: [], facts: {}, history: {}, ...over,
});

describe("CompanyPage", () => {
  it("renders a company with zero coverage without crashing", () => {
    const html = renderToString(<CompanyPage data={data()} slug="ghost" />);
    expect(html).toContain("Ghost Co");
    expect(html).toContain("Not ranked");
  });
  it("shows the description only when there is one", () => {
    const withText = data({ insufficient: [{ ...empty, description: "Builds ghosts." }] });
    expect(renderToString(<CompanyPage data={withText} slug="ghost" />)).toContain("Builds ghosts.");
    expect(renderToString(<CompanyPage data={data()} slug="ghost" />)).not.toContain("About");
  });
  it("handles an unknown company", () => {
    expect(renderToString(<CompanyPage data={data()} slug="nobody" />)).toContain("Company not found");
  });
  it("only links http(s) sources", () => {
    const facts = { ghost: [{ category: "news_presence", key: "news_outlets_12m", value: "1", unit: "count", state: "reported" as const,
      source_urls: ["javascript:alert(1)", "https://ok.example/a"], confidence: null, rationale: null }] };
    const html = renderToString(<CompanyPage data={data({ facts })} slug="ghost" />);
    expect(html).toContain("https://ok.example/a");
    expect(html).not.toContain("javascript:");
  });
});

export type State = "reported" | "estimated" | "missing";
export interface Cell { category: string; score: number | null; state: State; imputed: boolean; points: number;
  value?: string | null; unit?: string | null; rationale?: string | null }
export interface Ranked {
  slug: string; name: string; website: string; hq: string; sector: string; description?: string | null; rank: number | null;
  total: number; rescaled_total: number; coverage: number; cells: Cell[];
}
export interface Fact {
  category: string; key: string; value: string | null; unit: string | null; state: State;
  source_urls: string[]; confidence: string | null; rationale: string | null;
}
export interface Data {
  version: string;
  run: { id: number; started_at: string; finished_at: string | null; status: string; cost_eur: number;
         searches: number; rubric_version: string } | null;
  categories: string[]; min_categories: number; max_total: number;
  ranked: Ranked[]; insufficient: Ranked[]; not_ok: { slug: string; name: string; status: string; reason: string | null }[];
  facts: Record<string, Fact[]>; history: Record<string, [string, number][]>;
}

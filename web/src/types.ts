// TypeScript mirror of web/src/contract/player.schema.json + export.schema.json.
// Kept hand-written (small surface) so the contract stays the source of truth.

export type Status = "drafted" | "undrafted";
export type Tier = "Minimal" | "Contributor" | "Starter" | "Star";
export type Maturity = "settled" | "maturing" | "in_progress";

export interface Odds {
  minimal: number;
  contributor: number;
  starter: number;
  star: number;
}

export interface Player {
  player_id: number;
  name: string;
  college: string | null;
  position_raw: string | null;
  position_group: string;
  draft_year: number;
  draft_held: boolean;
  status: Status;
  pick: number | null;
  round: number | null;
  read_score: number;          // [0,1] — the ranking quantity, never a >100 percentile
  read_basis: "read_norm" | "read_minmax";
  apex_v2: number | null;
  apex_v2_lo: number | null;
  apex_v2_hi: number | null;
  odds: Odds | null;
  tier: Tier | null;
  actual_pct: number | null;
  vor: number | null;              // apex_v2 - replacement[group] (Section 6.1)
  replacement: number | null;      // group replacement level
  edge_vs_market: number | null;   // drafted only
  lean_vs_class: number | null;    // undrafted/pre-draft only
  market_ref: number | null;
  career_maturity: Maturity;
  model_version: string;
  data_as_of: string;
}

export interface Meta {
  model_version: string;
  data_as_of: string;
  counts: {
    total: number;
    drafted: number;
    undrafted: number;
    settled: number;
    maturing: number;
    in_progress: number;
    by_year: Record<string, number>;
  };
  coverage_copy: string;
  tiers: { name: Tier; lower: number }[];
  odds_cuts: number[];
  read_bounds: { min: number; max: number };
  notes: Record<string, string>;
}

export interface PlayersResponse {
  meta: Meta;
  players: Player[];
}

export interface ReplacementLevel {
  replacement: number;
  n: number;
  rule: string;
}

export interface Decision {
  replacement: Record<string, ReplacementLevel>;
  market_curve: number[];      // index = pick-1, expected outcome percentile
  analytics_curve: number[];   // market_curve * 100 (expected-value points)
  jimmy_johnson: number[];     // classic chart, index = pick-1
  outcome_sd: number;          // residual SD for market-implied odds
  tier_cuts: number[];         // [0.25, 0.5, 0.8]
  maxpick: number;
  notes: Record<string, string>;
}

export interface Calibration {
  value_isotonic_x: number[];
  value_isotonic_y: number[];
  read_decile_edges: number[];
  decile_outcome_band: Record<string, [number, number] | number[]>;
  odds_cuts: number[];
  tier_cuts: [string, number][];
  fit_on: string;
  n_settled: number;
}

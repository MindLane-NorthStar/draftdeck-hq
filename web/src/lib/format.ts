import type { Tier } from "../types";

// read_score / apex_v2 live in [0,1]. We render them as a 0-100 SCORE (no decimal
// noise) but NEVER label them "percentile" — Spec 3.3 (a read of 1.027 must not
// become "102.7%").
export const score100 = (x: number | null | undefined): string =>
  x == null ? "—" : Math.round(x * 100).toString();

export const pct = (x: number | null | undefined, digits = 0): string =>
  x == null ? "—" : `${(x * 100).toFixed(digits)}%`;

export const signed = (x: number | null | undefined): string =>
  x == null ? "—" : `${x >= 0 ? "+" : "−"}${Math.abs(x * 100).toFixed(0)}`;

// Dark Roast tier scale (warm; no green/red). Star sits on the accent orange, so
// its text is the on-accent dark per the theme tokens.
export const TIER_COLOR: Record<Tier, string> = {
  Star: "#e8853d",
  Starter: "#c4672a",
  Contributor: "#7a6b58",
  Minimal: "#574d44",
};
export const TIER_TEXT: Record<Tier, string> = {
  Star: "#1a1206",
  Starter: "#f2ece3",
  Contributor: "#f2ece3",
  Minimal: "#f2ece3",
};

export const TIER_ORDER: Tier[] = ["Star", "Starter", "Contributor", "Minimal"];

export const MATURITY_LABEL: Record<string, string> = {
  settled: "settled",
  maturing: "maturing",
  in_progress: "in progress",
};

export const ordinal = (n: number | null): string => {
  if (n == null) return "—";
  const s = ["th", "st", "nd", "rd"];
  const v = n % 100;
  return n + (s[(v - 20) % 10] || s[v] || s[0]);
};

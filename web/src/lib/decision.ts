// Client-side Section 6 arithmetic. Mirrors api/decision.py exactly so the
// what-if slider recomputes live, and every number is reproducible by hand.
import type { Player, Odds } from "../types";

// ---- Normal CDF via Abramowitz-Stegun 7.1.26 erf approximation -------------
function erf(x: number): number {
  const s = x < 0 ? -1 : 1;
  const ax = Math.abs(x);
  const t = 1 / (1 + 0.3275911 * ax);
  const y =
    1 -
    ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t + 0.254829592) *
      t *
      Math.exp(-ax * ax);
  return s * y;
}
export const normCdf = (z: number) => 0.5 * (1 + erf(z / Math.SQRT2));

// Market-implied tier odds for expected outcome `mean` with spread `sd`
// (tails folded into the end tiers) — identical to api/decision.market_implied_odds.
export function marketImpliedOdds(mean: number, sd: number, cuts: number[]): Odds {
  const [c1, c2, c3] = cuts;
  const pMin = normCdf((c1 - mean) / sd);
  const pCon = normCdf((c2 - mean) / sd) - pMin;
  const pSta = normCdf((c3 - mean) / sd) - normCdf((c2 - mean) / sd);
  const pStar = 1 - normCdf((c3 - mean) / sd);
  return { minimal: pMin, contributor: pCon, starter: pSta, star: pStar };
}

// market_curve / jimmy_johnson lookup with clamping (index = pick-1)
export const atPick = (curve: number[], pick: number) =>
  curve[Math.max(0, Math.min(curve.length - 1, pick - 1))];

// Positional need as a bounded, SYMMETRIC additive TILT in DraftDeck Grade points
// (0–100 scale), NOT a multiplier (Section 6.2). Neutral need = 0.5 => tilt 0.
//   tilt[g]       = TILT_MAX * 2 * (need[g] - 0.5)   ->  -TILT_MAX .. 0 .. +TILT_MAX
//   need_adjusted = clamp(DraftDeck Grade + tilt, 0, 100)
// Need is added, never multiplied, and moves a grade by at most TILT_MAX points, so
// talent is never annihilated and a real talent gap > TILT_MAX cannot be overridden.
export const TILT_MAX = 12;            // single source of truth — change here only
export const NEED_NEUTRAL = 0.5;

export const tiltPoints = (need: number | undefined): number =>
  TILT_MAX * 2 * ((need ?? NEED_NEUTRAL) - NEED_NEUTRAL);

// returns the need-adjusted grade on the 0–100 scale (null if no grade)
export const needAdjusted = (p: Player, need: Record<string, number>): number | null =>
  p.apex_v2 == null
    ? null
    : Math.min(100, Math.max(0, p.apex_v2 * 100 + tiltPoints(need[p.position_group])));

// is any group tilted off neutral? (drives "re-rank active" + neutral-reset behaviour)
export const anyTilt = (need: Record<string, number>): boolean =>
  Object.values(need).some((v) => Math.abs((v ?? NEED_NEUTRAL) - NEED_NEUTRAL) > 1e-9);

// Trade total for a set of picks against a chart (sum of per-pick values).
export const tradeTotal = (picks: number[], chart: number[]) =>
  picks.reduce((s, p) => s + (atPick(chart, p) || 0), 0);

// Tier breaks: among rows sorted by apex_v2 desc, the K largest consecutive
// drops become tier lines. Returns the set of player_ids that START a new tier
// (i.e., a break occurs ABOVE them) plus the gap that triggered it.
export interface TierBreak { afterId: number; beforeId: number; gap: number; }
export function tierBreaks(rowsSortedByApexDesc: Player[], k: number): TierBreak[] {
  const gaps: TierBreak[] = [];
  for (let i = 0; i < rowsSortedByApexDesc.length - 1; i++) {
    const a = rowsSortedByApexDesc[i].apex_v2;
    const b = rowsSortedByApexDesc[i + 1].apex_v2;
    if (a == null || b == null) continue;
    gaps.push({ afterId: rowsSortedByApexDesc[i].player_id, beforeId: rowsSortedByApexDesc[i + 1].player_id, gap: a - b });
  }
  return gaps.sort((x, y) => y.gap - x.gap).slice(0, k).filter((g) => g.gap > 0);
}

import type { Odds } from "../types";
import { TIER_COLOR, TIER_TEXT } from "../lib/format";

// Calibrated tier-odds bar from p_minimal/p_contributor/p_starter/p_star (sum=1).
// These are the walk-forward isotonic odds that REPLACE v1's leaky bands.
const SEGS: { key: keyof Odds; label: string; tier: keyof typeof TIER_COLOR }[] = [
  { key: "star", label: "Star", tier: "Star" },
  { key: "starter", label: "Starter", tier: "Starter" },
  { key: "contributor", label: "Contributor", tier: "Contributor" },
  { key: "minimal", label: "Minimal", tier: "Minimal" },
];

export function OddsBar({ odds }: { odds: Odds | null }) {
  if (!odds) {
    return <div className="reflbl">No calibrated odds (drafted-only model).</div>;
  }
  return (
    <div>
      <div className="oddsbar" role="img"
        aria-label={"Tier odds: " + SEGS.map((s) => `${s.label} ${Math.round(odds[s.key] * 100)}%`).join(", ")}>
        {SEGS.map((s) => {
          const w = odds[s.key] * 100;
          return (
            <div key={s.key} style={{ width: `${w}%`, background: TIER_COLOR[s.tier], color: TIER_TEXT[s.tier] }}
              title={`${s.label}: ${w.toFixed(1)}%`}>
              {w >= 10 ? `${Math.round(w)}%` : ""}
            </div>
          );
        })}
      </div>
      <div className="odds-legend">
        {SEGS.map((s) => (
          <span className="li" key={s.key}>
            <span className="sw" style={{ background: TIER_COLOR[s.tier] }} />
            {s.label} {Math.round(odds[s.key] * 100)}%
          </span>
        ))}
      </div>
    </div>
  );
}

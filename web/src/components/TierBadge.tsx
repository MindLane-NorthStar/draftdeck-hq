import type { Tier } from "../types";
import { TIER_COLOR, TIER_TEXT } from "../lib/format";

export function TierBadge({ tier }: { tier: Tier | null }) {
  if (!tier) return <span className="tag undr">no grade</span>;
  return (
    <span className="tag" style={{ background: TIER_COLOR[tier], color: TIER_TEXT[tier] }}>
      {tier}
    </span>
  );
}

import type { Player, Decision } from "../types";
import { atPick } from "../lib/decision";
import { score100 } from "../lib/format";

// What-if pick slider (Section 6.6) — HONEST under APEX+ v2.
// DraftDeck Grade and Outcome odds are talent-based (a function of the inherited
// read, NOT the pick) and STAY FIXED — shown on the card above, never recomputed
// here. Dragging the pick moves ONLY: Pick Value = market_curve(pick) and
// Value vs Pick = Grade − Pick Value (steal vs reach), plus the chart marker.
// Every readout is on the SAME 0–100 scale as the board Grade; the arithmetic is
// computed from the displayed values so "Grade − Pick Value = Value vs Pick" is
// exact on screen. No market is blended into the grade/ranking (preserves v2).
export function WhatIfSlider({
  p, decision, pick, onPick,
}: {
  p: Player;
  decision: Decision | null;
  pick: number;
  onPick: (pick: number) => void;
}) {
  if (!decision || p.apex_v2 == null) return null;

  const g100 = +(p.apex_v2 * 100).toFixed(1);                       // fixed Grade (0–100)
  const pv100 = +(atPick(decision.market_curve, pick) * 100).toFixed(1);
  const vvp100 = +(g100 - pv100).toFixed(1);                        // exact from displayed
  const vvpStr = (vvp100 >= 0 ? "+" : "") + vvp100.toFixed(1);
  const atActual = p.pick === pick;

  return (
    <div className="whatif">
      <div className="wf-head">
        <strong>What-if: pick {pick}</strong>
        <span className="pill">Grade &amp; odds fixed · only pick-relative moves</span>
      </div>
      <input type="range" min={1} max={decision.maxpick} value={pick}
        onChange={(e) => onPick(Number(e.target.value))}
        aria-label="Hypothetical draft pick"
        aria-valuetext={`pick ${pick}, Pick Value ${score100(pv100 / 100)} of 100`} />
      <div className="wf-grid">
        <span className="k">DraftDeck Grade (fixed, talent-based)</span>
        <span className="v">{g100.toFixed(1)}/100</span>
        <span className="k">Pick Value @ pick {pick}{atActual ? " (actual)" : ""}</span>
        <span className="v">{pv100.toFixed(1)}/100</span>
        <span className="k">Value vs Pick = Grade − Pick Value</span>
        <span className="v" style={{ color: vvp100 >= 0 ? "var(--good)" : "var(--bad)" }}>{vvpStr}</span>
      </div>
      <p className="reflbl" style={{ marginTop: 8 }}>
        Arithmetic (0–100 scale): Grade {g100.toFixed(1)} − Pick Value {pv100.toFixed(1)} ={" "}
        <strong>{vvpStr}</strong> ({vvp100 >= 0 ? "beat the slot" : "fell short"}). The DraftDeck
        Grade and its Outcome odds above are unchanged — only Pick Value, Value vs Pick, and the
        chart marker move with the slider.
      </p>
    </div>
  );
}

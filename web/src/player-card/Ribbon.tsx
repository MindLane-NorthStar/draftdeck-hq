import type { Player } from "../types";
import { score100, MATURITY_LABEL } from "../lib/format";

// Projection ribbon: the DraftDeck Grade (apex_v2) point estimate with its
// confidence range (apex_v2_lo/hi). Undrafted players have no calibrated grade —
// we keep the honest "—" and label any raw signal explicitly so it can't be
// mistaken for a grade.
export function Ribbon({ p }: { p: Player }) {
  if (p.status !== "drafted" || p.apex_v2 == null) {
    return (
      <div className="ribbon">
        <div className="big">—<span style={{ fontSize: 13, color: "var(--muted)" }}> no DraftDeck Grade</span></div>
        <div className="reflbl">
          No calibrated grade — DraftDeck grades drafted players only (no undrafted outcome data).
          Raw pre-draft signal {score100(p.read_score)} <em>(uncalibrated — not a grade)</em>.
          No odds or confidence range are shown rather than fabricated.
        </div>
      </div>
    );
  }

  const lo = (p.apex_v2_lo ?? p.apex_v2) * 100;
  const hi = (p.apex_v2_hi ?? p.apex_v2) * 100;
  const mid = p.apex_v2 * 100;
  const width = Math.max(0, hi - lo);

  return (
    <div className="ribbon">
      <div className="big">
        {score100(p.apex_v2)}
        <span style={{ fontSize: 13, color: "var(--muted)" }}> / 100 — DraftDeck Grade</span>
      </div>
      <div className="interval-track" aria-hidden="true">
        <div className="axis" />
        <div className="band" style={{ left: `${lo}%`, width: `${width}%` }} />
        <div className="point" style={{ left: `${mid}%` }} />
      </div>
      <div className="ticks"><span>0</span><span>25</span><span>50</span><span>75</span><span>100</span></div>
      <div className="reflbl">
        Confidence range {score100(p.apex_v2_lo)}–{score100(p.apex_v2_hi)} (career {MATURITY_LABEL[p.career_maturity]});
        widens for immature classes and thin positions. Pick Value:{" "}
        {p.market_ref == null ? "—" : score100(p.market_ref)} (reference only).
      </div>
    </div>
  );
}

import { useEffect, useRef, useState, useMemo } from "react";
import type { Player } from "../types";
import { TIER_COLOR, score100 } from "../lib/format";

// Pick -> career-outcome map. Keeps the v1 canvas (fast at 2k+ points) wrapped in
// a React component, and provides a TABULAR FALLBACK (Spec 3.5) that conveys the
// same information without the canvas. x = draft pick, y = realized within-position
// percentile (actual_pct); the selected player is highlighted with their grade (apex_v2).
const MAXPICK = 262;

export function PickOutcomeMap({
  all, selected, whatIfPick = null, marketCurve = null,
}: {
  all: Player[];
  selected: Player;
  whatIfPick?: number | null;
  marketCurve?: number[] | null;
}) {
  const [showTable, setShowTable] = useState(false);
  const canvasRef = useRef<HTMLCanvasElement>(null);

  const cloud = useMemo(
    () => all.filter((p) => p.status === "drafted" && p.pick != null && p.actual_pct != null),
    [all]
  );

  // binned market-reference curve (median market_ref by round-ish bin)
  const refCurve = useMemo(() => {
    const bins = new Map<number, number[]>();
    for (const p of all) {
      if (p.pick == null || p.market_ref == null) continue;
      const b = Math.floor((p.pick - 1) / 16);
      (bins.get(b) ?? bins.set(b, []).get(b)!).push(p.market_ref);
    }
    return [...bins.entries()].sort((a, b) => a[0] - b[0]).map(([b, v]) => ({
      pick: b * 16 + 8,
      val: median(v),
    }));
  }, [all]);

  useEffect(() => {
    const cv = canvasRef.current;
    if (!cv) return;
    const dpr = window.devicePixelRatio || 1;
    const W = cv.clientWidth, H = 240;
    cv.width = W * dpr; cv.height = H * dpr;
    const ctx = cv.getContext("2d")!;
    ctx.scale(dpr, dpr);
    ctx.clearRect(0, 0, W, H);

    const m = { l: 34, r: 10, t: 10, b: 24 };
    const x = (pick: number) => m.l + ((pick - 1) / (MAXPICK - 1)) * (W - m.l - m.r);
    const y = (v: number) => m.t + (1 - v) * (H - m.t - m.b);

    // axes
    ctx.strokeStyle = "rgba(242,236,227,0.20)"; ctx.fillStyle = "#b0a392"; ctx.font = "10px system-ui";
    ctx.beginPath(); ctx.moveTo(m.l, m.t); ctx.lineTo(m.l, H - m.b); ctx.lineTo(W - m.r, H - m.b); ctx.stroke();
    for (const v of [0, 0.25, 0.5, 0.75, 1]) {
      ctx.fillText(String(Math.round(v * 100)), 6, y(v) + 3);
      ctx.strokeStyle = "rgba(242,236,227,0.07)"; ctx.beginPath(); ctx.moveTo(m.l, y(v)); ctx.lineTo(W - m.r, y(v)); ctx.stroke();
    }
    for (const pk of [1, 64, 128, 192, 262]) ctx.fillText(String(pk), x(pk) - 6, H - 8);

    // outcome cloud (dot colour = tier)
    for (const p of cloud) {
      ctx.fillStyle = (TIER_COLOR[p.tier ?? "Minimal"]) + "77";
      ctx.beginPath(); ctx.arc(x(p.pick!), y(p.actual_pct!), 2, 0, Math.PI * 2); ctx.fill();
    }

    // Pick Value baseline curve (dashed)
    if (refCurve.length > 1) {
      ctx.strokeStyle = "rgba(176,163,146,0.75)"; ctx.setLineDash([5, 4]); ctx.lineWidth = 1.5;
      ctx.beginPath();
      refCurve.forEach((d, i) => (i ? ctx.lineTo(x(d.pick), y(d.val)) : ctx.moveTo(x(d.pick), y(d.val))));
      ctx.stroke(); ctx.setLineDash([]);
    }

    // selected player highlight (at the FIXED DraftDeck Grade — never moves)
    if (selected.pick != null) {
      const yy = selected.apex_v2 ?? selected.actual_pct ?? selected.read_score;
      ctx.strokeStyle = "#f2ece3"; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(x(selected.pick), y(yy), 6, 0, Math.PI * 2); ctx.stroke();
      ctx.fillStyle = "#f2ece3"; ctx.fillText(selected.name, Math.min(x(selected.pick) + 8, W - 80), y(yy) - 6);
    }

    // what-if market-reference marker: moves along the Pick Value curve with the
    // slider. Grade dot above stays put — only this slot marker moves (Section 6.6).
    if (whatIfPick != null && marketCurve && marketCurve.length) {
      const pv = marketCurve[Math.max(0, Math.min(marketCurve.length - 1, whatIfPick - 1))];
      const mx = x(whatIfPick), my = y(pv);
      ctx.strokeStyle = "rgba(232,133,61,0.5)"; ctx.setLineDash([3, 3]); ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(mx, m.t); ctx.lineTo(mx, H - m.b); ctx.stroke(); ctx.setLineDash([]);
      ctx.fillStyle = "#e8853d";
      ctx.beginPath(); ctx.arc(mx, my, 5, 0, Math.PI * 2); ctx.fill();
      ctx.fillText(`Pick Value @${whatIfPick}`, Math.min(mx + 7, W - 92), my - 6);
    }
  }, [cloud, refCurve, selected, whatIfPick, marketCurve]);

  const summaryLabel =
    `Pick-to-outcome map: ${cloud.length} drafted careers. ` +
    (selected.pick != null
      ? `${selected.name} at pick ${selected.pick}, DraftDeck Grade ${score100(selected.apex_v2)}.`
      : `${selected.name} has no pick (pre-draft/undrafted).`);

  return (
    <div className="chart-wrap">
      <div className="chart-toolbar">
        <span className="pill">dashed = Pick Value baseline · dot color = tier</span>
        <button aria-pressed={showTable} onClick={() => setShowTable((s) => !s)}>
          {showTable ? "show chart" : "show data table"}
        </button>
      </div>

      {!showTable ? (
        <>
          <canvas ref={canvasRef} role="img" aria-label={summaryLabel} style={{ width: "100%", height: 240 }} />
          <span className="visually-hidden">{summaryLabel} Toggle “show data table” for an accessible equivalent.</span>
        </>
      ) : (
        <FallbackTable cloud={cloud} selected={selected} />
      )}
    </div>
  );
}

function FallbackTable({ cloud, selected }: { cloud: Player[]; selected: Player }) {
  const rows = useMemo(() => {
    const bins: { lo: number; hi: number; vals: number[] }[] = [];
    for (let lo = 1; lo <= MAXPICK; lo += 32) bins.push({ lo, hi: Math.min(lo + 31, MAXPICK), vals: [] });
    for (const p of cloud) {
      const b = bins.find((bb) => p.pick! >= bb.lo && p.pick! <= bb.hi);
      if (b) b.vals.push(p.actual_pct!);
    }
    return bins.map((b) => ({ range: `${b.lo}–${b.hi}`, n: b.vals.length, med: median(b.vals) }));
  }, [cloud]);

  return (
    <table className="fallback-table">
      <caption className="visually-hidden">Median career-so-far by pick range</caption>
      <thead>
        <tr><th>pick range</th><th>n</th><th>median Career So Far</th></tr>
      </thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.range}><td>{r.range}</td><td>{r.n}</td><td>{r.n ? score100(r.med) : "—"}</td></tr>
        ))}
        {selected.pick != null && (
          <tr style={{ fontWeight: 700 }}>
            <td>{selected.name} (pick {selected.pick})</td>
            <td>1</td>
            <td>{score100(selected.apex_v2 ?? selected.actual_pct)}</td>
          </tr>
        )}
      </tbody>
    </table>
  );
}

function median(v: number[]): number {
  if (!v.length) return 0;
  const s = [...v].sort((a, b) => a - b);
  const mid = Math.floor(s.length / 2);
  return s.length % 2 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
}

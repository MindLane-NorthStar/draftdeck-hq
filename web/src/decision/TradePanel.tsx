import { useState, useMemo } from "react";
import type { Decision } from "../types";
import { atPick } from "../lib/decision";

// Trade value (Section 6.3). Two charts: classic Jimmy Johnson + an analytics /
// surplus curve derived from the rebuilt market curve. Shows both totals and the
// delta (picks-in − picks-out), with every per-pick value visible to tie out.
function parsePicks(s: string): number[] {
  return s.split(/[, ]+/).map((x) => parseInt(x, 10)).filter((n) => Number.isFinite(n) && n >= 1);
}

export function TradePanel({ decision }: { decision: Decision | null }) {
  const [outStr, setOutStr] = useState("1, 33");
  const [inStr, setInStr] = useState("5");
  const out = useMemo(() => parsePicks(outStr), [outStr]);
  const inn = useMemo(() => parsePicks(inStr), [inStr]);

  if (!decision) return <div className="panel">Loading charts…</div>;
  const jj = decision.jimmy_johnson, an = decision.analytics_curve;

  const sum = (picks: number[], chart: number[]) => picks.reduce((s, p) => s + atPick(chart, p), 0);
  const jjOut = sum(out, jj), jjIn = sum(inn, jj), jjD = jjIn - jjOut;
  const anOut = sum(out, an), anIn = sum(inn, an), anD = anIn - anOut;

  const verdictClass = (d: number, scale: number) => (Math.abs(d) < scale ? "even" : d > 0 ? "win" : "lose");

  return (
    <div className="panel">
      <h3>Trade value</h3>
      <p className="hint">Enter pick numbers (comma-separated). “out” = picks you send, “in” = picks you receive.</p>
      <div className="trade-grid">
        <div className="trade-col">
          <h4>picks out</h4>
          <input value={outStr} onChange={(e) => setOutStr(e.target.value)} aria-label="Picks sent" />
        </div>
        <div className="trade-col">
          <h4>picks in</h4>
          <input value={inStr} onChange={(e) => setInStr(e.target.value)} aria-label="Picks received" />
        </div>
      </div>

      <table className="trade-table">
        <thead><tr><th>chart</th><th>out</th><th>in</th><th>delta (in−out)</th></tr></thead>
        <tbody>
          <tr>
            <td>Jimmy Johnson</td>
            <td title={out.map((p) => `#${p}=${atPick(jj, p)}`).join("  ")}>{jjOut.toLocaleString()}</td>
            <td title={inn.map((p) => `#${p}=${atPick(jj, p)}`).join("  ")}>{jjIn.toLocaleString()}</td>
            <td style={{ color: jjD >= 0 ? "var(--good)" : "var(--bad)" }}>{jjD >= 0 ? "+" : ""}{jjD.toLocaleString()}</td>
          </tr>
          <tr>
            <td>Analytics (xEV pts)</td>
            <td title={out.map((p) => `#${p}=${atPick(an, p)}`).join("  ")}>{anOut.toFixed(1)}</td>
            <td title={inn.map((p) => `#${p}=${atPick(an, p)}`).join("  ")}>{anIn.toFixed(1)}</td>
            <td style={{ color: anD >= 0 ? "var(--good)" : "var(--bad)" }}>{anD >= 0 ? "+" : ""}{anD.toFixed(1)}</td>
          </tr>
        </tbody>
      </table>

      <div className={"verdict " + verdictClass(jjD, 100)}>
        <strong>Jimmy Johnson:</strong> {jjD > 0 ? "you win" : jjD < 0 ? "you lose" : "even"} by {Math.abs(jjD).toLocaleString()} pts.
        {"  "}<strong>Analytics:</strong> {anD > 0 ? "you win" : anD < 0 ? "you lose" : "even"} by {Math.abs(anD).toFixed(1)} xEV.
        {Math.sign(jjD) !== Math.sign(anD) && jjD !== 0 && anD !== 0 &&
          <div className="hint" style={{ marginTop: 6 }}>The charts disagree — JJ prices top picks higher than their expected on-field surplus.</div>}
      </div>
      <p className="hint" style={{ marginTop: 10 }}>
        Hover any total to see the per-pick values it sums. JJ = published chart; xEV = market_curve×100 (expected within-position value).
      </p>
    </div>
  );
}

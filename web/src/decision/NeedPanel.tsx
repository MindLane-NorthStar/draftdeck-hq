import { TILT_MAX, NEED_NEUTRAL, tiltPoints } from "../lib/decision";

// Positional need weighting (Section 6.2) — a bounded, symmetric ADDITIVE TILT.
// need[g] in [0,1] with NEUTRAL = 0.5. need_adjusted = Grade + tilt, where
// tilt = ±TILT_MAX*2*(need-0.5) points on the 0–100 scale (clamped). Need is added,
// never multiplied; raw Grade and VOR stay visible on the board so it never hides talent.
export function NeedPanel({
  groups, need, onChange,
}: {
  groups: string[];
  need: Record<string, number>;
  onChange: (n: Record<string, number>) => void;
}) {
  const set = (g: string, v: number) => onChange({ ...need, [g]: v });
  const reset = () => onChange(Object.fromEntries(groups.map((g) => [g, NEED_NEUTRAL])));

  return (
    <div className="panel">
      <h3>Positional need (tilt)</h3>
      <p className="hint">
        need-adjusted = <code>DraftDeck Grade + tilt</code>, where{" "}
        <code>tilt = ±{TILT_MAX}×2×(need − 0.5)</code> points on the 0–100 scale, clamped to [0,100].
        {" "}<strong>Neutral = 0.50 → no tilt.</strong> Left = lower priority (−{TILT_MAX}),
        right = high need (+{TILT_MAX}). Added, never multiplied — moves a grade by at most
        {" "}{TILT_MAX} points, so talent is never annihilated.
      </p>

      <div className="need-scale" aria-hidden="true">
        <span>← lower priority (−{TILT_MAX})</span><span>neutral 0.50</span><span>high need (+{TILT_MAX}) →</span>
      </div>

      {groups.map((g) => {
        const v = need[g] ?? NEED_NEUTRAL;
        const t = Math.round(tiltPoints(v));
        return (
          <div className="need-row" key={g}>
            <span>{g}</span>
            <div className="need-slider">
              <input type="range" min={0} max={1} step={0.05} value={v} list="need-ticks"
                onChange={(e) => set(g, Number(e.target.value))}
                aria-label={`Need tilt for ${g}`}
                aria-valuetext={`${v.toFixed(2)} (tilt ${t >= 0 ? "+" : "−"}${Math.abs(t)} pts)`} />
              <span className="need-mid" aria-hidden="true" />
            </div>
            <span className={"gv tilt " + (t > 0 ? "pos-edge" : t < 0 ? "neg-edge" : "neu")}
              title={`need ${v.toFixed(2)} → tilt ${t >= 0 ? "+" : "−"}${Math.abs(t)} pts`}>
              {t > 0 ? `+${t}` : t < 0 ? `−${Math.abs(t)}` : "±0"}
            </span>
          </div>
        );
      })}
      <datalist id="need-ticks"><option value="0.5" /></datalist>

      <div style={{ marginTop: 12 }}>
        <button className="closex" onClick={reset}>reset all to neutral (0.50)</button>
      </div>
    </div>
  );
}

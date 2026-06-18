import type { Player, Meta, Calibration } from "../types";
import { score100, ordinal } from "../lib/format";

// Plain-language audit of how this grade was produced — every quantity traceable
// (Spec 1.5). Explains the grade, how the odds were calibrated, the confidence
// range, and the value-vs-pick reference.
export function WhyThisGrade({ p, meta, calib }: { p: Player; meta: Meta | null; calib: Calibration | null }) {
  const decile = calib ? signalDecile(p.read_score, calib.read_decile_edges) : null;

  return (
    <div className="why">
      {p.status === "drafted" && p.apex_v2 != null ? (
        <>
          <p>
            <strong>Grade.</strong> {p.name}’s DraftDeck Grade is <strong>{score100(p.apex_v2)}/100</strong> — he
            projects to end up better than about {score100(p.apex_v2)}% of {p.position_group}s, adjusted within position
            and draft class.
          </p>
          <p>
            <strong>Odds.</strong> The grade is <em>calibrated walk-forward</em> — each class is graded only on earlier
            classes, so no player ever helps grade himself — turning the projection into the outcome odds shown above.
            {decile != null && <> This profile sits in calibration decile <strong>{ordinal(decile + 1)}</strong> of settled history.</>}
            {" "}Reliability is checked against thousands of real past careers.
          </p>
          <p>
            <strong>Confidence range.</strong> The range {score100(p.apex_v2_lo)}–{score100(p.apex_v2_hi)} reflects a{" "}
            <strong>{p.career_maturity.replace("_", " ")}</strong> career
            {p.career_maturity !== "settled" && " — it is wider because the outcome is not yet fully realized"}.
          </p>
          {p.edge_vs_market != null && (
            <p>
              <strong>Value vs Pick.</strong> The model {p.edge_vs_market >= 0 ? "likes" : "fades"} {p.name} relative to
              his draft slot by {Math.abs(Math.round(p.edge_vs_market * 100))} pts. This is a reference delta only —
              Pick Value is never blended into the grade or the odds.
            </p>
          )}
        </>
      ) : (
        <p>
          <strong>No DraftDeck Grade.</strong> {p.name} is {p.draft_held ? "undrafted (UDFA)" : "a pre-draft prospect"};
          DraftDeck grades drafted players only (no undrafted outcome data), so no grade, odds, or confidence range are
          shown rather than fabricated. The raw pre-draft signal ({score100(p.read_score)}) is{" "}
          <em>uncalibrated — not a grade</em>.
        </p>
      )}

      <p className="prov">
        Provenance: model <code>{p.model_version}</code>, data as of {p.data_as_of}
        {meta && <> · {meta.notes.status}</>}.
      </p>
    </div>
  );
}

function signalDecile(signal: number, edges: number[]): number {
  let d = 0;
  for (const e of edges) { if (signal >= e) d++; else break; }
  return d;
}

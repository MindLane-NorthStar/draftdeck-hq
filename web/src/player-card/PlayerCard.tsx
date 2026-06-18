import { useEffect, useRef, useState } from "react";
import type { Player, Meta, Calibration, Decision } from "../types";
import { Ribbon } from "./Ribbon";
import { OddsBar } from "./OddsBar";
import { WhyThisGrade } from "./WhyThisGrade";
import { WhatIfSlider } from "./WhatIfSlider";
import { PickOutcomeMap } from "../chart/PickOutcomeMap";
import { ordinal, score100, signed } from "../lib/format";

export function PlayerCard({
  player, meta, calib, decision, allPlayers, onClose, inBoard, onToggleBoard,
}: {
  player: Player;
  meta: Meta | null;
  calib: Calibration | null;
  decision: Decision | null;
  allPlayers: Player[];
  onClose: () => void;
  inBoard: boolean;
  onToggleBoard: () => void;
}) {
  const headingRef = useRef<HTMLHeadingElement>(null);
  // What-if hypothetical pick — owned here so the slider AND the chart marker share it.
  const [hypoPick, setHypoPick] = useState<number>(player.pick ?? 32);
  useEffect(() => { setHypoPick(player.pick ?? 32); }, [player.player_id, player.pick]);
  useEffect(() => { headingRef.current?.focus(); }, [player.player_id]);
  useEffect(() => {
    const h = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", h);
    return () => window.removeEventListener("keydown", h);
  }, [onClose]);

  const slot = player.pick != null
    ? `${ordinal(player.round)} round · pick ${player.pick}`
    : player.draft_held ? "undrafted (UDFA)" : "pre-draft prospect";

  return (
    <div className="card" role="region" aria-label={`Player card: ${player.name}`}>
      <div className="pc-head">
        <div>
          <h2 tabIndex={-1} ref={headingRef}>{player.name}</h2>
          <div className="pc-meta">
            {player.position_raw ?? player.position_group} · {player.college ?? "—"} · {player.draft_year} · {slot}
          </div>
        </div>
        <div style={{ display: "flex", gap: 6 }}>
          <button className="closex" onClick={onToggleBoard} aria-pressed={inBoard}>
            {inBoard ? "★ on our board" : "☆ add to board"}
          </button>
          <button className="closex" onClick={onClose} aria-label="Close player card">✕ Esc</button>
        </div>
      </div>

      <div className="section">
        <h3>DraftDeck Grade (expected within-position value)</h3>
        <Ribbon p={player} />
      </div>

      {player.vor != null && (
        <div className="section">
          <h3>Value over replacement (VOR)</h3>
          <p className="vor-line">
            <code>VOR = Grade {score100(player.apex_v2)} − replacement {score100(player.replacement)}</code> ={" "}
            <strong style={{ color: player.vor >= 0 ? "var(--good)" : "var(--bad)" }}>{signed(player.vor)}</strong>
            {" "}pts vs a freely-available {player.position_group} (late Day 3).
            Raw Grade ({score100(player.apex_v2)}) is always shown alongside — VOR never replaces it.
          </p>
        </div>
      )}

      <div className="section">
        <h3>Outcome odds</h3>
        <OddsBar odds={player.odds} />
      </div>

      <div className="section">
        <h3>Why this grade</h3>
        <WhyThisGrade p={player} meta={meta} calib={calib} />
      </div>

      {player.status === "drafted" && (
        <div className="section">
          <h3>What-if pick</h3>
          <WhatIfSlider p={player} decision={decision} pick={hypoPick} onPick={setHypoPick} />
        </div>
      )}

      <div className="section">
        <h3>Pick-to-outcome map</h3>
        <PickOutcomeMap all={allPlayers} selected={player}
          whatIfPick={player.status === "drafted" ? hypoPick : null}
          marketCurve={decision?.market_curve ?? null} />
      </div>
    </div>
  );
}

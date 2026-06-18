import { useMemo } from "react";
import type { Player } from "../types";

// Best-available vs our board (Section 6.4). Our board = your saved ordering
// (localStorage). Compared live to the model's overall rank (by read_score desc).
// Gap (rounds) = (our_rank − model_rank) / 32; a large positive gap means your
// board has him well BELOW where the model does. Largest gaps are flagged.
const PER_ROUND = 32;
const FAR_ROUNDS = 7;   // beyond this, "N rounds" is meaningless — show plain rank

// Gap label: small gaps read as "+1.5 rd"; large gaps (> FAR_ROUNDS) read as a
// plain rank comparison instead (a 43-round gap is not a useful "rounds" number).
function gapLabel(ourRank: number, modelRank: number, gapRounds: number): string {
  if (Math.abs(gapRounds) > FAR_ROUNDS) return `#${ourRank} vs model #${modelRank}`;
  return `${gapRounds >= 0 ? "+" : ""}${gapRounds.toFixed(1)} rd`;
}

export function BigBoardPanel({
  players, ourBoard, setOurBoard, onSelect,
}: {
  players: Player[];
  ourBoard: number[];
  setOurBoard: (b: number[]) => void;
  onSelect: (id: number) => void;
}) {
  // model overall rank by the ranking signal (read_score) desc
  const modelRank = useMemo(() => {
    const ranked = [...players].sort((a, b) => b.read_score - a.read_score || a.player_id - b.player_id);
    const m = new Map<number, number>();
    ranked.forEach((p, i) => m.set(p.player_id, i + 1));
    return m;
  }, [players]);

  const byId = useMemo(() => new Map(players.map((p) => [p.player_id, p])), [players]);

  const rows = ourBoard.map((id, i) => {
    const p = byId.get(id)!;
    const mr = modelRank.get(id) ?? 0;
    const ourRank = i + 1;
    const gapRounds = (ourRank - mr) / PER_ROUND;
    return { p, ourRank, mr, gapRounds };
  });
  const maxGap = Math.max(0, ...rows.map((r) => Math.abs(r.gapRounds)));

  const move = (i: number, d: number) => {
    const j = i + d;
    if (j < 0 || j >= ourBoard.length) return;
    const b = ourBoard.slice();
    [b[i], b[j]] = [b[j], b[i]];
    setOurBoard(b);
  };

  if (!ourBoard.length) {
    return <div className="panel"><h3>Our board</h3>
      <p className="hint">Open a player and click “☆ add to board”. They’ll appear here in your order, compared live to the model’s rank. Biggest divergences are flagged.</p></div>;
  }

  return (
    <div className="panel">
      <h3>Our board vs model</h3>
      <p className="hint">our rank → model rank · gap in rounds = (our − model) / 32. Negative = we have him higher than the model.</p>
      <div className="bb-row" style={{ color: "var(--muted)", fontWeight: 600 }}>
        <span>#</span><span>player</span><span>model</span><span>gap (rd)</span>
      </div>
      {rows.map((r, i) => (
        <div className="bb-row" key={r.p.player_id}>
          <span>{r.ourRank}</span>
          <span>
            <button onClick={() => onSelect(r.p.player_id)} style={{ marginRight: 6 }}>open</button>
            {r.p.name} <span className="sub">{r.p.position_group}</span>
            <span style={{ marginLeft: 6 }}>
              <button onClick={() => move(i, -1)} aria-label="move up">↑</button>
              <button onClick={() => move(i, 1)} aria-label="move down">↓</button>
              <button onClick={() => setOurBoard(ourBoard.filter((x) => x !== r.p.player_id))} aria-label="remove">✕</button>
            </span>
          </span>
          <span>#{r.mr}</span>
          <span className={"gap" + (Math.abs(r.gapRounds) === maxGap && maxGap > 0.5 ? " big" : "")}>
            {gapLabel(r.ourRank, r.mr, r.gapRounds)}
          </span>
        </div>
      ))}
      {maxGap > 0.5 && (
        <p className="hint" style={{ marginTop: 10 }}>
          Largest divergence: {(() => {
            const r = rows.reduce((a, b) => (Math.abs(b.gapRounds) > Math.abs(a.gapRounds) ? b : a));
            if (Math.abs(r.gapRounds) > FAR_ROUNDS) {
              return `your board has ${r.p.name} far ${r.gapRounds > 0 ? "below" : "above"} the model — your #${r.ourRank} vs the model's #${r.mr}.`;
            }
            return `our board has ${r.p.name} ${Math.abs(r.gapRounds).toFixed(1)} round(s) ${r.gapRounds > 0 ? "below" : "above"} the model (our #${r.ourRank} vs model #${r.mr}).`;
          })()}
        </p>
      )}
    </div>
  );
}

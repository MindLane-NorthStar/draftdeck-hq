import { useEffect, useMemo, useState } from "react";
import { api } from "./api/client";
import type { Player, Meta, Calibration, Decision } from "./types";
import { KpiBar } from "./components/KpiBar";
import { Filters, DEFAULT_FILTERS, type FilterState } from "./components/Filters";
import { Board } from "./board/Board";
import { PlayerCard } from "./player-card/PlayerCard";
import { NeedPanel } from "./decision/NeedPanel";
import { TradePanel } from "./decision/TradePanel";
import { BigBoardPanel } from "./decision/BigBoardPanel";
import { TopNav, type Page } from "./components/TopNav";
import { HowToUse } from "./pages/HowToUse";
import { makeComparator, type SortKey } from "./lib/sort";
import { needAdjusted, tierBreaks, anyTilt, NEED_NEUTRAL, TILT_MAX } from "./lib/decision";

const GROUPS = ["DB", "DT", "LB", "OL", "QB", "RB", "TE", "WR"];
const NEED_KEY = "ddhq.need.tilt";   // v2 key: neutral is 0.5 (old "ddhq.need" used 1.0)
const BOARD_KEY = "ddhq.ourboard";

type Tab = "player" | "need" | "trade" | "board";

function loadJSON<T>(key: string, fallback: T): T {
  try { const v = localStorage.getItem(key); return v ? (JSON.parse(v) as T) : fallback; }
  catch { return fallback; }
}

export function App() {
  const [players, setPlayers] = useState<Player[] | null>(null);
  const [meta, setMeta] = useState<Meta | null>(null);
  const [calib, setCalib] = useState<Calibration | null>(null);
  const [decision, setDecision] = useState<Decision | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [filters, setFilters] = useState<FilterState>(DEFAULT_FILTERS);
  // Default sort = DraftDeck Grade (apex_v2) desc — the headline number.
  const [sort, setSort] = useState<SortKey>({ field: "apex_v2", dir: "desc" });
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [tab, setTab] = useState<Tab>("player");
  const [page, setPage] = useState<Page>("board");

  // decision controls — need is a TILT vector, neutral 0.5 (see lib/decision.ts)
  const [need, setNeed] = useState<Record<string, number>>(
    () => loadJSON(NEED_KEY, Object.fromEntries(GROUPS.map((g) => [g, NEED_NEUTRAL])))
  );
  const [rerankByNeed, setRerankByNeed] = useState(false);
  const [showTiers, setShowTiers] = useState(false);
  const [ourBoard, setOurBoard] = useState<number[]>(() => loadJSON(BOARD_KEY, []));

  useEffect(() => { localStorage.setItem(NEED_KEY, JSON.stringify(need)); }, [need]);
  useEffect(() => { localStorage.setItem(BOARD_KEY, JSON.stringify(ourBoard)); }, [ourBoard]);

  useEffect(() => {
    Promise.all([api.players(), api.calibration(), api.decision()])
      .then(([pr, cal, dec]) => { setPlayers(pr.players); setMeta(pr.meta); setCalib(cal); setDecision(dec); })
      .catch((e) => setError(String(e)));
  }, []);

  const filtered = useMemo(() => {
    if (!players) return [];
    const q = filters.q.trim().toLowerCase();
    return players.filter((p) => {
      if (q && !p.name.toLowerCase().includes(q)) return false;
      if (filters.status !== "all" && p.status !== filters.status) return false;
      if (filters.group !== "all" && p.position_group !== filters.group) return false;
      if (filters.year !== "all" && String(p.draft_year) !== filters.year) return false;
      if (filters.tier !== "all" && p.tier !== filters.tier) return false;
      if (filters.lean === "likes" && !(p.edge_vs_market != null && p.edge_vs_market > 0)) return false;
      if (filters.lean === "fades" && !(p.edge_vs_market != null && p.edge_vs_market < 0)) return false;
      return true;
    });
  }, [players, filters]);

  const sorted = useMemo(() => {
    const arr = filtered.slice();
    if (showTiers) {
      // tier-break view: order strictly by apex_v2 desc so the gaps are meaningful
      arr.sort((a, b) => (b.apex_v2 ?? -1) - (a.apex_v2 ?? -1) || a.player_id - b.player_id);
    } else if (rerankByNeed && anyTilt(need)) {
      // additive-tilt re-rank by need_adjusted (0–100). At neutral (no tilt) we fall
      // through to the pure-Grade comparator below, so reset reproduces it EXACTLY.
      arr.sort((a, b) => {
        const na = needAdjusted(a, need), nb = needAdjusted(b, need);
        if (na == null && nb == null) return a.player_id - b.player_id;
        if (na == null) return 1;
        if (nb == null) return -1;
        return nb - na || a.player_id - b.player_id;
      });
    } else {
      arr.sort(makeComparator(sort));
    }
    return arr;
  }, [filtered, sort, showTiers, rerankByNeed, need]);

  const tierBreakMap = useMemo(() => {
    if (!showTiers) return new Map<number, number>();
    return new Map(tierBreaks(sorted, 6).map((b) => [b.beforeId, b.gap]));
  }, [showTiers, sorted]);

  const selected = useMemo(
    () => (selectedId == null ? null : players?.find((p) => p.player_id === selectedId) ?? null),
    [players, selectedId]
  );

  const onSelect = (id: number) => { setSelectedId(id); setTab("player"); };

  if (error) {
    return <div className="app"><TopNav page={page} onNavigate={setPage} />
      <div className="empty"><p>Could not reach the DraftDeck API.</p><code>{error}</code></div></div>;
  }

  if (page === "howto") {
    return <div className="app"><TopNav page={page} onNavigate={setPage} /><HowToUse /></div>;
  }

  return (
    <div className="app">
      <TopNav page={page} onNavigate={setPage} />
      <KpiBar meta={meta} filteredCount={sorted.length} />
      <div className="decision-toolbar">
        <label className="tgl">
          <input type="checkbox" checked={rerankByNeed} disabled={showTiers}
            onChange={(e) => setRerankByNeed(e.target.checked)} />
          re-rank by need tilt (raw Grade + VOR stay visible)
        </label>
        {rerankByNeed && anyTilt(need) && (
          <span className="pill" style={{ borderColor: "var(--accent)", color: "var(--text)" }}>
            need tilt active · ±{TILT_MAX} pts
          </span>
        )}
        <label className="tgl">
          <input type="checkbox" checked={showTiers}
            onChange={(e) => { setShowTiers(e.target.checked); if (e.target.checked) setRerankByNeed(false); }} />
          show tier breaks (sorts by Grade desc)
        </label>
        <div className="tabs" role="tablist">
          {(["player", "need", "trade", "board"] as Tab[]).map((t) => (
            <button key={t} role="tab" aria-selected={tab === t} className={tab === t ? "on" : ""}
              onClick={() => setTab(t)}>{t === "board" ? "our board" : t}</button>
          ))}
        </div>
      </div>

      <div className="body">
        <div className="left">
          <Filters meta={meta} value={filters} onChange={setFilters} resultCount={sorted.length} />
          <Board
            rows={sorted} loading={players == null} sort={sort} onSort={setSort}
            selectedId={selectedId} onSelect={onSelect}
            rerankByNeed={rerankByNeed} need={need} tierBreaks={tierBreakMap}
          />
        </div>
        <div className="right" aria-live="polite">
          {tab === "player" && (selected ? (
            <PlayerCard player={selected} meta={meta} calib={calib} decision={decision}
              allPlayers={players ?? []} onClose={() => setSelectedId(null)}
              inBoard={ourBoard.includes(selected.player_id)}
              onToggleBoard={() => setOurBoard((b) => b.includes(selected.player_id)
                ? b.filter((x) => x !== selected.player_id) : [...b, selected.player_id])}
            />
          ) : <div className="empty"><p>Select a player to open their DraftDeck card.</p></div>)}
          {tab === "need" && <NeedPanel groups={GROUPS} need={need} onChange={setNeed} />}
          {tab === "trade" && <TradePanel decision={decision} />}
          {tab === "board" && (
            <BigBoardPanel players={players ?? []} ourBoard={ourBoard} setOurBoard={setOurBoard} onSelect={onSelect} />
          )}
        </div>
      </div>
    </div>
  );
}

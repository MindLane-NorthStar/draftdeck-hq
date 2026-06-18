import { useRef, useState, useCallback, useEffect } from "react";
import { useVirtualizer } from "@tanstack/react-virtual";
import type { Player } from "../types";
import type { SortKey, SortDir } from "../lib/sort";
import { TierBadge } from "../components/TierBadge";
import { score100, signed } from "../lib/format";
import { needAdjusted, tiltPoints } from "../lib/decision";

interface Col { key: string; label: string; field?: keyof Player; num?: boolean; w: string; }

export function Board({
  rows, loading, sort, onSort, selectedId, onSelect, rerankByNeed, need, tierBreaks,
}: {
  rows: Player[];
  loading: boolean;
  sort: SortKey;
  onSort: (s: SortKey) => void;
  selectedId: number | null;
  onSelect: (id: number) => void;
  rerankByNeed: boolean;
  need: Record<string, number>;
  tierBreaks: Map<number, number>;
}) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const [active, setActive] = useState(0);

  const cols: Col[] = [
    { key: "rank", label: "#", num: true, w: "44px" },
    { key: "name", label: "player", field: "name", w: "minmax(140px,1.5fr)" },
    { key: "grp", label: "pos", field: "position_group", w: "46px" },
    { key: "college", label: "college", field: "college", w: "minmax(90px,1fr)" },
    { key: "year", label: "class", field: "draft_year", num: true, w: "50px" },
    { key: "pick", label: "pick", field: "pick", num: true, w: "50px" },
    { key: "grade", label: "DraftDeck Grade", field: "apex_v2", num: true, w: "120px" },
    { key: "tier", label: "tier", field: "tier", w: "88px" },
    { key: "vor", label: "VOR", field: "vor", num: true, w: "64px" },
    ...(rerankByNeed ? [{ key: "needadj", label: "need-adj (tilt)", num: true, w: "104px" } as Col] : []),
    { key: "edge", label: "Value vs Pick", field: "edge_vs_market", num: true, w: "104px" },
  ];
  const template = cols.map((c) => c.w).join(" ");

  const virt = useVirtualizer({
    count: rows.length,
    getScrollElement: () => scrollRef.current,
    estimateSize: () => 38,
    overscan: 12,
  });

  useEffect(() => { if (active >= rows.length) setActive(Math.max(0, rows.length - 1)); }, [rows.length, active]);

  const move = useCallback((next: number) => {
    const clamped = Math.max(0, Math.min(rows.length - 1, next));
    setActive(clamped);
    virt.scrollToIndex(clamped, { align: "auto" });
  }, [rows.length, virt]);

  const onKeyDown = useCallback((e: React.KeyboardEvent) => {
    switch (e.key) {
      case "ArrowDown": e.preventDefault(); move(active + 1); break;
      case "ArrowUp": e.preventDefault(); move(active - 1); break;
      case "PageDown": e.preventDefault(); move(active + 15); break;
      case "PageUp": e.preventDefault(); move(active - 15); break;
      case "Home": e.preventDefault(); move(0); break;
      case "End": e.preventDefault(); move(rows.length - 1); break;
      case "Enter": case " ": e.preventDefault(); if (rows[active]) onSelect(rows[active].player_id); break;
    }
  }, [active, move, rows, onSelect]);

  const toggleSort = (field: keyof Player) => {
    const dir: SortDir = sort.field === field && sort.dir === "desc" ? "asc" : "desc";
    onSort({ field, dir });
  };

  if (loading) return <div className="loading">Loading the board…</div>;
  if (rows.length === 0) return <div className="empty">No players match these filters.</div>;
  const activeRow = rows[active];

  return (
    <div className="board">
      <div className="thead" role="row" style={{ gridTemplateColumns: template }}>
        {cols.map((c) => (
          <button key={c.key} className={c.num ? "num" : ""}
            onClick={c.field ? () => toggleSort(c.field!) : undefined}
            aria-sort={c.field && sort.field === c.field ? (sort.dir === "asc" ? "ascending" : "descending") : undefined}
            disabled={!c.field}>
            {c.label}{c.field && sort.field === c.field ? (sort.dir === "asc" ? " ▲" : " ▼") : ""}
          </button>
        ))}
      </div>

      <div className="scroll" ref={scrollRef} tabIndex={0} role="grid"
        aria-label="Player board. Arrow keys move, Enter opens the card."
        aria-rowcount={rows.length}
        aria-activedescendant={activeRow ? `row-${activeRow.player_id}` : undefined}
        onKeyDown={onKeyDown}>
        <div style={{ height: virt.getTotalSize(), position: "relative" }}>
          {virt.getVirtualItems().map((vi) => {
            const p = rows[vi.index];
            const gap = tierBreaks.get(p.player_id);
            const na = rerankByNeed ? needAdjusted(p, need) : null;
            return (
              <div key={p.player_id} id={`row-${p.player_id}`} role="row" aria-rowindex={vi.index + 1}
                aria-selected={p.player_id === selectedId} data-active={vi.index === active}
                className="trow"
                style={{ gridTemplateColumns: template, transform: `translateY(${vi.start}px)`,
                  outline: vi.index === active ? "2px solid var(--focus)" : undefined, outlineOffset: "-2px",
                  borderTop: gap != null ? "2px solid var(--focus)" : undefined }}
                onClick={() => { setActive(vi.index); onSelect(p.player_id); }}>
                {gap != null && <span className="tier-line" aria-hidden="true">tier break · Δ{Math.round(gap * 100)}</span>}
                <span className="num">{vi.index + 1}</span>
                <span><span className="name">{p.name}</span>
                  {p.status === "undrafted" && <span className="sub"> · {p.draft_held ? "UDFA" : "pre-draft"}</span>}</span>
                <span className="pos">{p.position_group}</span>
                <span>{p.college ?? "—"}</span>
                <span className="num">{p.draft_year}</span>
                <span className="num">{p.pick ?? "—"}</span>
                <span className="num grade-cell">{score100(p.apex_v2)}</span>
                <span><TierBadge tier={p.tier} /></span>
                <span className={"num delta " + (p.vor == null ? "" : p.vor >= 0 ? "pos-edge" : "neg-edge")}>{signed(p.vor)}</span>
                {rerankByNeed && (() => {
                  const t = Math.round(tiltPoints(need[p.position_group]));
                  return (
                    <span className="num needadj-cell"
                      title={`need_adjusted = Grade ${score100(p.apex_v2)} ${t >= 0 ? "+" : "−"} ${Math.abs(t)} (tilt), clamped 0–100`}>
                      {na == null ? "—" : Math.round(na)}
                      <span className={"tilt " + (t > 0 ? "pos-edge" : t < 0 ? "neg-edge" : "neu")}>
                        {t > 0 ? `+${t}` : t < 0 ? `−${Math.abs(t)}` : "±0"}
                      </span>
                    </span>
                  );
                })()}
                <EdgeCell p={p} />
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

function EdgeCell({ p }: { p: Player }) {
  if (p.status === "drafted") {
    const e = p.edge_vs_market;
    return <span className={"num delta " + (e == null ? "" : e >= 0 ? "pos-edge" : "neg-edge")}>{signed(e)}</span>;
  }
  return <span className="num sub" title="lean vs class (read − 0.5); not co-sorted with edge">lean {signed(p.lean_vs_class)}</span>;
}

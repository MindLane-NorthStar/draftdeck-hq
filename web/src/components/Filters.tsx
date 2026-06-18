import type { Meta } from "../types";

export interface FilterState {
  q: string;
  status: "all" | "drafted" | "undrafted";
  group: string;
  year: string;
  tier: string;
  lean: "all" | "likes" | "fades"; // operates on edge_vs_market ONLY (drafted)
}

export const DEFAULT_FILTERS: FilterState = {
  q: "", status: "all", group: "all", year: "all", tier: "all", lean: "all",
};

export function Filters({
  meta, value, onChange, resultCount,
}: {
  meta: Meta | null;
  value: FilterState;
  onChange: (f: FilterState) => void;
  resultCount: number;
}) {
  const set = (patch: Partial<FilterState>) => onChange({ ...value, ...patch });
  const years = meta ? Object.keys(meta.counts.by_year).sort() : [];
  const groups = ["DB", "DT", "LB", "OL", "QB", "RB", "TE", "WR"];

  return (
    <div className="filters" role="search">
      <label>
        search
        <input
          type="text" placeholder="player name…" value={value.q}
          onChange={(e) => set({ q: e.target.value })} aria-label="Search players by name"
        />
      </label>
      <label>
        status
        <select value={value.status} onChange={(e) => set({ status: e.target.value as FilterState["status"] })}>
          <option value="all">all</option>
          <option value="drafted">drafted</option>
          <option value="undrafted">undrafted / pre-draft</option>
        </select>
      </label>
      <label>
        position
        <select value={value.group} onChange={(e) => set({ group: e.target.value })}>
          <option value="all">all</option>
          {groups.map((g) => <option key={g} value={g}>{g}</option>)}
        </select>
      </label>
      <label>
        class
        <select value={value.year} onChange={(e) => set({ year: e.target.value })}>
          <option value="all">all</option>
          {years.map((y) => <option key={y} value={y}>{y}</option>)}
        </select>
      </label>
      <label>
        tier
        <select value={value.tier} onChange={(e) => set({ tier: e.target.value })}>
          <option value="all">all</option>
          <option value="Star">Star</option>
          <option value="Starter">Starter</option>
          <option value="Contributor">Contributor</option>
          <option value="Minimal">Minimal</option>
        </select>
      </label>
      <label title="Operates on edge_vs_market (drafted only); never on lean_vs_class">
        model lean
        <select value={value.lean} onChange={(e) => set({ lean: e.target.value as FilterState["lean"] })}>
          <option value="all">all</option>
          <option value="likes">likes (read &gt; market)</option>
          <option value="fades">fades (read &lt; market)</option>
        </select>
      </label>
      <span className="result-count">{resultCount.toLocaleString()} shown</span>
    </div>
  );
}

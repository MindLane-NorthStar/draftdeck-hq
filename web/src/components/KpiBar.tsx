import type { Meta } from "../types";

// KPIs render only once meta has loaded; before that we show skeleton blocks, so
// no count ever flashes "0" before the real value (Spec 3.16 fix). Every KPI label
// states what it is — there are no undefined benchmarks. The title + subheading now
// live in the sticky TopNav.
export function KpiBar({ meta, filteredCount }: { meta: Meta | null; filteredCount: number }) {
  return (
    <div className="header">
      <div className="sub">
        {meta ? (
          <>model <code>{meta.model_version}</code> · data as of {meta.data_as_of} · calibrated walk-forward · honest odds + confidence range</>
        ) : (
          <span className="skeleton">loading model metadata…</span>
        )}
      </div>

      <div className="kpis" aria-busy={!meta}>
        <Kpi label="players shown" value={meta ? filteredCount.toLocaleString() : null} />
        <Kpi label="drafted (graded)" value={meta ? meta.counts.drafted.toLocaleString() : null} />
        <Kpi label="undrafted" value={meta ? meta.counts.undrafted.toLocaleString() : null} />
        <Kpi label="settled careers" value={meta ? meta.counts.settled.toLocaleString() : null} />
        <Kpi label="in progress (2023+)" value={meta ? meta.counts.in_progress.toLocaleString() : null} />
      </div>

      <div className="coverage">
        {meta ? meta.coverage_copy : <span className="skeleton">generating coverage summary…</span>}
      </div>
    </div>
  );
}

function Kpi({ label, value }: { label: string; value: string | null }) {
  return (
    <div className="kpi">
      <span className={"v" + (value == null ? " skeleton" : "")}>{value ?? "0000"}</span>
      <span className="l">{label}</span>
    </div>
  );
}

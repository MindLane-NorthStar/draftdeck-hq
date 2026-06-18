"""Position-adjusted within-class target (spec 3.8 / 5.2).

Default target = within-position, within-class career-value percentile. AV
rewards QBs and longevity, so percentiling *within each (draft_year, position
group)* neutralizes both era and position; by construction the mean target is
~0.5 inside every group. All-position within-class percentile is kept as a
selectable mode. Ties use mid-rank ("average") so the tie-heavy Day-3 low end
doesn't collapse to a single value (spec 3.9).

Percentiles are computed only over the consistent universe (universe.py); rows
outside it get a null target rather than polluting the denominator. In-progress
classes (2024-26) still receive a provisional percentile over whatever AV has
accrued — the spec wants projection-over-thin-actuals kept visible, not blanked.
"""
from __future__ import annotations
import pandas as pd


def _pct_within(df: pd.DataFrame, group_cols: list[str]) -> pd.Series:
    av = pd.to_numeric(df["carav"], errors="coerce")
    # rank only within the universe; everything else stays NaN
    mask = df["in_universe"] & av.notna()
    out = pd.Series(pd.NA, index=df.index, dtype="Float64")
    ranked = (av.where(mask)
                .groupby([df[c] for c in group_cols])
                .rank(method="average", pct=True))
    out[mask] = ranked[mask]
    return out


def add_targets(ros: pd.DataFrame) -> pd.DataFrame:
    ros = ros.copy()
    ros["outcome_pct_byposition"] = _pct_within(ros, ["year", "grp"])  # default
    ros["outcome_pct_allpos"]     = _pct_within(ros, ["year"])         # alt mode
    return ros

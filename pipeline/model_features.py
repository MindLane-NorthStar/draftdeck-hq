"""Compact, position-aware modeling matrix for stage-two (Phase 7b Step 12).

The assembled feature table has 126 columns; feeding them all to a tree would
overfit and double-count correlated production stats. Here we collapse them into
~16 modeling features: the inherited v1 read, one athletic composite, recruiting
pedigree, position-collapsed production composites (dominator + market share +
a within-position career-production z), school context, age (+ a missing-age
flag), and position group as a categorical. Missingness is kept informative via
explicit flags AND by leaving values NaN (HistGBR splits on NaN natively — so we
never zero-impute, honouring the OL "absence is expected" rule).

`MONOTONE` encodes known directions (spec 3.7): better read/athlete/recruiting/
production -> higher outcome (+1); older -> lower (-1). Unknown-direction and
categorical features are left unconstrained (0).
"""
from __future__ import annotations
import numpy as np
import pandas as pd

# numeric feature -> monotonic constraint; categorical 'grp' is added separately (0).
MONOTONE = {
    "read_v1": 1,
    "athletic_composite": 1,
    "rec_rating": 1,
    "prod_dominator": 1,
    "prod_share": 1,
    "prod_career_z": 1,
    "age_at_draft": -1,
}
# unconstrained numeric features (direction not clean): kept at 0
UNCONSTRAINED = ["wt", "n_drills_present", "combine_missing", "recruiting_missing",
                 "production_missing", "sp_rating", "is_fbs", "age_missing"]
NUMERIC = list(MONOTONE) + UNCONSTRAINED
CATEGORICAL = ["grp"]
COLUMNS = NUMERIC + CATEGORICAL


def _career_z(df: pd.DataFrame) -> pd.Series:
    """Position-appropriate raw career production, z-scored within position group.
    OL get NaN (no box production by design — never zero-imputed)."""
    grp = df["grp"].astype(str)
    metric = pd.Series(np.nan, index=df.index, dtype="float64")
    qb = grp == "QB"
    rb = grp == "RB"
    rec = grp.isin(["WR", "TE"])
    dfn = grp.isin(["DB", "LB", "DT"])
    metric[qb]  = pd.to_numeric(df.loc[qb, "car_passing_YDS"], errors="coerce")
    metric[rb]  = df.loc[rb, ["car_rushing_YDS", "car_receiving_YDS"]].apply(
        pd.to_numeric, errors="coerce").sum(axis=1, min_count=1)
    metric[rec] = pd.to_numeric(df.loc[rec, "car_receiving_YDS"], errors="coerce")
    metric[dfn] = df.loc[dfn, ["car_defensive_TOT", "car_defensive_SACKS"]].apply(
        pd.to_numeric, errors="coerce").sum(axis=1, min_count=1)
    # z within group (cross-sectional feature scaling, not a temporal/target leak)
    def _z(s):
        sd = s.std(ddof=0)
        return (s - s.mean()) / sd if sd and sd > 0 else s * 0.0
    return metric.groupby(grp, observed=True).transform(_z)


def build_matrix(df: pd.DataFrame) -> pd.DataFrame:
    X = pd.DataFrame(index=df.index)
    X["read_v1"]            = pd.to_numeric(df["read"], errors="coerce")
    X["athletic_composite"] = pd.to_numeric(df["athletic_composite"], errors="coerce")
    X["wt"]                 = pd.to_numeric(df["wt"], errors="coerce")
    X["n_drills_present"]   = pd.to_numeric(df.get("n_drills_present"), errors="coerce")
    X["combine_missing"]    = (~df["has_combine"].astype(bool)).astype(float)
    X["rec_rating"]         = pd.to_numeric(df["rating"], errors="coerce")
    X["recruiting_missing"] = (~df["has_recruiting"].astype(bool)).astype(float)
    X["prod_dominator"]     = df[["dominator_rec", "dominator_rush"]].apply(
        pd.to_numeric, errors="coerce").max(axis=1)
    X["prod_share"]         = df[["rec_yd_share", "rush_yd_share"]].apply(
        pd.to_numeric, errors="coerce").max(axis=1)
    X["prod_career_z"]      = _career_z(df)
    X["production_missing"] = (~df["has_cfbd_production"].astype(bool)).astype(float)
    X["sp_rating"]          = pd.to_numeric(df["sp_rating"], errors="coerce")
    X["is_fbs"]             = df["is_fbs"].astype(float)
    X["age_at_draft"]       = pd.to_numeric(df["age_at_draft"], errors="coerce")
    X["age_missing"]        = X["age_at_draft"].isna().astype(float)
    X["grp"]                = df["grp"].astype(str).astype("category")
    return X[COLUMNS]


def monotone_list(X: pd.DataFrame) -> list:
    """monotonic_cst as an ordered list aligned to X.columns (0 for categorical)."""
    return [MONOTONE.get(c, 0) for c in X.columns]

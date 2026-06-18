"""Feature assembly — position-aware and strictly point-in-time.

Every college-derived feature is capped at the player's final pre-draft season
(`final_college_season = draft_year - 1`); combine is pre-draft by definition.
Nothing post-draft (career AV aside, which is only the target) enters a feature.

Families:
  - Athletic   : ht, wt, forty (+ position/weight-regression imputation & flags),
                 a flexible composite over whatever drills exist, drill-missing
                 indicators. Drills are never required.
  - Production : position-appropriate CFBD box stats (final season + career sum)
                 plus market-share / dominator. OL get NO box stats and are NOT
                 zero-imputed (config.NO_BOX_GROUPS).
  - Recruiting : CFBD stars / composite rating / national ranking.
  - School ctx : conference, SP+, SRS, FBS-level flag at the final pre-draft season.
  - Age        : age at draft from nflverse draft_picks.
"""
from __future__ import annotations
import re
import numpy as np
import pandas as pd

from . import config
from .ids import COMBINE_MEAS
from .util import norm_name


def _parse_height(s):
    """Combine height is recorded feet-inches as '6-4'; convert to inches."""
    if s is None or (isinstance(s, float) and pd.isna(s)):
        return np.nan
    if isinstance(s, (int, float)):
        return float(s)
    m = re.match(r"^\s*(\d+)\s*-\s*(\d+)", str(s))
    if m:
        return int(m.group(1)) * 12 + int(m.group(2))
    try:
        return float(s)
    except (TypeError, ValueError):
        return np.nan

# counting stats sum over a career; rate/max stats (YPC, PCT, LONG) do not.
_RATE_SUFFIX = ("_YPC", "_PCT", "_LONG")

# which production family each position group is evaluated on (drives
# has_cfbd_production and which box columns are "expected").
GROUP_PROD_FAMILY = {
    "QB": ["passing", "rushing"],
    "RB": ["rushing", "receiving"],
    "WR": ["receiving"],
    "TE": ["receiving"],
    "DB": ["defensive"],
    "LB": ["defensive"],
    "DT": ["defensive"],
    "OL": [],                       # no box production expected (special case)
}


# ============================================================ UDFA combine =====
def attach_udfa_combine(ros: pd.DataFrame) -> pd.DataFrame:
    """Drafted players got combine via the (year,pick) keystone. Undrafted can
    still have testing — match them to combine by (name, draft-year season)."""
    cmb = pd.read_csv(config.COMBINE_CSV)
    cmb.columns = [c.lower() for c in cmb.columns]
    cmb["name_n"] = cmb["player_name"].map(norm_name)
    drills = [c for c in COMBINE_MEAS if c in cmb.columns]
    cmb_u = (cmb[["season", "name_n", "pfr_id", "cfb_id"] + drills]
             .dropna(subset=["name_n"]).drop_duplicates(["name_n", "season"]))

    udfa_mask = ~ros["drafted"]
    u = ros.loc[udfa_mask, ["rid", "name_n", "year"]].merge(
        cmb_u, left_on=["name_n", "year"], right_on=["name_n", "season"], how="left")
    u["has_combine_udfa"] = u["pfr_id"].notna()

    for c in drills + ["cfb_id"]:
        # only fill where the drafted-path value is missing
        fill = ros["rid"].map(u.set_index("rid")[c]) if c in u else None
        if fill is not None:
            ros[c] = ros[c].where(ros[c].notna(), fill) if c in ros else fill
    add = ros["rid"].map(u.set_index("rid")["has_combine_udfa"]).fillna(False)
    ros["has_combine"] = ros["has_combine"] | add
    cfbid_u = ros["rid"].map(u.set_index("rid")["cfb_id"]) if "cfb_id" in u else None
    if cfbid_u is not None:
        ros["has_cfb_id"] = ros["has_cfb_id"] | (cfbid_u.notna() & add)
    return ros


# =============================================================== athletic ======
def build_athletic(ros: pd.DataFrame) -> pd.DataFrame:
    ros = ros.copy()
    drills = [c for c in COMBINE_MEAS if c in ros.columns]
    if "ht" in ros.columns:
        ros["ht"] = ros["ht"].map(_parse_height)      # '6-4' -> 76 inches
    for c in drills:
        ros[c] = pd.to_numeric(ros[c], errors="coerce")
        ros[f"{c}_missing"] = ros[c].isna().astype(int)

    # --- impute missing 40 from position group + weight (only where wt known) ---
    ros["forty_imputed"] = 0
    if "forty" in ros and "wt" in ros:
        have = ros["forty"].notna() & ros["wt"].notna()
        # group-mean of 40 + a linear weight slope fit on players who ran it
        slope, intercept = _fit_forty_on_weight(ros.loc[have, "wt"], ros.loc[have, "forty"])
        grp_mean = ros.loc[have].groupby("grp")["forty"].mean()
        need = ros["forty"].isna() & ros["wt"].notna()
        ros["forty_imp"] = np.nan
        if need.any():
            wt_model = intercept + slope * ros.loc[need, "wt"]
            grp_prior = ros.loc[need, "grp"].map(grp_mean).fillna(wt_model)
            # blend the position-group prior with the weight model
            ros.loc[need, "forty_imp"] = 0.5 * grp_prior + 0.5 * wt_model
            ros.loc[need, "forty_imputed"] = 1
        ros["forty_filled"] = ros["forty"].where(ros["forty"].notna(), ros["forty_imp"])
    else:
        ros["forty_filled"] = ros.get("forty")

    # --- flexible athletic composite: mean of available within-group z-scores ---
    # faster 40 is better, so it is inverted.
    z_parts, present = [], pd.Series(0, index=ros.index)
    for c in drills:
        z = ros.groupby("grp")[c].transform(lambda s: (s - s.mean()) / s.std(ddof=0))
        if c in ("forty", "cone", "shuttle"):
            z = -z
        z_parts.append(z.fillna(0))
        present = present + ros[c].notna().astype(int)
    if z_parts:
        zsum = pd.concat(z_parts, axis=1).sum(axis=1)
        ros["athletic_composite"] = (zsum / present.replace(0, np.nan))
        ros["n_drills_present"] = present
    return ros


def _fit_forty_on_weight(wt: pd.Series, forty: pd.Series):
    x = wt.to_numpy(float); y = forty.to_numpy(float)
    if len(x) < 30:
        return 0.0, float(np.nanmean(y)) if len(y) else 5.0
    slope, intercept = np.polyfit(x, y, 1)
    return float(slope), float(intercept)


# ============================================================== production =====
def match_production(ros: pd.DataFrame, pstats: pd.DataFrame):
    """Choose one CFBD playerId per roster player using a point-in-time window
    [draft_year - WINDOW, draft_year - 1], preferring a school match. Returns
    (best, prod_seasons) where prod_seasons is the chosen player's capped rows."""
    if pstats.empty:
        empty = ros[["rid"]].assign(cfbd_player_id=pd.NA, prod_match_type="none")
        return empty, pstats

    names = set(ros["name_n"])
    p = pstats[pstats["name_n"].isin(names)].copy()

    cand = ros[["rid", "name_n", "school_n", "year", "final_college_season"]].merge(
        p[["season", "playerId", "name_n", "school_n"]],
        on="name_n", how="inner", suffixes=("", "_cfbd"))
    win = cand["year"] - config.COLLEGE_CAREER_WINDOW
    cand = cand[(cand["season"] <= cand["final_college_season"]) &
                (cand["season"] >= win)].copy()
    cand["school_match"] = (cand["school_n"] == cand["school_n_cfbd"]).astype(int)

    cand = cand.sort_values(["rid", "school_match", "season"],
                            ascending=[True, False, False])
    best = cand.drop_duplicates("rid", keep="first")[
        ["rid", "playerId", "school_match", "year", "final_college_season"]]
    best = best.rename(columns={"playerId": "cfbd_player_id"})
    best["prod_match_type"] = np.where(best["school_match"] == 1,
                                       "name+school", "name_only")

    # all capped pre-draft seasons for each chosen player
    ps = best[["rid", "cfbd_player_id", "year", "final_college_season"]].merge(
        p, left_on="cfbd_player_id", right_on="playerId", how="left")
    win2 = ps["year"] - config.COLLEGE_CAREER_WINDOW
    ps = ps[(ps["season"] <= ps["final_college_season"]) & (ps["season"] >= win2)]
    return best[["rid", "cfbd_player_id", "prod_match_type"]], ps


def build_production(ros: pd.DataFrame, best: pd.DataFrame, prod_seasons: pd.DataFrame,
                     team_tot: pd.DataFrame) -> pd.DataFrame:
    ros = ros.merge(best, on="rid", how="left")
    ros["prod_match_type"] = ros["prod_match_type"].fillna("none")
    ros["prod_match"] = ros["prod_match_type"].isin(["name+school", "name_only"])

    if prod_seasons.empty:
        ros["has_cfbd_production"] = False
        return ros

    stat_cols = [c for c in prod_seasons.columns
                 if any(c.startswith(fam + "_") for fam in config.KEEP_STATS)]
    counting = [c for c in stat_cols if not c.endswith(_RATE_SUFFIX)]

    # --- career sums (counting only) ---
    car = (prod_seasons.groupby("rid")[counting].sum(min_count=1)
           .rename(columns={c: f"car_{c}" for c in counting}).reset_index())

    # --- final pre-draft season row (rates + market share live here) ---
    fin = (prod_seasons.sort_values(["rid", "season"])
           .drop_duplicates("rid", keep="last"))
    fin_keep = ["rid", "season", "team"] + stat_cols
    fin = fin[fin_keep].rename(columns={c: f"fin_{c}" for c in stat_cols}
                              ).rename(columns={"season": "fin_season",
                                                "team": "fin_team"})
    ros = ros.merge(car, on="rid", how="left").merge(fin, on="rid", how="left")

    # --- market share / dominator from the final season vs team totals ---
    if len(team_tot):
        tt = (team_tot.drop(columns=[c for c in ["school_n"] if c in team_tot.columns])
              .rename(columns={"season": "fin_season", "team": "fin_team"}))
        ros = ros.merge(tt, on=["fin_season", "fin_team"], how="left")
        ros["rec_yd_share"] = _share(ros, "fin_receiving_YDS", "team_receiving_YDS")
        ros["rec_td_share"] = _share(ros, "fin_receiving_TD", "team_receiving_TD")
        ros["rush_yd_share"] = _share(ros, "fin_rushing_YDS", "team_rushing_YDS")
        ros["rush_td_share"] = _share(ros, "fin_rushing_TD", "team_rushing_TD")
        ros["dominator_rec"]  = ros[["rec_yd_share", "rec_td_share"]].mean(axis=1)
        ros["dominator_rush"] = ros[["rush_yd_share", "rush_td_share"]].mean(axis=1)

    # --- position-aware production presence (OL excluded by design) ---
    def _has_prod(row):
        if row["grp"] in config.NO_BOX_GROUPS:
            return False                    # OL: no box stats expected
        fams = GROUP_PROD_FAMILY.get(row["grp"], [])
        for fam in fams:
            for c in stat_cols:
                if c.startswith(fam + "_") and pd.notna(row.get(f"fin_{c}")):
                    return True
        return False
    ros["has_cfbd_production"] = ros.apply(_has_prod, axis=1) & ros["prod_match"]
    return ros


def _share(df, num, den):
    if num not in df or den not in df:
        return pd.Series(np.nan, index=df.index)
    d = pd.to_numeric(df[den], errors="coerce")
    n = pd.to_numeric(df[num], errors="coerce")
    return (n / d.where(d > 0)).clip(0, 1)


# ============================================================== recruiting =====
def match_recruiting(ros: pd.DataFrame, rec: pd.DataFrame) -> pd.DataFrame:
    if rec is None or rec.empty:
        for c in ["stars", "rating", "ranking"]:
            ros[c] = pd.NA
        ros["has_recruiting"] = False
        return ros
    names = set(ros["name_n"])
    r = rec[rec["name_n"].isin(names)].copy()
    cand = ros[["rid", "name_n", "school_n", "year"]].merge(
        r, on="name_n", how="inner", suffixes=("", "_rec"))
    # recruits enter college ~2-6 years before being drafted
    cand = cand[(cand["recruit_year"] <= cand["year"] - 2) &
                (cand["recruit_year"] >= cand["year"] - 6)].copy()
    cand["school_match"] = (cand["school_n"] == cand["school_n_rec"]).astype(int)
    cand["rating"] = pd.to_numeric(cand["rating"], errors="coerce")
    cand = cand.sort_values(["rid", "school_match", "rating"],
                            ascending=[True, False, False])
    best = cand.drop_duplicates("rid", keep="first")[
        ["rid", "stars", "rating", "ranking"]]
    ros = ros.merge(best, on="rid", how="left")
    ros["has_recruiting"] = ros["rating"].notna() | ros["stars"].notna()
    return ros


# ============================================================ school context ===
def attach_school_context(ros: pd.DataFrame, ctx: pd.DataFrame) -> pd.DataFrame:
    if ctx is None or ctx.empty:
        for c in ["conference", "sp_rating", "srs_rating", "is_fbs"]:
            ros[c] = pd.NA
        ros["has_school_context"] = False
        return ros
    keep = [c for c in ["season", "school_n", "conference", "sp_rating",
                        "sp_offense", "sp_defense", "srs_rating", "is_fbs"]
            if c in ctx.columns]
    c = ctx[keep].drop_duplicates(["season", "school_n"])
    ros = ros.merge(c, left_on=["final_college_season", "school_n"],
                    right_on=["season", "school_n"], how="left")
    if "is_fbs" in ros:
        ros["is_fbs"] = ros["is_fbs"].fillna(False)
    ros["has_school_context"] = ros.get("sp_rating").notna() | ros.get("srs_rating").notna()
    return ros.drop(columns=[c for c in ["season"] if c in ros.columns])

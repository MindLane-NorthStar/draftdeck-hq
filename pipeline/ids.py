"""Keystone id crosswalk.

1. roster (year, pick) -> combine (draft_year, draft_ovr): the clean exact join
   the spec calls the keystone. It attaches pfr_id, cfb_id, the combine drills,
   and the combine school. (year, pick) is unique except for the two mis-coded
   duplicate slots (2000 #35, 2012 #116); those are disambiguated by name so
   each player keeps exactly one row.

2. nflverse draft_picks -> age at draft + a second id crosswalk (pfr_player_id /
   cfb_player_id), joined on (season, pick) which is likewise unique per draft.

Combine is pre-draft by definition, so nothing here violates point-in-time.
"""
from __future__ import annotations
import pandas as pd

from . import config
from .util import norm_name, norm_school, download_file

COMBINE_MEAS = ["ht", "wt", "forty", "bench", "vertical", "broad_jump", "cone", "shuttle"]


def _load_combine() -> pd.DataFrame:
    cmb = pd.read_csv(config.COMBINE_CSV)
    cmb.columns = [c.lower() for c in cmb.columns]
    cmb["cmb_name_n"]   = cmb.get("player_name", "").map(norm_name)
    cmb["cmb_school_n"] = cmb.get("school", "").map(norm_school)
    return cmb


def attach_combine(ros: pd.DataFrame) -> pd.DataFrame:
    """Keystone (year,pick) join; one combine row per drafted player."""
    cmb = _load_combine()
    keep = (["draft_year", "draft_ovr", "pfr_id", "cfb_id", "cmb_name_n",
             "cmb_school_n", "school"] + [c for c in COMBINE_MEAS if c in cmb.columns])
    cmbk = cmb[keep].rename(columns={"school": "combine_school"})

    drafted = ros[ros["drafted"]].copy()
    m = drafted.merge(cmbk, left_on=["year", "pick"],
                      right_on=["draft_year", "draft_ovr"], how="left")

    # Disambiguate the duplicate slots: keep the combine row whose name matches.
    m["name_match"] = m["name_n"] == m["cmb_name_n"]
    m["dup_slot"]   = m.duplicated(["year", "pick"], keep=False)
    m = (m.sort_values("name_match", ascending=False, kind="stable")
           .drop_duplicates("rid", keep="first"))

    # has_combine: a real combine row, and not the wrong half of a dup slot.
    m["has_combine"] = m["pfr_id"].notna() & ~(m["dup_slot"] & ~m["name_match"])
    m["has_cfb_id"]  = m["cfb_id"].notna() & m["has_combine"]

    # The wrong half of a duplicate slot inherited the OTHER player's combine row
    # via the (year,pick) join. Blank those combine-sourced values so a player who
    # has no real combine match cannot carry another player's measurables/ids.
    wrong_half = m["dup_slot"] & ~m["name_match"]
    blank_cols = ["pfr_id", "cfb_id", "combine_school"] + \
                 [c for c in COMBINE_MEAS if c in m.columns]
    m.loc[wrong_half, blank_cols] = pd.NA

    cols = ["rid", "pfr_id", "cfb_id", "combine_school", "has_combine",
            "has_cfb_id", "dup_slot", "name_match"] + \
           [c for c in COMBINE_MEAS if c in m.columns]
    out = ros.merge(m[cols], on="rid", how="left")
    # undrafted players never get a combine row from the pick join
    out["has_combine"] = out["has_combine"].fillna(False)
    out["has_cfb_id"]  = out["has_cfb_id"].fillna(False)
    return out


def attach_draft_picks(ros: pd.DataFrame) -> pd.DataFrame:
    """Age at draft + a second id crosswalk from nflverse draft_picks."""
    try:
        download_file(config.DRAFT_PICKS_URL, config.DRAFT_PICKS_CSV)
        dp = pd.read_csv(config.DRAFT_PICKS_CSV)
    except Exception as e:                       # network/foramt issue: degrade
        print(f"    [draft_picks] unavailable ({e}); age left null")
        ros["age_at_draft"] = pd.NA
        ros["dp_pfr_id"] = pd.NA
        ros["dp_cfb_id"] = pd.NA
        return ros

    dp.columns = [c.lower() for c in dp.columns]
    age_col = next((c for c in ["age", "draft_age"] if c in dp.columns), None)
    pfr_col = next((c for c in ["pfr_player_id", "pfr_id"] if c in dp.columns), None)
    cfb_col = next((c for c in ["cfb_player_id", "cfb_id"] if c in dp.columns), None)

    sub = dp[[c for c in ["season", "pick", age_col, pfr_col, cfb_col] if c]].copy()
    ren = {"season": "season", "pick": "pick"}
    if age_col: ren[age_col] = "age_at_draft"
    if pfr_col: ren[pfr_col] = "dp_pfr_id"
    if cfb_col: ren[cfb_col] = "dp_cfb_id"
    sub = sub.rename(columns=ren).drop_duplicates(["season", "pick"])

    out = ros.merge(sub, left_on=["year", "pick"], right_on=["season", "pick"],
                    how="left")
    if "age_at_draft" not in out:
        out["age_at_draft"] = pd.NA
    return out.drop(columns=[c for c in ["season"] if c in out.columns])

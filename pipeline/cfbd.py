"""CFBD ingestion: cached bulk per-season pulls, reduced to the compact tables
the feature builders need.

Endpoints (all GET, Bearer auth, one call per season, cached to disk):
  /stats/player/season  -> long stat rows -> compact wide player-season table
  /recruiting/players    -> recruit stars/rating/ranking by class year
  /ratings/sp, /ratings/srs -> team strength by season
  /teams/fbs             -> FBS membership (the "level" flag) + conference

Everything is keyed point-in-time by `season`; the cap to draft_year-1 happens
later in features.py. Raw JSON is cached by util.cfbd_get; the expensive
player-season compaction is additionally cached as parquet per season.
"""
from __future__ import annotations
import os, re
import pandas as pd

from . import config
from .util import cfbd_get, to_num, norm_name, norm_school


def _san(s: str) -> str:
    return re.sub(r"[^0-9A-Za-z]+", "_", str(s)).strip("_")


# ============================================================ player season ===
def _compact_player_season(year: int, key: str) -> pd.DataFrame:
    """Fetch one season of player stats (long) and reduce to one wide row per
    (playerId, season) carrying the curated stats from KEEP_STATS."""
    cache_pq = os.path.join(config.INTERIM_DIR, f"cfbd_pstats_{year}.parquet")
    if os.path.exists(cache_pq):
        return pd.read_parquet(cache_pq)

    raw = cfbd_get("/stats/player/season", {"year": year}, key,
                   label=f"pstats {year}",
                   cache_path=os.path.join(config.CFBD_CACHE, f"pstats_{year}.json"))
    if not raw:
        df = pd.DataFrame()
        df.to_parquet(cache_pq)
        return df

    d = pd.DataFrame(raw)
    # keep only curated (category, statType) pairs
    keep_pairs = {(c, s) for c, sl in config.KEEP_STATS.items() for s in sl}
    d = d[[(c, s) in keep_pairs for c, s in zip(d["category"], d["statType"])]].copy()
    d["val"] = to_num(d["stat"])
    d["col"] = d["category"].map(_san) + "_" + d["statType"].map(_san)

    idx = ["season", "playerId", "player", "position", "team", "conference"]
    wide = (d.pivot_table(index=idx, columns="col", values="val", aggfunc="first")
              .reset_index())
    wide.columns.name = None
    wide["name_n"]   = wide["player"].map(norm_name)
    wide["school_n"] = wide["team"].map(norm_school)
    wide.to_parquet(cache_pq)
    return wide


def load_player_season(key: str) -> pd.DataFrame:
    """All curated player-season rows across config.CFBD_STATS_YEARS."""
    frames = []
    for y in config.CFBD_STATS_YEARS:
        w = _compact_player_season(y, key)
        if len(w):
            frames.append(w)
    if not frames:
        return pd.DataFrame()
    allp = pd.concat(frames, ignore_index=True)
    print(f"    CFBD player-season rows: {len(allp):,} across "
          f"{allp['season'].nunique()} seasons")
    return allp


def team_season_totals(pstats: pd.DataFrame) -> pd.DataFrame:
    """Team-season sums used as denominators for market-share / dominator."""
    share_cols = [c for c in ["receiving_YDS", "receiving_TD", "rushing_YDS",
                              "rushing_TD", "passing_YDS", "passing_TD"]
                  if c in pstats.columns]
    if not share_cols:
        return pd.DataFrame(columns=["season", "team"])
    tot = (pstats.groupby(["season", "team"])[share_cols].sum(min_count=1)
                 .reset_index()
                 .rename(columns={c: f"team_{c}" for c in share_cols}))
    tot["school_n"] = tot["team"].map(norm_school)
    return tot


# ================================================================ recruiting ===
def load_recruiting(key: str) -> pd.DataFrame:
    rows = []
    for y in config.CFBD_RECRUIT_YEARS:
        raw = cfbd_get("/recruiting/players", {"year": y}, key,
                       label=f"recruiting {y}",
                       cache_path=os.path.join(config.CFBD_CACHE, f"recruiting_{y}.json"))
        for d in raw:
            rows.append({
                "recruit_year": d.get("year"),
                "name_n":  norm_name(d.get("name")),
                "school_n": norm_school(d.get("committedTo")),
                "stars":   d.get("stars"),
                "rating":  d.get("rating"),
                "ranking": d.get("ranking"),
                "recruit_position": d.get("position"),
            })
    rec = pd.DataFrame(rows)
    if len(rec):
        print(f"    CFBD recruiting rows: {len(rec):,} across "
              f"{rec['recruit_year'].nunique()} classes")
    return rec


# =================================================================== ratings ===
def load_team_context(key: str) -> pd.DataFrame:
    """One row per (season, school_n): SP+/SRS strength, conference, FBS flag."""
    sp_rows, srs_rows, fbs_rows = [], [], []
    for y in config.CFBD_RATINGS_YEARS:
        for d in cfbd_get("/ratings/sp", {"year": y}, key, label=f"sp {y}",
                          cache_path=os.path.join(config.CFBD_CACHE, f"sp_{y}.json")):
            off = d.get("offense") or {}
            dff = d.get("defense") or {}
            sp_rows.append({"season": d.get("year"),
                            "school_n": norm_school(d.get("team")),
                            "sp_rating": d.get("rating"), "sp_ranking": d.get("ranking"),
                            "sp_offense": off.get("rating"), "sp_defense": dff.get("rating"),
                            "sp_sos": d.get("sos")})
        for d in cfbd_get("/ratings/srs", {"year": y}, key, label=f"srs {y}",
                          cache_path=os.path.join(config.CFBD_CACHE, f"srs_{y}.json")):
            srs_rows.append({"season": d.get("year"),
                             "school_n": norm_school(d.get("team")),
                             "srs_rating": d.get("rating")})
        for d in cfbd_get("/teams/fbs", {"year": y}, key, label=f"fbs {y}",
                          cache_path=os.path.join(config.CFBD_CACHE, f"fbs_{y}.json")):
            fbs_rows.append({"season": y, "school_n": norm_school(d.get("school")),
                             "conference": d.get("conference"), "is_fbs": True})

    sp  = pd.DataFrame(sp_rows)
    srs = pd.DataFrame(srs_rows)
    fbs = pd.DataFrame(fbs_rows)
    ctx = fbs
    for extra in (sp, srs):
        if len(extra):
            ctx = ctx.merge(extra, on=["season", "school_n"], how="outer") \
                  if len(ctx) else extra
    if len(ctx) and "is_fbs" in ctx:
        ctx["is_fbs"] = ctx["is_fbs"].fillna(False)
    if len(ctx):
        print(f"    CFBD team-context rows: {len(ctx):,}")
    return ctx

"""Orchestrator: assemble the point-in-time feature table and emit the QA
coverage report, then PAUSE. Stage-two training is intentionally NOT run here.

Run from the project root:
    python -m pipeline.run
"""
from __future__ import annotations
import json, hashlib, datetime as dt
import pandas as pd

from . import config, extract, universe, target, ids, cfbd, features, qa_report
from .util import read_cfbd_key


def _hash_pkg() -> str:
    h = hashlib.sha256()
    import os
    for fn in sorted(os.listdir(config.PKG_DIR)):
        if fn.endswith(".py"):
            with open(os.path.join(config.PKG_DIR, fn), "rb") as fh:
                h.update(fh.read())
    return h.hexdigest()[:12]


def main() -> None:
    # Windows consoles / redirected stdout default to cp1252; make the printed
    # report robust to any non-cp1252 glyph (the .md file is written utf-8 anyway).
    import sys
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    print("=" * 72)
    print("DraftDeck HQ — Phase 7b feature pipeline")
    print("=" * 72)

    # 1) roster + universe + target -----------------------------------------
    ros = extract.load_roster()
    ros = universe.apply_universe(ros)
    ros = target.add_targets(ros)
    print(f"Roster: {len(ros)} rows | universe: {int(ros['in_universe'].sum())} "
          f"| drafted: {int(ros['drafted'].sum())}")

    # 2) id crosswalks (keystone combine join, UDFA combine, age) -----------
    ros = ids.attach_combine(ros)
    ros = features.attach_udfa_combine(ros)
    ros = ids.attach_draft_picks(ros)
    print(f"Combine attached: {int(ros['has_combine'].sum())} | "
          f"cfb_id anchor: {int(ros['has_cfb_id'].sum())} | "
          f"age present: {int(pd.to_numeric(ros['age_at_draft'], errors='coerce').notna().sum())}")

    # 3) CFBD ingestion (cached) --------------------------------------------
    key = read_cfbd_key()
    if not key:
        raise SystemExit("CFBD_API_KEY missing (env or .env). Cannot pull college data.")
    print("CFBD pulls (cached to data/raw/cfbd, compacted to data/interim) ...")
    pstats   = cfbd.load_player_season(key)
    team_tot = cfbd.team_season_totals(pstats)
    rec      = cfbd.load_recruiting(key)
    ctx      = cfbd.load_team_context(key)

    # 4) feature families ----------------------------------------------------
    ros = features.build_athletic(ros)
    best, prod_seasons = features.match_production(ros, pstats)
    ros = features.build_production(ros, best, prod_seasons, team_tot)
    ros = features.match_recruiting(ros, rec)
    ros = features.attach_school_context(ros, ctx)
    print(f"Production matched: {int(ros['prod_match'].sum())} | "
          f"recruiting: {int(ros['has_recruiting'].sum())} | "
          f"school ctx: {int(ros['has_school_context'].sum())}")

    # 5) persist feature table + manifest -----------------------------------
    ros = ros.loc[:, ~ros.columns.duplicated()]
    ros.to_csv(config.FEATURE_TABLE_CSV, index=False)         # canonical, always
    try:
        ros.to_parquet(config.FEATURE_TABLE, index=False)     # nicety; don't fail the run
    except Exception as e:
        print(f"  (parquet skipped: {e})")

    manifest = {
        "model_version": config.MODEL_VERSION,
        "built_utc": dt.datetime.utcnow().isoformat() + "Z",
        "code_hash": _hash_pkg(),
        "rows": int(len(ros)),
        "universe_n": int(ros["in_universe"].sum()),
        "drafted": int(ros["drafted"].sum()),
        "inputs": {
            "roster": "coverage/index.html (const D)",
            "combine": "coverage/combine.csv",
            "draft_picks": config.DRAFT_PICKS_URL,
            "cfbd_stats_years": [config.CFBD_STATS_YEARS[0], config.CFBD_STATS_YEARS[-1]],
            "cfbd_recruit_years": [config.CFBD_RECRUIT_YEARS[0], config.CFBD_RECRUIT_YEARS[-1]],
        },
        "point_in_time_rule": "college features capped at draft_year-1; combine pre-draft",
        "universe_rule": "all drafted + undrafted with career AV>0; OTH dropped",
        "target_default": "within-(year,position-group) career-AV percentile, mid-rank",
    }
    with open(config.MANIFEST, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    # 6) QA report -----------------------------------------------------------
    # CFBD player-season density by season mechanically caps production coverage,
    # so surface it in the report (final pre-draft season = draft_year-1).
    if len(pstats):
        season_cov = (pstats.groupby("season").size()
                      .reindex(config.CFBD_STATS_YEARS, fill_value=0)
                      .astype(int).to_dict())
        season_cov = {int(k): int(v) for k, v in season_cov.items()}
    else:
        season_cov = {}
    rep = qa_report.emit(ros, extras={"cfbd_season_coverage": season_cov})
    print("\n" + qa_report.to_markdown(rep))

    print("\n" + "=" * 72)
    print("PAUSED — feature table + QA report written. NO stage-two training run.")
    print(f"  features: {config.FEATURE_TABLE}")
    print(f"  QA (md):  {config.QA_REPORT_MD}")
    print(f"  QA (json):{config.QA_REPORT_JSON}")
    print(f"  manifest: {config.MANIFEST}")
    print("Next (Step 12, after you set the training-window start year): train")
    print("stage-two, recalibrate (isotonic, replacing global x3.5), walk-forward.")
    print("=" * 72)


if __name__ == "__main__":
    main()

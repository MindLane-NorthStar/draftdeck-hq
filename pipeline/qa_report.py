"""QA coverage report — the Stage-A-style deliverable for Phase 7b (Step 11 gate).

Reports the per-pillar match rate broken out by draft year, position group, and
round, plus per-feature fill rates, over the **supervised training universe**
(which collapses to drafted-only with this handoff — see the universe note). It
also surfaces (a) the CFBD player-season coverage-by-season that mechanically
drives where college production becomes dense, (b) UDFA feature-readiness for
when a PFR snaps/AV ingest lands, and (c) data-freshness flags. It does NOT train
anything — it finalizes the training-window start year and then PAUSES.

Denominator policy: the headline by-year / by-group / by-round tables use the
DRAFTED players (the supervised universe). Reporting over the full roster mixes
in the year-varying UDFA bulge (e.g. 2015's 731 rows) and silently deflates the
combine / cfb_id / age columns, obscuring the training-window signal. UDFA
coverage is reported separately so it is visible without muddying the primaries.
"""
from __future__ import annotations
import json
import pandas as pd

from . import config

PILLARS = [
    ("combine",         "has_combine"),          # athletic profile
    ("cfb_id_anchor",   "has_cfb_id"),           # guaranteed college page
    ("cfbd_match",      "prod_match"),            # anchored to a CFBD player-season
    ("cfbd_production", "has_cfbd_production"),   # has position box stats (OL excluded by design)
    ("recruiting",      "has_recruiting"),
    ("school_context",  "has_school_context"),
]

# Stage A drafted-denominator anchors (spec 7b) to reconcile the headline against.
STAGE_A_ANCHORS = {
    "combine": 83.0,           # athletic profile, drafted
    "cfb_id_anchor": 73.0,     # cfb_id present, drafted
    # name+school sampled probe of a SINGLE prior season: 2014->52, 2019->78, 2023->75
    "cfbd_match_by_year": {2014: 52.0, 2019: 78.0, 2023: 75.0},
}

# General (non-production) feature fills, reported over the drafted universe.
FILL_FEATURES = [
    "ht", "wt", "forty", "forty_filled", "athletic_composite", "n_drills_present",
    "stars", "rating", "ranking", "sp_rating", "srs_rating", "conference", "is_fbs",
    "age_at_draft", "outcome_pct_byposition",
]
# Production fills, reported over the prod-matched drafted subset (position-specific).
PROD_FILL_FEATURES = [
    "car_passing_YDS", "car_rushing_YDS", "car_receiving_YDS",
    "car_defensive_TOT", "car_defensive_SACKS",
    "fin_passing_YDS", "fin_rushing_YDS", "fin_receiving_YDS", "fin_defensive_TOT",
    "dominator_rec", "dominator_rush", "rec_yd_share", "rush_yd_share",
]
UDFA_PILLARS = ["combine", "cfbd_match", "cfbd_production", "recruiting", "school_context"]


def _rate_table(df, by):
    rows = []
    for keyval, sub in df.groupby(by, observed=True, dropna=False):
        rec = {by: ("UDFA" if pd.isna(keyval) else keyval), "n": len(sub)}
        for label, col in PILLARS:
            rec[label] = round(float(sub[col].mean()) * 100, 1) if col in sub else None
        rows.append(rec)
    return rows


def _freshness_flags(drafted: pd.DataFrame) -> list:
    """Auto-detect classes whose athletic pillar is missing despite a college
    join — i.e. nflverse hasn't backfilled draft_year/draft_ovr yet."""
    flags = []
    for yr in sorted(drafted["year"].unique()):
        sub = drafted[drafted["year"] == yr]
        cmb = float(sub["has_combine"].mean())
        match = float(sub["prod_match"].mean())
        if cmb < 0.30 and match > 0.50:
            flags.append(
                f"draft {int(yr)}: combine {cmb:.0%} but cfbd_match {match:.0%} — "
                "the nflverse combine release has not backfilled draft_year/draft_ovr "
                "for this class yet, so the (year,pick) keystone finds no combine row. "
                "The class DID join on the CFBD side; the athletic pillar returns once "
                "nflverse updates (or via a name+season combine fallback). NOT a silent drop.")
    return flags


def build(df: pd.DataFrame, extras: dict | None = None) -> dict:
    extras = extras or {}
    no_oth = df[~df["grp"].isin(config.DROP_GROUPS)].copy()
    drafted = no_oth[no_oth["drafted"]].copy()        # supervised training universe
    udfa    = no_oth[~no_oth["drafted"]].copy()       # features-only (no AV in handoff)
    drafted["round_lbl"] = drafted["round"].apply(
        lambda r: f"R{int(r)}" if pd.notna(r) else "UDFA")

    carav = pd.to_numeric(df["carav"], errors="coerce")
    udfa_mask = ~df["drafted"]

    report = {
        "total_rows": int(len(df)),
        "report_scope_n": int(len(no_oth)),
        "training_universe_n": int(df["in_universe"].sum()),
        "n_drafted": int(len(drafted)),
        "n_udfa_features_only": int(len(udfa)),
        "universe_note": (
            "Universe rule (spec 3.10) = all drafted + UDFAs with >=1 NFL snap. "
            "The handoff carries NO career-AV/snap signal for undrafted players "
            f"(all {int((udfa_mask & (carav == 0)).sum())} undrafted carav==0, "
            f"{int((udfa_mask & carav.isna()).sum())} null), so the UDFA-with-snap "
            "branch matches 0 players and the supervised universe collapses to "
            "drafted-only. Including UDFAs as a training TARGET is BLOCKED pending a "
            "PFR snaps/AV ingest (Track-2 data item). UDFA *features* are assembled "
            "and reported under 'UDFA feature-readiness' so they are ready when that lands."),
        "method_note": (
            "cfbd_match here = matched to a CFBD player-season anywhere in the "
            f"point-in-time window [draft_year-{config.COLLEGE_CAREER_WINDOW}, "
            "draft_year-1], preferring a school match but accepting name-only. Stage A "
            "probed a SINGLE prior season with name+school, so pipeline rates are "
            "expectedly higher than the Stage A anchors — not inflation. cfbd_production "
            "additionally requires position-appropriate box stats and excludes OL by "
            "design (spec 7b.2)."),
        "cfbd_season_coverage": extras.get("cfbd_season_coverage"),
        "overall_drafted": {label: round(float(drafted[col].mean()) * 100, 1)
                            for label, col in PILLARS if col in drafted},
        "stage_a_anchors": STAGE_A_ANCHORS,
        "by_year":  _rate_table(drafted, "year"),
        "by_group": _rate_table(drafted, "grp"),
        "by_round": _rate_table(drafted, "round_lbl"),
        "fill_rates_drafted": {f: round(float(drafted[f].notna().mean()) * 100, 1)
                               for f in FILL_FEATURES if f in drafted},
        "production_fill_matched": _prod_fill(drafted),
        "udfa_readiness": _udfa_readiness(udfa),
        "production_by_year_group": _prod_year_group(drafted),
        "data_freshness_flags": _freshness_flags(drafted),
    }
    return report


def _prod_fill(drafted: pd.DataFrame) -> dict:
    matched = drafted[drafted["prod_match"]] if "prod_match" in drafted else drafted.iloc[0:0]
    n = int(len(matched))
    return {
        "_denominator_n_matched": n,
        **{f: round(float(matched[f].notna().mean()) * 100, 1)
           for f in PROD_FILL_FEATURES if f in matched and n}
    }


def _udfa_readiness(udfa: pd.DataFrame) -> dict:
    n = int(len(udfa))
    cols = {label: col for label, col in PILLARS}
    return {"n": n, **{label: round(float(udfa[cols[label]].mean()) * 100, 1)
                       for label in UDFA_PILLARS if cols[label] in udfa and n}}


def _prod_year_group(uni):
    out = {}
    for (yr, grp), sub in uni.groupby(["year", "grp"], observed=True):
        out.setdefault(int(yr), {})[grp] = round(float(sub["has_cfbd_production"].mean()) * 100, 1)
    return out


def _fmt_table(rows, key, cols):
    head = f"| {key} | n | " + " | ".join(cols) + " |"
    sep  = "|" + "---|" * (len(cols) + 2)
    body = []
    for r in rows:
        cells = " | ".join(f"{r.get(c, ''):.1f}" if isinstance(r.get(c), (int, float))
                           and c not in (key, "n") else str(r.get(c, "")) for c in cols)
        body.append(f"| {r[key]} | {r['n']} | {cells} |")
    return "\n".join([head, sep] + body)


def _season_cov_table(cov: dict) -> str:
    if not cov:
        return "_(CFBD season coverage not supplied.)_"
    lines = ["| season | player-season rows | tier |", "|---|---:|---|"]
    for s in sorted(cov):
        n = cov[s]
        tier = ("empty" if n == 0 else "sparse" if n < 3000
                else "FBS-regulars" if n < 8000 else "dense (full rosters)")
        lines.append(f"| {s} | {n:,} | {tier} |")
    return "\n".join(lines)


def to_markdown(rep: dict) -> str:
    pcols = [p[0] for p in PILLARS]
    L = ["# DraftDeck HQ — Phase 7b Feature-Coverage QA Report", ""]
    L.append("> **Gate state: PAUSED before stage-two training (Step 11).** This "
             "report finalizes the training-window start year. No model has been fit.")
    L.append("")
    L.append(f"Roster rows: **{rep['total_rows']:,}** · report scope (minus OTH): "
             f"**{rep['report_scope_n']:,}** · supervised training universe: "
             f"**{rep['training_universe_n']:,}** (drafted-only).")
    L.append(f"Headline tables below are over the **{rep['n_drafted']:,} drafted** "
             f"players; **{rep['n_udfa_features_only']:,} UDFA** rows have features "
             "assembled but no training target (see readiness section).")
    L.append("")
    L.append("> **Universe note.** " + rep["universe_note"])
    L.append("")
    L.append("> **Method note.** " + rep["method_note"])
    L.append("")

    # data-freshness flags
    if rep["data_freshness_flags"]:
        L.append("## (!) Data-freshness flags\n")
        for f in rep["data_freshness_flags"]:
            L.append(f"- {f}")
        L.append("")

    # overall drafted + Stage A reconciliation
    L.append("## Overall pillar match rate (drafted) + Stage A reconciliation\n")
    do = rep["overall_drafted"]
    sa = rep["stage_a_anchors"]
    L.append("| pillar | this run (drafted) | Stage A |")
    L.append("|---|---:|---:|")
    L.append(f"| combine | {do.get('combine')}% | {sa['combine']}% |")
    L.append(f"| cfb_id_anchor | {do.get('cfb_id_anchor')}% | {sa['cfb_id_anchor']}% |")
    L.append(f"| cfbd_match | {do.get('cfbd_match')}% | (single-season probe; see method note) |")
    L.append(f"| cfbd_production | {do.get('cfbd_production')}% | — (OL excluded by design) |")
    L.append(f"| recruiting | {do.get('recruiting')}% | — |")
    L.append(f"| school_context | {do.get('school_context')}% | — |")
    by_year_map = {r["year"]: r for r in rep["by_year"]}
    L.append("")
    L.append("Single-season probe tie-out (pipeline uses a multi-season window, so >=):")
    for yr, anchor in sa["cfbd_match_by_year"].items():
        got = by_year_map.get(yr, {}).get("cfbd_match")
        L.append(f"- draft {yr}: cfbd_match **{got}%** vs Stage A name+school {anchor}%")
    L.append("")

    # CFBD season coverage — the mechanism behind the production cliff
    L.append("## CFBD player-season coverage by season — *the production-density driver*\n")
    L.append("College production can only be as dense as CFBD's player-season data. "
             "A player's final pre-draft season is `draft_year-1`, so a season's "
             "density caps the production coverage of the class drafted the next year.\n")
    L.append(_season_cov_table(rep["cfbd_season_coverage"]))
    L.append("")

    # primary breakdowns
    L.append("## Pillar match rate by DRAFT YEAR (drafted) — *the training-window finder*\n")
    L.append("Watch `cfbd_production`: it steps from ~29% (2010–2016) to ~78% at "
             "**draft 2017** (CFBD season 2016, when coverage went full-roster).\n")
    L.append(_fmt_table(rep["by_year"], "year", pcols))
    L.append("\n## Pillar match rate by POSITION GROUP (drafted)\n")
    L.append("OL `cfbd_production` is ~0 **by design** (spec 7b.2: no box stats "
             "expected; OL lean on recruiting + school context + age).\n")
    L.append(_fmt_table(rep["by_group"], "grp", pcols))
    L.append("\n## Pillar match rate by ROUND (drafted: R1–R7)\n")
    L.append(_fmt_table(rep["by_round"], "round_lbl", pcols))

    # fills
    L.append("\n## Per-feature fill rate — general (% non-null over drafted universe)\n")
    for f, v in rep["fill_rates_drafted"].items():
        L.append(f"- `{f}`: {v}%")
    pf = rep["production_fill_matched"]
    L.append(f"\n## Production-feature fill rate (% non-null over "
             f"{pf.get('_denominator_n_matched', 0):,} CFBD-matched drafted players)\n")
    L.append("_Columns are position-specific by design — e.g. passing yards exist "
             "only for QBs, defensive tackles only for defenders._\n")
    for f, v in pf.items():
        if f != "_denominator_n_matched":
            L.append(f"- `{f}`: {v}%")

    # UDFA readiness
    ur = rep["udfa_readiness"]
    L.append(f"\n## UDFA feature-readiness ({ur.get('n', 0):,} undrafted rows, "
             "features-only — blocked from training pending PFR AV)\n")
    for label in UDFA_PILLARS:
        if label in ur:
            L.append(f"- `{label}`: {ur[label]}%")
    L.append("")

    L.append("## Recommendation to finalize the training window\n")
    L.append("- **Production density** (the binding pillar) reaches its full-roster "
             "regime at **draft year 2017** (CFBD season 2016). 2010–2016 is a usable "
             "but thinner middle tier (~60% match / ~29% box production, FBS regulars "
             "only); pre-2010 has effectively no CFBD production.\n"
             "- **Athletic + recruiting + school context** are dense well before that, "
             "so production sets the floor.\n"
             "- Suggested options for the operator: a **dense window 2017–2022** "
             "(full-roster production, mature outcomes) — tighter than the provisional "
             "2014–2022 — or **2014–2022 with a production-density flag** for 2014–2016. "
             "Score all classes 2000–2026; 2026 athletics await the nflverse backfill.\n"
             "- **No training has run.** Awaiting operator sign-off on the start year.")
    L.append("")
    return "\n".join(L)


def emit(df: pd.DataFrame, extras: dict | None = None) -> dict:
    rep = build(df, extras)
    with open(config.QA_REPORT_JSON, "w", encoding="utf-8") as fh:
        json.dump(rep, fh, indent=2, default=str)
    md = to_markdown(rep)
    with open(config.QA_REPORT_MD, "w", encoding="utf-8") as fh:
        fh.write(md)
    return rep

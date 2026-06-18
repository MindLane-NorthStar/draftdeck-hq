#!/usr/bin/env python3
"""
APEX feature-coverage diagnostic
================================================================================
Measures how much of the three feature pillars you can actually recover for the
10,398 players in the v1 APEX board, BEFORE anyone writes pipeline code.

Pillars probed:
  1. ATHLETIC PROFILE  -> nflverse combine (free, no key, since 2000)
  2. COLLEGE ANCHOR    -> cfb_id that combine already provides (free lower bound)
  3. COLLEGE PRODUCTION-> CollegeFootballData (CFBD) sampled probe (optional, key)
  4. UDFA FALLBACK     -> name-based match of undrafted players to combine

--------------------------------------------------------------------------------
HOW TO RUN (in Claude Code, or any terminal on a machine with normal internet):

  1. Put this file in the SAME folder as your v1 `index.html`.
  2. Install deps:        pip install pandas requests
  3. (optional) CFBD key: get a FREE key at https://collegefootballdata.com/key
                          then:  export CFBD_API_KEY="your-key-here"   (mac/linux)
                                 setx  CFBD_API_KEY "your-key-here"     (windows)
  4. Run:                 python apex_feature_coverage.py
  5. Paste the "=== PASTE THIS BACK ===" block to me.

No key? The script still runs and gives you pillars 1, 2, and 4. Only the live
CFBD college-production sample (pillar 3) is skipped.
--------------------------------------------------------------------------------
"""

import os, re, json, sys, unicodedata
import pandas as pd
import requests

ROSTER_FILE   = "index.html"
COMBINE_URL   = "https://github.com/nflverse/nflverse-data/releases/download/combine/combine.csv"
CFBD_KEY      = os.environ.get("CFBD_API_KEY", "").strip()
CFBD_SAMPLE_DRAFT_YEARS = [2014, 2019, 2023]   # we probe the PRIOR college season of each
OUT_CSV       = "feature_availability.csv"

# --- school aliases: our PFR-style names -> CFBD/common names (extend as needed) ---
SCHOOL_ALIASES = {
    "southern california": "usc", "ole miss": "mississippi", "pitt": "pittsburgh",
    "miami fl": "miami", "miami oh": "miami ohio", "texas am": "texas a&m",
    "louisiana state": "lsu", "central florida": "ucf", "brigham young": "byu",
    "nc state": "north carolina state", "uconn": "connecticut",
}

def norm_name(s):
    if not isinstance(s, str): return ""
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = s.lower()
    s = re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", "", s)
    s = re.sub(r"[^a-z ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()

def norm_school(s):
    if not isinstance(s, str): return ""
    s = re.sub(r"\s*\([^)]*\)", "", s)          # strip "(WV)", "(FL)" etc.
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z& ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return SCHOOL_ALIASES.get(s, s)

# ---------------------------------------------------------------- load roster ---
if not os.path.exists(ROSTER_FILE):
    sys.exit(f"ERROR: '{ROSTER_FILE}' not found. Put this script in the same folder "
             f"as your v1 index.html (or edit ROSTER_FILE at the top).")

D = None
for line in open(ROSTER_FILE, encoding="utf-8"):
    if line.lstrip().startswith("const D="):
        D = json.loads(line.split("const D=", 1)[1].rstrip().rstrip(";"))
        break
if D is None:
    sys.exit("ERROR: could not find the 'const D=[...]' data array in index.html.")

cols = ["year","player","pos","grp","college","pick","round",
        "carav","actual","read","market","resid","edge"]
ros = pd.DataFrame(D, columns=cols)
ros["rid"]      = range(len(ros))           # stable per-player id (survives the merge)
ros["name_n"]   = ros["player"].map(norm_name)
ros["school_n"] = ros["college"].map(norm_school)
ros["era"] = pd.cut(ros["year"], [1999,2006,2014,2026],
                    labels=["2000-06","2007-14","2015-26"])
drafted = ros[ros["pick"].notna()].copy()
udfa    = ros[ros["pick"].isna()].copy()

print(f"Roster loaded: {len(ros)} players  |  drafted {len(drafted)}  |  undrafted {len(udfa)}")

# ------------------------------------------------------------- pull combine -----
print("Downloading nflverse combine (free, since 2000)...")
try:
    r = requests.get(COMBINE_URL, timeout=60); r.raise_for_status()
    open("combine.csv","wb").write(r.content)
    cmb = pd.read_csv("combine.csv")
except Exception as e:
    sys.exit(f"ERROR pulling combine file: {e}\n"
             f"(This needs normal internet. If you're in a restricted sandbox, "
             f"run it on your own machine instead.)")
cmb.columns = [c.lower() for c in cmb.columns]
cmb["name_n"]   = cmb.get("player_name","").map(norm_name)
cmb["school_n"] = cmb.get("school","").map(norm_school)
MEAS = [c for c in ["ht","wt","forty","bench","vertical","broad_jump","cone","shuttle"]
        if c in cmb.columns]
ID_COLS = [c for c in ["pfr_id","cfb_id"] if c in cmb.columns]

# --------------------------------- PILLAR 1: athletic profile (exact pick join) -
# pick is unique within a draft year -> clean exact join, no fuzzy matching.
key_cols = ["draft_year","draft_ovr"]
if not all(c in cmb.columns for c in key_cols):
    sys.exit(f"ERROR: combine file missing {key_cols}. Columns: {list(cmb.columns)}")
m = drafted.merge(cmb, left_on=["year","pick"], right_on=key_cols,
                  how="left", suffixes=("","_cmb"))
# (year,pick) is unique for all but ~2 slots that are mis-coded in the v1 data with
# two players sharing a pick. Disambiguate those by name and force one row per player.
cmb_name = m["name_n_cmb"] if "name_n_cmb" in m.columns else pd.Series([None]*len(m), index=m.index)
m["name_match"] = m["name_n"] == cmb_name
m["dup_slot"]   = m.duplicated(["year","pick"], keep=False)
m = (m.sort_values("name_match", ascending=False, kind="stable")
       .drop_duplicates("rid", keep="first"))
has_id = "pfr_id" in m.columns
m["has_combine"] = (m["pfr_id"].notna() if has_id else m[MEAS].notna().any(axis=1)) \
                   & ~(m["dup_slot"] & ~m["name_match"])

def rate(df, col="has_combine"): return f"{df[col].mean():.0%}" if len(df) else "  -"

print("\n" + "="*70)
print("PILLAR 1 - ATHLETIC PROFILE  (combine match, drafted players)")
print("="*70)
print(f"Overall drafted match: {rate(m)}  (n={len(m)})")
print("\nBy era:")
for e, sub in m.groupby("era", observed=True):
    print(f"  {e}: {rate(sub):>4}  (n={len(sub)})")
print("\nBy round:")
for rd, sub in m.groupby("round"):
    print(f"  R{int(rd)}: {rate(sub):>4}  (n={len(sub)})")
print("\nBy position group:")
for g, sub in m.groupby("grp"):
    print(f"  {g:<4}: {rate(sub):>4}  (n={len(sub)})")
print("\nMeasurable completeness (among matched combine rows):")
matched = m[m["has_combine"]]
for c in MEAS:
    fill = matched[c].notna().mean() if len(matched) else 0
    print(f"  {c:<11}: {fill:.0%} present")

# --------------------------------- PILLAR 2: free college anchor (cfb_id) -------
print("\n" + "="*70)
print("PILLAR 2 - COLLEGE ANCHOR  (cfb_id already in combine = free lower bound)")
print("="*70)
if "cfb_id" in m:
    m["has_cfb_id"] = m["cfb_id"].notna()
    print(f"Drafted players with a college-stats id (cfb_id): {rate(m,'has_cfb_id')} (n={len(m)})")
    print("  -> these have a guaranteed sports-reference college page to join CFBD against.")
else:
    m["has_cfb_id"] = False
    print("combine file has no cfb_id column on this release.")

# --------------------------------- PILLAR 4: UDFA fallback to combine -----------
print("\n" + "="*70)
print("PILLAR 4 - UDFA FALLBACK  (undrafted players matched to combine by name+year)")
print("="*70)
cmb_key = {}
for _, row in cmb.iterrows():
    cmb_key.setdefault((row["name_n"], row.get("season")), True)
def udfa_hit(r):
    return (r["name_n"], r["year"]) in cmb_key
udfa = udfa.copy()
udfa["has_combine"] = udfa.apply(udfa_hit, axis=1)
print(f"Undrafted with combine measurables: {rate(udfa)} (n={len(udfa)})")
print("  (Low is expected - most UDFAs aren't invited. Their COLLEGE production,")
print("   not athletic testing, is the recoverable pillar - see CFBD below.)")

# --------------------------------- PILLAR 3: CFBD college-production probe -------
print("\n" + "="*70)
print("PILLAR 3 - COLLEGE PRODUCTION  (CFBD sampled probe)")
print("="*70)
if not CFBD_KEY:
    print("SKIPPED - no CFBD_API_KEY set. Get a free key at")
    print("  https://collegefootballdata.com/key  then re-run with it exported.")
else:
    hdr = {"Authorization": f"Bearer {CFBD_KEY}"}
    for dy in CFBD_SAMPLE_DRAFT_YEARS:
        cy = dy - 1                      # final college season ~ draft year - 1
        try:
            resp = requests.get("https://api.collegefootballdata.com/stats/player/season",
                                params={"year": cy}, headers=hdr, timeout=60)
            if resp.status_code != 200:
                print(f"  CFBD {cy}: HTTP {resp.status_code} ({resp.text[:80]}) - skipping")
                continue
            rows = resp.json()
            # defensive field extraction (schema-tolerant)
            def gv(d, *keys):
                for k in keys:
                    if k in d and d[k] is not None: return d[k]
                return None
            names  = {norm_name(gv(d,"player","playerName","name")) for d in rows}
            nm_sch = {(norm_name(gv(d,"player","playerName","name")),
                       norm_school(gv(d,"team","school"))) for d in rows}
            cohort = ros[ros["year"] == dy]
            name_hit = cohort["name_n"].isin(names).mean()
            both_hit = cohort.apply(lambda r:(r["name_n"],r["school_n"]) in nm_sch, axis=1).mean()
            print(f"  draft {dy} (CFBD {cy}, n={len(cohort)}): "
                  f"name-only {name_hit:.0%}  |  name+school {both_hit:.0%}")
        except Exception as e:
            print(f"  CFBD {cy}: error {e} - skipping")
    print("  (Range = upper bound name-only / lower bound name+school. The gap is")
    print("   the school-name crosswalk work remaining. Production lives in CFBD even")
    print("   for UDFAs who played a covered level.)")

# --------------------------------- write artifact ------------------------------
keep = ["year","player","pos","grp","college","pick","round","has_combine","has_cfb_id"] \
       + [c for c in MEAS if c in m.columns]
out = pd.concat([m.reindex(columns=keep),
                 udfa.assign(has_cfb_id=False).reindex(columns=keep)],
                ignore_index=True)
out.to_csv(OUT_CSV, index=False)

# --------------------------------- pasteable summary ---------------------------
print("\n" + "="*70)
print("=== PASTE THIS BACK ===")
print("="*70)
print(f"players={len(ros)} drafted={len(drafted)} udfa={len(udfa)}")
print(f"combine_drafted_overall={rate(m)}")
print("combine_by_era=" + ", ".join(
    f"{e}:{rate(sub)}" for e,sub in m.groupby('era',observed=True)))
print("combine_by_round=" + ", ".join(
    f"R{int(rd)}:{rate(sub)}" for rd,sub in m.groupby('round')))
print("combine_by_pos=" + ", ".join(
    f"{g}:{rate(sub)}" for g,sub in m.groupby('grp')))
print("measurable_fill=" + ", ".join(
    f"{c}:{matched[c].notna().mean():.0%}" for c in MEAS) if len(matched) else "")
print(f"cfb_id_anchor_drafted={rate(m,'has_cfb_id')}")
print(f"udfa_combine={rate(udfa)}")
print(f"cfbd_probe={'set' if CFBD_KEY else 'skipped (no key)'}")
print(f"artifact_written={OUT_CSV}")
print("="*70)

"""Central configuration for the DraftDeck HQ feature pipeline (Phase 7b).

All paths are resolved relative to the project root so the package works no
matter what the current working directory is. Nothing here reaches the network;
runtime knobs (season ranges, CFBD base URL) live here so the rest of the code
reads as straight-line logic.
"""
from __future__ import annotations
import os

# ---- paths -----------------------------------------------------------------
PKG_DIR  = os.path.dirname(os.path.abspath(__file__))
ROOT     = os.path.dirname(PKG_DIR)                       # project home

COVERAGE_DIR = os.path.join(ROOT, "coverage")
INDEX_HTML   = os.path.join(COVERAGE_DIR, "index.html")   # v1 board (const D)
COMBINE_CSV  = os.path.join(COVERAGE_DIR, "combine.csv")  # already cached in Stage A
ENV_FILE     = os.path.join(ROOT, ".env")                 # holds CFBD_API_KEY (gitignored)

DATA_DIR     = os.path.join(ROOT, "data")
RAW_DIR      = os.path.join(DATA_DIR, "raw")
CFBD_CACHE   = os.path.join(RAW_DIR, "cfbd")              # one JSON per (endpoint, year)
INTERIM_DIR  = os.path.join(DATA_DIR, "interim")
FEATURES_DIR = os.path.join(DATA_DIR, "features")
QA_DIR       = os.path.join(DATA_DIR, "qa")
for _d in (RAW_DIR, CFBD_CACHE, INTERIM_DIR, FEATURES_DIR, QA_DIR):
    os.makedirs(_d, exist_ok=True)

DRAFT_PICKS_CSV = os.path.join(RAW_DIR, "draft_picks.csv")
FEATURE_TABLE   = os.path.join(FEATURES_DIR, "feature_table.parquet")
FEATURE_TABLE_CSV = os.path.join(FEATURES_DIR, "feature_table.csv")
MANIFEST        = os.path.join(DATA_DIR, "manifest.json")
QA_REPORT_MD    = os.path.join(QA_DIR, "qa_coverage_report.md")
QA_REPORT_JSON  = os.path.join(QA_DIR, "qa_coverage_report.json")

# ---- external sources ------------------------------------------------------
CFBD_BASE        = "https://api.collegefootballdata.com"
DRAFT_PICKS_URL  = ("https://github.com/nflverse/nflverse-data/releases/"
                    "download/draft_picks/draft_picks.csv")

# ---- roster field map (const D index -> name), verified in spec section 4 ---
ROSTER_COLS = ["year", "player", "pos", "grp", "college", "pick", "round",
               "carav", "actual", "read", "market", "resid", "edge"]

# Two duplicate draft slots that must collapse to one player each (spec / plan).
DUP_SLOTS = [(2000, 35), (2012, 116)]

# Position groups that are not real evaluation groups (spec 3.11: OTH = 2 null rows).
DROP_GROUPS = {"OTH"}

# ---- point-in-time season windows -----------------------------------------
# CFBD player-season production effectively starts ~2000; pull the full plausible
# range and let the QA report reveal where it becomes dense. A player's college
# stats are HARD-CAPPED at draft_year - 1 (their final pre-draft season) so no
# post-draft information can leak in.
CFBD_STATS_YEARS      = list(range(2000, 2026))   # college seasons 2000..2025
CFBD_RECRUIT_YEARS    = list(range(2000, 2025))   # recruiting classes 2000..2024
CFBD_RATINGS_YEARS    = list(range(2000, 2026))   # SP+/SRS/teams seasons
COLLEGE_CAREER_WINDOW = 6   # look back up to N seasons before the draft for a CFBD career

# ---- CFBD stats we keep when pivoting the long stat table to wide ----------
# category -> [statType, ...]; column becomes f"{category}_{statType}" (sanitised).
KEEP_STATS = {
    "passing":   ["YDS", "TD", "INT", "COMPLETIONS", "ATT", "PCT"],
    "rushing":   ["YDS", "TD", "CAR", "LONG", "YPC"],
    "receiving": ["YDS", "TD", "REC", "LONG", "YPC"],
    "defensive": ["SOLO", "TOT", "TFL", "SACKS", "INT", "PD", "QB HUR"],
    "interceptions": ["INT", "YDS", "TD"],
}

# Position groups whose evaluation has no expected college box production.
# Per the locked plan: do NOT impute zeros for these; lean on recruiting + level.
NO_BOX_GROUPS = {"OL"}

MODEL_VERSION = "pipeline-0.1.0-phase7b"

# ---- stage-two training / validation (Phase 7b Step 12) --------------------
MODEL_DIR       = os.path.join(DATA_DIR, "model")
os.makedirs(MODEL_DIR, exist_ok=True)
SCORES_CSV      = os.path.join(MODEL_DIR, "apex_retrained_scores.csv")
MODEL_CARD_MD   = os.path.join(MODEL_DIR, "model_card.md")
VALIDATION_MD   = os.path.join(QA_DIR, "validation_report.md")
VALIDATION_JSON = os.path.join(QA_DIR, "validation_report.json")

# APEX+ v2 shippable: inherited read for ranking + walk-forward odds/intervals.
ODDS_CSV         = os.path.join(MODEL_DIR, "apex_v2_odds.csv")
CALIB_BANDS_JSON = os.path.join(MODEL_DIR, "calibration_bands.json")
CONFIRM_MD       = os.path.join(QA_DIR, "confirmation_report.md")
CONFIRM_JSON     = os.path.join(QA_DIR, "confirmation_report.json")
# probability thresholds for the tier-odds bars (cumulative P(outcome >= cut))
ODDS_CUTS        = [0.25, 0.50, 0.80]
INTERVAL_BAND    = (0.10, 0.90)   # uncertainty interval = decile-band 10th..90th pct

CURRENT_YEAR     = 2026          # data-as-of; drives outcome-maturity weighting
TRAIN_FULL_MAX   = 2019          # classes <= this train at full weight
TRAIN_MAX        = 2022          # last class included in training (2020-22 down-weighted)
SCORE_MIN, SCORE_MAX = 2000, 2026   # score every class in this range
EVAL_MIN, EVAL_MAX   = 2005, 2022   # walk-forward evaluation classes (rho headline)
MATURITY_SEASONS = 7             # seasons of career to count an outcome "mature"
RHO_TARGET       = 0.68          # acceptance floor (spec 1.1)

# Tier bands on the within-position outcome percentile (lower edge inclusive).
TIER_CUTS = [("Minimal", 0.0), ("Contributor", 0.25), ("Starter", 0.50), ("Star", 0.80)]
STARTER_THRESHOLD = 0.50         # binary band for the Brier headline ("starter or better")
# Era breakout for the retrained-vs-inherited delta.
ERA_BINS = [("pre-2010", 0, 2009), ("2010-2016", 2010, 2016), ("2017+", 2017, 9999)]

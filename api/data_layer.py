"""Read-only data layer for DraftDeck HQ APEX+ v2.

Loads the FROZEN model artifacts from data/model/ (authoritative) and enriches
them with display fields from the read-only feature table. NOTHING here writes
to or runs anything in pipeline/ or data/ — it only reads.

Canonical records conform to web/src/contract/player.schema.json.
"""
from __future__ import annotations
import os, json, math
import datetime as dt
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(ROOT, "data", "model")
ODDS_CSV  = os.path.join(MODEL_DIR, "apex_v2_odds.csv")
CALIB_JSON = os.path.join(MODEL_DIR, "calibration_bands.json")
MODEL_CARD = os.path.join(MODEL_DIR, "model_card.md")
FEATURE_CSV = os.path.join(ROOT, "data", "features", "feature_table.csv")
MANIFEST = os.path.join(ROOT, "data", "manifest.json")

# career-maturity bands (drive interval-widening copy; Spec 7b/9.4)
SETTLED_MAX, MATURING_MAX = 2019, 2022


def _f(x):
    """JSON-safe float: NaN/inf -> None."""
    if x is None:
        return None
    try:
        xf = float(x)
    except (TypeError, ValueError):
        return None
    return None if (math.isnan(xf) or math.isinf(xf)) else round(xf, 6)


def _i(x):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return None
    try:
        return int(x)
    except (TypeError, ValueError):
        return None


def _model_version() -> str:
    try:
        for line in open(MODEL_CARD, encoding="utf-8"):
            if "Model version" in line:
                return line.split(":", 1)[1].strip().strip("*").strip()
    except OSError:
        pass
    return "unknown"


def _data_as_of() -> str:
    try:
        m = json.load(open(MANIFEST, encoding="utf-8"))
        if m.get("built_utc"):
            return str(m["built_utc"])[:10]
    except (OSError, ValueError):
        pass
    # fall back to the odds file's mtime (artifacts are frozen)
    try:
        return dt.date.fromtimestamp(os.path.getmtime(ODDS_CSV)).isoformat()
    except OSError:
        return dt.date.today().isoformat()


class Store:
    """Loads once, serves canonical records + meta + calibration."""

    def __init__(self) -> None:
        self.model_version = _model_version()
        self.data_as_of = _data_as_of()
        self.calibration = json.load(open(CALIB_JSON, encoding="utf-8"))
        self._build()

    # ---------------------------------------------------------------- build ---
    def _build(self) -> None:
        odds = pd.read_csv(ODDS_CSV).set_index("rid")
        ft = pd.read_csv(FEATURE_CSV, low_memory=False).set_index("rid")

        read_raw = pd.to_numeric(ft["read"], errors="coerce")
        self.read_min, self.read_max = float(read_raw.min()), float(read_raw.max())
        span = (self.read_max - self.read_min) or 1.0

        # a class's draft is "held" if any of its players have a pick (data-driven
        # replacement for the dead v1 year>=2027 flag).
        held_by_year = (ft.assign(_pick=pd.to_numeric(ft["pick"], errors="coerce"))
                        .groupby("year")["_pick"].apply(lambda s: bool(s.notna().any())))

        records = []
        for rid, frow in ft.iterrows():
            year = _i(frow["year"])
            drafted = bool(frow["drafted"])
            orow = odds.loc[rid] if rid in odds.index else None

            if orow is not None:                       # drafted: authoritative APEX+ v2
                read_score = _f(orow["read_norm"])
                read_basis = "read_norm"
                apex_v2 = _f(orow["apex_v2"])
                lo, hi = _f(orow["apex_v2_lo"]), _f(orow["apex_v2_hi"])
                odds_obj = {
                    "minimal": _f(orow["p_minimal"]),
                    "contributor": _f(orow["p_contributor"]),
                    "starter": _f(orow["p_starter"]),
                    "star": _f(orow["p_star"]),
                }
                tier = orow["tier"] if isinstance(orow["tier"], str) else None
                actual = _f(orow["y"])
                # Pick Value (market_ref) and Value vs Pick (edge) are filled from the
                # rebuilt market curve by decision.attach_market once the curve exists,
                # so the board, the card, and the what-if slider all use ONE reference.
                market_ref = None
                edge = None
                lean = None
            else:                                       # undrafted/pre-draft state
                rr = _f(frow.get("read"))
                read_score = (round(min(1.0, max(0.0, (rr - self.read_min) / span)), 6)
                              if rr is not None else None)
                read_basis = "read_minmax"
                apex_v2 = lo = hi = odds_obj = tier = actual = None
                market_ref = None                        # no slot -> no Pick Value
                edge = None
                lean = _f(read_score - 0.5) if read_score is not None else None

            maturity = ("settled" if year is not None and year <= SETTLED_MAX else
                        "maturing" if year is not None and year <= MATURING_MAX else
                        "in_progress")

            records.append({
                "player_id": _i(rid),
                "name": frow["player"],
                "college": frow.get("college") if isinstance(frow.get("college"), str) else None,
                "position_raw": frow.get("pos") if isinstance(frow.get("pos"), str) else None,
                "position_group": frow["grp"],
                "draft_year": year,
                "draft_held": bool(held_by_year.get(year, False)),
                "status": "drafted" if drafted else "undrafted",
                "pick": _i(frow.get("pick")),
                "round": _i(frow.get("round")),
                "read_score": read_score,
                "read_basis": read_basis,
                "apex_v2": apex_v2,
                "apex_v2_lo": lo,
                "apex_v2_hi": hi,
                "odds": odds_obj,
                "tier": tier,
                "actual_pct": actual,
                "edge_vs_market": edge,
                "lean_vs_class": lean,
                "market_ref": market_ref,
                "career_maturity": maturity,
                "model_version": self.model_version,
                "data_as_of": self.data_as_of,
            })

        # drop the OTH junk group (Spec 3.11) defensively
        self.players = [r for r in records if r["position_group"] != "OTH"]
        # Section 6 decision layer: computes replacement levels + market curve etc.
        # and attaches vor/replacement onto each drafted record (read-only math).
        from . import decision
        self.decision = decision.build_payload(self.players)
        self.by_id = {r["player_id"]: r for r in self.players}
        self._meta = self._make_meta()

    # ----------------------------------------------------------------- meta ---
    def _make_meta(self) -> dict:
        P = self.players
        drafted = [r for r in P if r["status"] == "drafted"]
        undrafted = [r for r in P if r["status"] == "undrafted"]
        by_mat = lambda m: sum(1 for r in P if r["career_maturity"] == m)
        by_year = {}
        for r in P:
            by_year[str(r["draft_year"])] = by_year.get(str(r["draft_year"]), 0) + 1

        in_prog = by_mat("in_progress")
        coverage = (
            f"{len(drafted):,} drafted players carry a DraftDeck Grade across "
            f"{min(int(y) for y in by_year):.0f}–{max(int(y) for y in by_year):.0f}; "
            f"{len(undrafted):,} undrafted shown without a calibrated grade "
            f"(drafted players only). {in_prog:,} in-progress careers (2023+) "
            f"carry widened confidence ranges.")

        tier_cuts = self.calibration.get("tier_cuts", [])
        tiers = [{"name": t[0], "lower": t[1]} for t in tier_cuts]

        return {
            "model_version": self.model_version,
            "data_as_of": self.data_as_of,
            "counts": {
                "total": len(P),
                "drafted": len(drafted),
                "undrafted": len(undrafted),
                "settled": by_mat("settled"),
                "maturing": by_mat("maturing"),
                "in_progress": in_prog,
                "by_year": by_year,
            },
            "coverage_copy": coverage,
            "tiers": tiers,
            "odds_cuts": self.calibration.get("odds_cuts", []),
            "read_bounds": {"min": round(self.read_min, 4), "max": round(self.read_max, 4)},
            "notes": {
                "ranking": "Ranking signal in [0,1]; public data cannot beat it, so it is kept as the ranking engine.",
                "odds": "Walk-forward isotonic calibration; replaces the older leaky bands (reliability err ~0.008).",
                "grade": "Calibrated expected within-position percentile with a confidence range.",
                "pick_value": "Stage-1 reference curve only; never blended into the grade.",
                "value_vs_pick": "Grade minus Pick Value; reference delta, never ranked or co-sorted with the pre-draft lean.",
                "status": "Grades validated walk-forward; the retrain tied the original out-of-time and was NOT swapped.",
            },
        }

    def meta(self) -> dict:
        return self._meta

    def players_payload(self) -> dict:
        return {"meta": self._meta, "players": self.players}

    def player(self, pid: int):
        return self.by_id.get(pid)

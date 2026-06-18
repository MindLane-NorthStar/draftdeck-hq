"""Section 6 decision layer — pure app-layer arithmetic over the FROZEN APEX+ v2
outputs. Reads nothing but the already-loaded records + calibration; never trains
or writes. Every quantity here is reproducible by hand (see __main__ worked
examples) so the UI can show its arithmetic.

Provides:
  - replacement levels (late-Day-3 / undrafted-equivalent) + VOR
  - a rebuilt market curve: expected within-position outcome percentile by pick,
    isotonic non-increasing over settled classes (PAVA, weighted)
  - the classic Jimmy Johnson pick-value chart
  - an analytics / surplus curve derived from the market curve
  - the residual SD used to turn a market expectation into market-implied tier odds
"""
from __future__ import annotations
import math
from statistics import mean, median  # noqa: F401  (median kept for ad-hoc use)

MAXPICK = 262
SETTLED_MAX = 2019
REPLACEMENT_ROUNDS = {6, 7}          # late Day 3 = "freely available" baseline
TIER_CUTS = [0.25, 0.50, 0.80]       # Minimal|Contributor|Starter|Star on outcome pct


# ----------------------------------------------------- weighted isotonic (PAVA)
def _pava_nondecreasing(xs, ys, ws):
    """Pool-Adjacent-Violators for a non-decreasing fit. Returns fitted y per x."""
    vals = list(ys)
    wts = list(ws)
    # each block: [value, weight, count]
    blocks = [[vals[i], wts[i], 1] for i in range(len(vals))]
    i = 0
    while i < len(blocks) - 1:
        if blocks[i][0] > blocks[i + 1][0] + 1e-12:        # violation -> pool
            v0, w0, c0 = blocks[i]
            v1, w1, c1 = blocks[i + 1]
            pooled = (v0 * w0 + v1 * w1) / (w0 + w1)
            blocks[i] = [pooled, w0 + w1, c0 + c1]
            del blocks[i + 1]
            if i > 0:
                i -= 1
        else:
            i += 1
    out, k = [], 0
    for v, _w, c in blocks:
        out.extend([v] * c)
        k += c
    return out


def market_curve(records) -> list[float]:
    """Expected within-position outcome percentile by pick (1..MAXPICK).

    Aggregate settled drafted outcomes (y) per pick, then enforce a monotone
    non-increasing curve via weighted PAVA, then forward-fill any empty picks.
    """
    by_pick: dict[int, list[float]] = {}
    for r in records:
        if (r["status"] == "drafted" and r["career_maturity"] == "settled"
                and r["pick"] is not None and r["actual_pct"] is not None):
            by_pick.setdefault(int(r["pick"]), []).append(r["actual_pct"])

    picks = sorted(by_pick)
    means = [sum(by_pick[p]) / len(by_pick[p]) for p in picks]
    wts = [len(by_pick[p]) for p in picks]
    # PAVA wants non-decreasing; outcome decreases with pick, so fit on negated y.
    fit_neg = _pava_nondecreasing(picks, [-m for m in means], wts)
    fitted = {picks[i]: -fit_neg[i] for i in range(len(picks))}

    curve, last = [], None
    for p in range(1, MAXPICK + 1):
        if p in fitted:
            last = fitted[p]
        curve.append(round(last if last is not None else (curve[-1] if curve else 0.5), 5))
    return curve


def outcome_sd(records, curve) -> float:
    """RMSE of (actual - market_curve(pick)) over settled drafted players — the
    spread used to convert a market expectation into market-implied tier odds."""
    sq, n = 0.0, 0
    for r in records:
        if (r["status"] == "drafted" and r["career_maturity"] == "settled"
                and r["pick"] is not None and r["actual_pct"] is not None):
            resid = r["actual_pct"] - curve[int(r["pick"]) - 1]
            sq += resid * resid
            n += 1
    return round(math.sqrt(sq / n), 5) if n else 0.2


# --------------------------------------------------- replacement levels & VOR ---
def replacement_levels(records) -> dict:
    """Per position group: replacement = MEAN DraftDeck Grade of late-Day-3 (R6-7)
    drafted players — the freely-available / undrafted-equivalent baseline, computed
    independently for EACH group so VOR uses that group's own floor.

    We use the mean, not the median: the isotonic-calibrated grade has only ~72
    distinct values with flat plateaus, so the median R6-7 grade snaps to a shared
    plateau and collapses DB/DT/OL to one identical number. The mean reflects each
    group's distinct R6-7 distribution and differentiates all eight groups."""
    out: dict[str, dict] = {}
    by_grp: dict[str, list[float]] = {}
    for r in records:
        if (r["status"] == "drafted" and r["round"] in REPLACEMENT_ROUNDS
                and r["apex_v2"] is not None):
            by_grp.setdefault(r["position_group"], []).append(r["apex_v2"])
    for g, vals in by_grp.items():
        out[g] = {
            "replacement": round(mean(vals), 5),
            "n": len(vals),
            "rule": "mean DraftDeck Grade of R6-7 picks (late Day 3 / freely available), per group",
        }
    return out


def attach_vor(records, repl: dict) -> None:
    """VOR = apex_v2 - replacement[group]. Mutates records in place (drafted only)."""
    for r in records:
        g = r["position_group"]
        if r["status"] == "drafted" and r["apex_v2"] is not None and g in repl:
            r["replacement"] = repl[g]["replacement"]
            r["vor"] = round(r["apex_v2"] - repl[g]["replacement"], 5)
        else:
            r["replacement"] = None
            r["vor"] = None


def attach_market(records, curve) -> None:
    """Pick Value = the rebuilt market curve at the player's slot (the single,
    transparent market reference — replaces v1's opaque [0.345,0.978] curve, spec
    3.12). Value vs Pick = DraftDeck Grade (apex_v2) − Pick Value, both on the
    within-position outcome-percentile scale, so the subtraction is apples-to-apples
    and ties out by hand. Mutates drafted records in place. Undrafted have no slot,
    so they keep market_ref=None and use lean_vs_class instead (spec 3.4)."""
    for r in records:
        if (r["status"] == "drafted" and r["pick"] is not None
                and r["apex_v2"] is not None):
            mref = curve[int(r["pick"]) - 1]
            r["market_ref"] = round(mref, 5)
            r["edge_vs_market"] = round(r["apex_v2"] - mref, 5)


# ----------------------------------------------------------- pick-value charts --
# Classic Jimmy Johnson chart (picks 1-224, the widely-published table). Picks
# beyond 224 taper to ~1. Units are JJ "points" (pick 1 = 3000).
_JJ_1_224 = [
    3000,2600,2200,1800,1700,1600,1500,1400,1350,1300,1250,1200,1150,1100,1050,1000,
    950,900,875,850,800,780,760,740,720,700,680,660,640,620,600,590,580,560,550,540,
    530,520,510,500,490,480,470,460,450,440,430,420,410,400,390,380,370,360,350,340,
    330,320,310,300,292,284,276,270,265,260,255,250,245,240,235,230,225,220,215,210,
    205,200,195,190,185,180,175,170,165,160,155,150,145,140,136,132,128,124,120,116,
    112,108,104,100,96,92,88,86,84,82,80,78,76,74,72,70,68,66,64,62,60,58,56,54,52,50,
    49.5,49,48.5,48,47.5,47,46.5,46,45.5,45,44.5,44,43.5,43,42.5,42,41.5,41,40.5,40,
    39.5,39,38.5,38,37.5,37,36.5,36,35.5,35,34.5,34,33.5,33,32.5,32,31.5,31,30.6,30.2,
    29.8,29.4,29,28.6,28.2,27.8,27.4,27,26.6,26.2,25.8,25.4,25,24.6,24.2,23.8,23.4,23,
    22.6,22.2,21.8,21.4,21,20.6,20.2,19.8,19.4,19,18.6,18.2,17.8,17.4,17,16.6,16.2,15.8,
    15.4,15,14.6,14.2,13.8,13.4,13,12.6,12.2,11.8,11.4,11,10.6,10.2,9.8,9.4,9,8.6,8.2,
    7.8,7.4,7,6.6,6.2,5.8,5.4,
]


def jimmy_johnson() -> list[float]:
    jj = list(_JJ_1_224)
    # taper 225..262 down to ~1
    tail_start = jj[-1]
    for i, p in enumerate(range(225, MAXPICK + 1)):
        jj.append(round(max(1.0, tail_start - (i + 1) * (tail_start - 1) / 38), 2))
    return jj[:MAXPICK]


def analytics_curve(curve) -> list[float]:
    """Surplus / analytics value by pick = expected outcome percentile * 100,
    in 'expected-value points'. Derived directly from the rebuilt market curve."""
    return [round(v * 100, 2) for v in curve]


# --------------------------------------------------- market-implied tier odds ---
def _phi(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def market_implied_odds(mean: float, sd: float) -> dict:
    """Tier probabilities for an expected outcome `mean` with spread `sd`,
    integrating a Normal over the tier cut intervals (tails folded into the ends)."""
    c1, c2, c3 = TIER_CUTS
    p_min = _phi((c1 - mean) / sd)
    p_con = _phi((c2 - mean) / sd) - p_min
    p_sta = _phi((c3 - mean) / sd) - _phi((c2 - mean) / sd)
    p_star = 1.0 - _phi((c3 - mean) / sd)
    return {"minimal": round(p_min, 4), "contributor": round(p_con, 4),
            "starter": round(p_sta, 4), "star": round(p_star, 4)}


def build_payload(records) -> dict:
    curve = market_curve(records)
    sd = outcome_sd(records, curve)
    repl = replacement_levels(records)
    attach_vor(records, repl)
    attach_market(records, curve)        # Pick Value + Value vs Pick from the curve
    return {
        "replacement": repl,
        "market_curve": curve,
        "analytics_curve": analytics_curve(curve),
        "jimmy_johnson": jimmy_johnson(),
        "outcome_sd": sd,
        "tier_cuts": TIER_CUTS,
        "maxpick": MAXPICK,
        "notes": {
            "replacement": "Replacement = median APEX+ v2 of R6-7 (late Day 3); VOR = apex_v2 - replacement.",
            "market_curve": "Isotonic non-increasing fit of realized outcome on pick over settled classes (<=2019).",
            "analytics_curve": "market_curve * 100 = expected-value points per pick (surplus basis).",
            "jimmy_johnson": "Classic published JJ chart (pick 1 = 3000), tapered past 224.",
            "value_vs_pick": "Value vs Pick = DraftDeck Grade (apex_v2) − Pick Value (market_curve[pick]); both within-position outcome percentile.",
            "what_if": "Slider sets a hypothetical pick. DraftDeck Grade and Outcome odds are talent-based (a function of the inherited read, NOT the pick) and stay FIXED. Only Pick Value = market_curve(pick), Value vs Pick = Grade − Pick Value, and the market-reference marker move. No market is blended into the grade/ranking (preserves the v2 decision).",
        },
    }


# ---------------------------------------------------------- worked examples -----
if __name__ == "__main__":
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from api.data_layer import Store
    s = Store()
    pay = build_payload(s.players)
    curve, jj, an = pay["market_curve"], pay["jimmy_johnson"], pay["analytics_curve"]

    print("=== MARKET CURVE (monotone non-increasing?) ===")
    print("picks 1,16,32,64,128,224,262 ->",
          [curve[p - 1] for p in (1, 16, 32, 64, 128, 224, 262)])
    print("monotone:", all(curve[i] >= curve[i + 1] - 1e-9 for i in range(len(curve) - 1)))
    print(f"outcome_sd = {pay['outcome_sd']}")

    print("\n=== REPLACEMENT & VOR (3 examples) ===")
    for r in [r for r in s.players if r["vor"] is not None][:3]:
        print(f"{r['name']:22} {r['position_group']}  apex {r['apex_v2']:.3f} - "
              f"repl {r['replacement']:.3f} = VOR {r['vor']:+.3f}")

    print("\n=== TRADE (worked): #1+#33 (out)  vs  #5 (in) ===")
    out_picks, in_picks = [1, 33], [5]
    for label, picks in [("OUT", out_picks), ("IN", in_picks)]:
        jjt = sum(jj[p - 1] for p in picks)
        ant = sum(an[p - 1] for p in picks)
        print(f"  {label} {picks}: JJ {[jj[p-1] for p in picks]} = {jjt} | "
              f"xEV {[an[p-1] for p in picks]} = {round(ant,2)}")
    print(f"  DELTA (in-out): JJ {sum(jj[p-1] for p in in_picks)-sum(jj[p-1] for p in out_picks):+} "
          f"| xEV {round(sum(an[p-1] for p in in_picks)-sum(an[p-1] for p in out_picks),2):+}")

    print("\n=== WHAT-IF: Grade + odds FIXED; only Pick Value / Value vs Pick move ===")
    ex = next(r for r in s.players if r["vor"] is not None)
    print(f"  player {ex['name']} ({ex['position_group']}): DraftDeck Grade "
          f"{ex['apex_v2']:.3f} and Outcome odds are FIXED regardless of pick.")
    for pk in (1, 16, 100):
        pv = curve[pk - 1]
        print(f"    @ pick {pk:>3}: Pick Value {pv:.3f}  ->  "
              f"Value vs Pick = Grade {ex['apex_v2']:.3f} - {pv:.3f} = {ex['apex_v2']-pv:+.3f}")

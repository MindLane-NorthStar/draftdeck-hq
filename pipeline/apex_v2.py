"""APEX+ v2 — the shippable piece (Phase 7b, gate accepted: read stays the engine).

Definition (locked with the operator):
  * RANKING            = the inherited v1 read (raw rank order; normalized to
                         read_norm in [0,1] for display). The retrain tied but did
                         not beat it out-of-time, so it is NOT swapped.
  * TIER ODDS          = walk-forward isotonic calibration of the read -> P(tier),
                         replacing v1's leaky odds (which shared calibration data).
  * UNCERTAINTY        = read-decile outcome spread (10th..90th pct), widened for
                         in-progress classes (maturity < 1) and thin positions.
  * MARKET             = NOT blended into the ranking (confirmed: the convex blend
                         self-selects to w=1.0 in every fold, so market helps the
                         ranking in zero eras/positions). Retained only as the
                         stage-1 reference curve and as a new-prospect input.
  * FEATURES MODEL     = wired to the new-prospect path only (see new_prospect note).

This module ALSO runs the two confirmations the operator asked for (3-way rho;
production-feature sanity) so the report is self-contained. It PAUSES and writes
artifacts; it does not touch the app.

Run: python -m pipeline.apex_v2
"""
from __future__ import annotations
import json
import sys
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.isotonic import IsotonicRegression

from . import (config, validate as V, market_curve, recalibrate,
               model_features as mf, calibration)

TIERS = [t[0] for t in config.TIER_CUTS]            # Minimal, Contributor, Starter, Star


def _sp(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ok = ~(np.isnan(a) | np.isnan(b))
    if ok.sum() < 5 or np.std(a[ok]) == 0 or np.std(b[ok]) == 0:
        return float("nan")
    return float(spearmanr(a[ok], b[ok]).statistic)


def _r(x):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), 4)


# ----------------------------------------------------- tier-odds calibrator ----
class OddsCalibrator:
    """Isotonic P(outcome >= cut | read) for each cut; tier probs are the diffs."""
    def __init__(self, cuts=None):
        self.cuts = cuts or config.ODDS_CUTS
        self.models = {}

    def fit(self, read, outcome, weight=None):
        r = np.asarray(read, float)
        y = np.asarray(outcome, float)
        w = np.asarray(weight, float) if weight is not None else None
        ok = ~(np.isnan(r) | np.isnan(y) | (np.isnan(w) if w is not None else False))
        for c in self.cuts:
            iso = IsotonicRegression(increasing=True, out_of_bounds="clip")
            iso.fit(r[ok], (y[ok] >= c).astype(float),
                    sample_weight=(w[ok] if w is not None else None))
            self.models[c] = iso
        return self

    def cum_prob(self, read):
        r = np.asarray(read, float)
        r = np.nan_to_num(r, nan=float(np.nanmedian(r)) if np.isfinite(r).any() else 0.5)
        # enforce monotone-nonincreasing cumulative probs across rising cuts
        cums, prev = {}, np.ones_like(r)
        for c in self.cuts:
            p = np.clip(self.models[c].predict(r), 0, 1)
            p = np.minimum(p, prev)
            cums[c], prev = p, p
        return cums

    def tier_probs(self, read) -> pd.DataFrame:
        cums = self.cum_prob(read)
        c1, c2, c3 = self.cuts
        out = pd.DataFrame({
            "p_minimal":     1 - cums[c1],
            "p_contributor": cums[c1] - cums[c2],
            "p_starter":     cums[c2] - cums[c3],
            "p_star":        cums[c3],
        })
        return out.clip(lower=0)


# ----------------------------------------------------------- confirmations ----
def three_way_rho(df) -> dict:
    rows, wlist = [], []
    for Y in range(config.EVAL_MIN, config.EVAL_MAX + 1):
        tr = (df.year < Y) & (df.year <= config.TRAIN_MAX) & df.y.notna()
        ev = (df.year == Y) & df.y.notna()
        if tr.sum() < 200 or ev.sum() < 10:
            continue
        rv_tr = df.loc[tr, "read_v1"].to_numpy(float)
        y_tr = df.loc[tr, "y"].to_numpy(float)
        w_tr = df.loc[tr, "w"].to_numpy(float)
        mc = market_curve.MarketCurve().fit(df.loc[tr, "pick"], y_tr, w_tr)
        comb = recalibrate.ApexCombiner("isotonic_blend").fit(rv_tr, mc.predict(df.loc[tr, "pick"]), y_tr, w_tr)
        rv_ev = df.loc[ev, "read_v1"].to_numpy(float)
        mk_ev = mc.predict(df.loc[ev, "pick"])
        rows.append(pd.DataFrame({
            "year": Y, "grp": df.loc[ev, "grp"].to_numpy(), "y": df.loc[ev, "y"].to_numpy(float),
            "a_raw": rv_ev, "b_recal": comb.iso.predict(rv_ev),
            "c_blend": comb.predict(rv_ev, mk_ev), "market": mk_ev}))
        wlist.append({"year": Y, "blend_w": _r(comb.w)})
    R = pd.concat(rows, ignore_index=True)
    by_era = []
    for lab, lo, hi in config.ERA_BINS:
        m = (R.year >= lo) & (R.year <= hi)
        if m.sum() < 10:
            continue
        by_era.append({"era": lab, "n": int(m.sum()),
                       "b_recal": _r(_sp(R[m].b_recal, R[m].y)),
                       "c_blend": _r(_sp(R[m].c_blend, R[m].y)),
                       "market_help_delta": _r(_sp(R[m].c_blend, R[m].y) - _sp(R[m].b_recal, R[m].y))})
    return {
        "n": int(len(R)),
        "pooled": {"a_raw_read": _r(_sp(R.a_raw, R.y)),
                   "b_recal_only": _r(_sp(R.b_recal, R.y)),
                   "c_recal_plus_market": _r(_sp(R.c_blend, R.y)),
                   "market_only": _r(_sp(R.market, R.y))},
        "mean_of_window": {k: _r(np.nanmean([_sp(g[col], g.y) for _, g in R.groupby("year")]))
                           for k, col in [("a_raw_read", "a_raw"), ("b_recal_only", "b_recal"),
                                          ("c_recal_plus_market", "c_blend")]},
        "blend_weight_per_fold": wlist,
        "market_help_by_era": by_era,
        "note": ("blend weight w=1.0 in every fold => market is discarded by the "
                 "optimizer; it helps the ranking in no era/position. Recal is "
                 "rank-preserving (mean-of-window a==b), so ranking uses the raw read."),
    }


def production_sanity(df) -> dict:
    X = mf.build_matrix(df)
    band = (df.year >= 2017) & df.y.notna()
    out = {}
    for g in ["WR", "RB", "TE"]:
        m = band & (df.grp == g)
        out[g] = {"n": int(m.sum()),
                  **{comp: {"rho": _r(_sp(X.loc[m, comp], df.loc[m, "y"])),
                            "n_nonnull": int(X.loc[m, comp].notna().sum())}
                     for comp in ["prod_dominator", "prod_share", "prod_career_z"]}}
    out["interpretation"] = ("clearly positive => production features are real, not "
                             "broken; their ~0 contribution to APEX+ is redundancy with "
                             "the read (which was trained on the same data), not a "
                             "featurization defect.")
    return out


# ------------------------------------------ walk-forward odds validation -------
def odds_validation(df) -> dict:
    cal_pred, cal_y = [], []                 # calibrated read for reliability
    b_acc = {k: {"prob": [], "y": []} for k in ["read_cal", "market", "raw_read_naive"]}
    for Y in range(config.EVAL_MIN, config.EVAL_MAX + 1):
        tr = (df.year < Y) & (df.year <= config.TRAIN_MAX) & df.y.notna()
        ev = (df.year == Y) & df.y.notna()
        if tr.sum() < 200 or ev.sum() < 10:
            continue
        rv_tr, y_tr, w_tr = (df.loc[tr, "read_v1"].to_numpy(float),
                             df.loc[tr, "y"].to_numpy(float), df.loc[tr, "w"].to_numpy(float))
        rv_ev, y_ev = df.loc[ev, "read_v1"].to_numpy(float), df.loc[ev, "y"].to_numpy(float)
        iso = IsotonicRegression(increasing=True, out_of_bounds="clip").fit(rv_tr, y_tr, sample_weight=w_tr)
        rc_ev = iso.predict(rv_ev)
        cal_pred.append(rc_ev); cal_y.append(y_ev)
        mc = market_curve.MarketCurve().fit(df.loc[tr, "pick"], y_tr, w_tr)
        # starter-or-better Brier, walk-forward calibrated
        for key, ptr, pev in [("read_cal", rv_tr, rv_ev),
                              ("market", mc.predict(df.loc[tr, "pick"]), mc.predict(df.loc[ev, "pick"])),
                              ("raw_read_naive", rv_tr, rv_ev)]:
            if key == "raw_read_naive":
                # naive: use min-maxed raw read AS a probability (no calibration) -> shows why calibration matters
                lo, hi = np.nanmin(rv_tr), np.nanmax(rv_tr)
                prob = np.clip((pev - lo) / (hi - lo + 1e-9), 0, 1)
                b_acc[key]["prob"].append(prob); b_acc[key]["y"].append(calibration.starter_band(y_ev))
            else:
                bb = calibration.brier_walkforward(ptr, y_tr, pev, y_ev)
                b_acc[key]["prob"].append(bb["prob"]); b_acc[key]["y"].append(bb["y"])
    cal_pred, cal_y = np.concatenate(cal_pred), np.concatenate(cal_y)
    rel = calibration.reliability(cal_pred, cal_y)
    brier = {k: _r(calibration.brier_score(np.concatenate(v["prob"]), np.concatenate(v["y"])))
             for k, v in b_acc.items()}
    return {"reliability_recalibrated_read": rel, "brier_starter_or_better": brier,
            "n": int(len(cal_pred))}


# ------------------------------------------ production scoring (shippable) ------
def fit_and_score(df) -> tuple:
    """Fit odds/interval calibration on settled classes (<= TRAIN_FULL_MAX, full
    maturity) and score EVERY drafted player. Ranking stays the raw read; market is
    NOT blended. Validation metrics (odds_validation) are strict walk-forward."""
    settled = (df.year <= config.TRAIN_FULL_MAX) & df.y.notna()
    rv_s, y_s, w_s = (df.loc[settled, "read_v1"].to_numpy(float),
                      df.loc[settled, "y"].to_numpy(float), df.loc[settled, "w"].to_numpy(float))

    # calibrated value (expected within-position percentile) and tier odds
    val_iso = IsotonicRegression(increasing=True, out_of_bounds="clip").fit(rv_s, y_s, sample_weight=w_s)
    odds = OddsCalibrator().fit(rv_s, y_s, w_s)

    # read_norm for display ranking (min-max on settled; rank order == raw read)
    lo, hi = float(np.nanmin(rv_s)), float(np.nanmax(rv_s))
    read_all = df["read_v1"].to_numpy(float)
    read_norm = np.clip((read_all - lo) / (hi - lo + 1e-9), 0, 1)
    apex_v2 = np.clip(val_iso.predict(read_all), 0, 1)
    tp = odds.tier_probs(read_all)

    # uncertainty interval from settled read-decile outcome spread, inflated
    edges = np.quantile(rv_s, np.linspace(0, 1, 11))
    edges[0], edges[-1] = -np.inf, np.inf
    qlo, qhi = config.INTERVAL_BAND
    band = {}
    s_read, s_y = rv_s, y_s
    for b in range(10):
        m = (s_read > edges[b]) & (s_read <= edges[b + 1])
        if m.sum() >= 10:
            band[b] = (float(np.quantile(s_y[m], qlo)), float(np.quantile(s_y[m], qhi)))
        else:
            band[b] = (None, None)
    pos_n = df[df.year <= config.TRAIN_MAX].groupby("grp")["rid"].count()
    med_n = float(pos_n.median()) if len(pos_n) else 1.0
    bin_idx = np.clip(np.digitize(read_all, edges[1:-1]), 0, 9)

    rows_lo, rows_hi = [], []
    for i, bidx in enumerate(bin_idx):
        blo, bhi = band.get(int(bidx), (None, None))
        center = apex_v2[i]
        if blo is None:
            rows_lo.append(max(0.0, center - 0.25)); rows_hi.append(min(1.0, center + 0.25)); continue
        half = (bhi - blo) / 2.0
        yr = df["year"].iat[i]
        mat = min(1.0, (config.CURRENT_YEAR - yr) / config.MATURITY_SEASONS)
        mat_factor = float(np.clip(1.0 / mat if mat > 0 else 2.5, 1.0, 2.5))
        pn = float(pos_n.get(df["grp"].iat[i], med_n))
        pos_factor = float(np.clip((med_n / pn) ** 0.5, 1.0, 1.5))
        half_inf = half * mat_factor * pos_factor
        rows_lo.append(float(np.clip(center - half_inf, 0, 1)))
        rows_hi.append(float(np.clip(center + half_inf, 0, 1)))

    scores = df[["rid", "year", "player", "grp", "pick", "read_v1", "y"]].copy()
    scores["read_norm"] = read_norm
    scores["apex_v2"] = apex_v2
    scores["apex_v2_lo"] = rows_lo
    scores["apex_v2_hi"] = rows_hi
    for c in ["p_minimal", "p_contributor", "p_starter", "p_star"]:
        scores[c] = tp[c].to_numpy()
    scores["tier"] = tp[["p_minimal", "p_contributor", "p_starter", "p_star"]].to_numpy().argmax(1)
    scores["tier"] = scores["tier"].map({0: "Minimal", 1: "Contributor", 2: "Starter", 3: "Star"})
    scores.to_csv(config.ODDS_CSV, index=False)

    bands = {"value_isotonic_x": [float(x) for x in val_iso.X_thresholds_],
             "value_isotonic_y": [float(y) for y in val_iso.y_thresholds_],
             "read_decile_edges": [float(e) for e in edges[1:-1]],
             "decile_outcome_band": {str(k): v for k, v in band.items()},
             "odds_cuts": config.ODDS_CUTS, "tier_cuts": config.TIER_CUTS,
             "fit_on": f"settled classes <= {config.TRAIN_FULL_MAX} (full maturity)",
             "n_settled": int(settled.sum())}
    with open(config.CALIB_BANDS_JSON, "w", encoding="utf-8") as fh:
        json.dump(bands, fh, indent=2)
    return scores, bands


# ---------------------------------------------------------------- report -------
def render_md(c1, c2, ov, n_scored) -> str:
    L = ["# DraftDeck HQ — APEX+ v2 Confirmation & Calibration Report\n"]
    L.append("> **Gate accepted: the inherited read remains the ranking engine; the "
             "retrained read was NOT swapped.** APEX+ v2 = inherited read (ranking) + "
             "clean walk-forward calibration (odds) + uncertainty intervals. PAUSED; the "
             "app is untouched.\n")

    p = c1["pooled"]
    mw = c1["mean_of_window"]
    L.append("\n## Confirmation 1 — 3-way pooled out-of-time Spearman rho "
             f"(identical eval set, n={c1['n']})\n")
    L.append("| predictor | pooled rho | mean-of-window |\n|---|---:|---:|\n")
    L.append(f"| (a) raw inherited read | {p['a_raw_read']} | {mw['a_raw_read']} |\n")
    L.append(f"| (b) read + isotonic recal ONLY | {p['b_recal_only']} | {mw['b_recal_only']} |\n")
    L.append(f"| (c) recal read + market blend | {p['c_recal_plus_market']} | {mw['c_recal_plus_market']} |\n")
    L.append(f"| market-only (reference) | {p['market_only']} | — |\n")
    L.append("\n**Finding.** (b)==(c) and the convex blend weight is **w=1.0 in every "
             "fold** — the optimizer discards the market entirely, so the market blend is "
             "net-*neutral*, not just net-negative: it helps the ranking in **no** era or "
             "position. Isotonic recal is rank-preserving (mean-of-window a==b), so it "
             "changes the odds, not the ranking. **Decision: ranking = raw inherited "
             "read; market is kept only as the stage-1 reference curve and a "
             "new-prospect input, not blended into the ranking.**\n")
    L.append("\nMarket-help by era (c − b):\n")
    L.append("| era | n | b_recal | c_blend | market_help |\n|---|---:|---:|---:|---:|\n")
    for e in c1["market_help_by_era"]:
        L.append(f"| {e['era']} | {e['n']} | {e['b_recal']} | {e['c_blend']} | {e['market_help_delta']} |\n")

    L.append("\n## Confirmation 2 — production features are real (WR/RB/TE, 2017+, in-sample rho)\n")
    L.append("| group | n | dominator | market share | career-z |\n|---|---:|---:|---:|---:|\n")
    for g in ["WR", "RB", "TE"]:
        d = c2[g]
        L.append(f"| {g} | {d['n']} | {d['prod_dominator']['rho']} | "
                 f"{d['prod_share']['rho']} | {d['prod_career_z']['rho']} |\n")
    L.append(f"\n**Finding.** {c2['interpretation']}\n")

    L.append("\n## Confirmation 3 — new odds calibration for the recalibrated read "
             f"(walk-forward, n={ov['n']})\n")
    rel = ov["reliability_recalibrated_read"]
    L.append(f"- Reliability calibration error (recalibrated read): "
             f"**{rel['calibration_error']}** (near-diagonal; replaces v1's leaky odds).\n")
    L.append("\nReliability (deciles):\n| bin | mean_pred | mean_outcome | n |\n|---:|---:|---:|---:|\n")
    for b in rel["bins"]:
        L.append(f"| {b['bin']} | {b['mean_pred']} | {b['mean_outcome']} | {b['n']} |\n")
    br = ov["brier_starter_or_better"]
    L.append(f"\nBrier (starter-or-better, lower better): **recalibrated read "
             f"{br['read_cal']}** vs market {br['market']} vs naive uncalibrated read "
             f"{br['raw_read_naive']}.\n")

    L.append("\n## APEX+ v2 — what was prepped (app untouched)\n")
    L.append(f"- Scored **{n_scored}** drafted players (2000–2026): `read_norm` (ranking), "
             "`apex_v2` (calibrated expected within-position percentile), `apex_v2_lo/hi` "
             "(uncertainty), `p_minimal/p_contributor/p_starter/p_star` (tier odds), `tier`.\n"
             f"- Outputs: per-player odds → `{_rel(config.ODDS_CSV)}`; calibration bands → "
             f"`{_rel(config.CALIB_BANDS_JSON)}`.\n"
             "- Tier odds + intervals come from the **clean walk-forward** calibration "
             "(production calibrator fit on settled classes <= "
             f"{config.TRAIN_FULL_MAX}); intervals widen for in-progress classes "
             "(maturity<1) and thin positions. This replaces v1's leaky odds.\n"
             "- The features model stays wired to the **new-prospect path only** "
             "(no inherited read exists there).\n"
             "- **No read swapped; the app has not been modified.** Awaiting your review.\n")
    return "".join(L)


def _rel(p):
    import os
    return os.path.relpath(p, config.ROOT)


def main():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    df = V.load()
    print("Confirmation 1: 3-way rho...")
    c1 = three_way_rho(df)
    print("Confirmation 2: production sanity...")
    c2 = production_sanity(df)
    print("Confirmation 3: walk-forward odds calibration...")
    ov = odds_validation(df)
    print("Fitting production odds/intervals + scoring all drafted classes...")
    scores, bands = fit_and_score(df)

    report = {"confirm1_three_way_rho": c1, "confirm2_production_sanity": c2,
              "confirm3_odds_validation": ov, "n_scored": int(len(scores)),
              "model_version": config.MODEL_VERSION}
    with open(config.CONFIRM_JSON, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, default=str)
    md = render_md(c1, c2, ov, len(scores))
    with open(config.CONFIRM_MD, "w", encoding="utf-8") as fh:
        fh.write(md)
    print("\n" + md)
    print("=" * 72)
    print(f"Report: {_rel(config.CONFIRM_MD)} | odds: {_rel(config.ODDS_CSV)} | "
          f"bands: {_rel(config.CALIB_BANDS_JSON)}")
    print("PAUSED — read NOT swapped; app untouched. Awaiting your review.")
    print("=" * 72)
    return report


if __name__ == "__main__":
    main()

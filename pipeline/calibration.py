"""Calibration: outcome tiers, reliability diagram, and walk-forward Brier (spec 5.6).

Tiers are cut on the within-position outcome percentile (config.TIER_CUTS). The
reliability diagram bins a [0,1] prediction into deciles and compares mean
prediction to mean outcome (a perfectly calibrated projection lies on the
diagonal). The Brier headline is the "starter-or-better" band: a probability is
obtained by isotonic-calibrating the prediction against the band indicator on
classes < Y, then scored on class Y (so no class informs its own probability).
"""
from __future__ import annotations
import numpy as np
from sklearn.isotonic import IsotonicRegression

from . import config


def assign_tier(outcome) -> str:
    o = float(outcome)
    name = config.TIER_CUTS[0][0]
    for label, lo in config.TIER_CUTS:
        if o >= lo:
            name = label
    return name


def reliability(pred, outcome, bins: int = 10) -> dict:
    p = np.asarray(pred, float)
    y = np.asarray(outcome, float)
    ok = ~(np.isnan(p) | np.isnan(y))
    p, y = p[ok], y[ok]
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1]), 0, bins - 1)
    rows, abs_err = [], []
    for b in range(bins):
        m = idx == b
        if m.sum() == 0:
            continue
        mp, mo, n = float(p[m].mean()), float(y[m].mean()), int(m.sum())
        rows.append({"bin": b, "mean_pred": round(mp, 4),
                     "mean_outcome": round(mo, 4), "n": n})
        abs_err.append(abs(mp - mo) * n)
    cal_err = float(sum(abs_err) / max(len(p), 1))
    return {"bins": rows, "calibration_error": round(cal_err, 4), "n": int(len(p))}


def starter_band(outcome) -> np.ndarray:
    return (np.asarray(outcome, float) >= config.STARTER_THRESHOLD).astype(float)


def brier_walkforward(pred_train, y_train, pred_eval, y_eval) -> dict:
    """Isotonic-calibrate pred->P(starter+) on train (<Y), score on eval (Y)."""
    pt, yt = np.asarray(pred_train, float), starter_band(y_train)
    pe, ye = np.asarray(pred_eval, float), starter_band(y_eval)
    okt = ~(np.isnan(pt) | np.isnan(yt))
    iso = IsotonicRegression(increasing=True, out_of_bounds="clip")
    iso.fit(pt[okt], yt[okt])
    prob = iso.predict(np.nan_to_num(pe, nan=float(np.nanmedian(pe)) if np.isfinite(pe).any() else 0.5))
    return {"prob": prob, "y": ye}


def brier_score(prob, y) -> float:
    p, t = np.asarray(prob, float), np.asarray(y, float)
    ok = ~(np.isnan(p) | np.isnan(t))
    return float(np.mean((p[ok] - t[ok]) ** 2)) if ok.any() else float("nan")

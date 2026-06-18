"""Stage-1 market curve (spec 3.12 / 5.3).

Expected within-class value-percentile as a function of draft pick, fit with
isotonic regression and forced **monotone non-increasing** in pick (later picks
expect lower outcomes). This replaces the opaque v1 mapping (compressed to
[0.345, 0.978]) with a transparent, regenerable curve. Walk-forward callers fit
on classes < Y only; nothing here looks at the class being scored.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression


class MarketCurve:
    def __init__(self):
        self.iso = IsotonicRegression(increasing=False, out_of_bounds="clip")
        self.fitted = False

    def fit(self, pick, value, weight=None) -> "MarketCurve":
        p = pd.to_numeric(pd.Series(pick).reset_index(drop=True), errors="coerce")
        v = pd.to_numeric(pd.Series(value).reset_index(drop=True), errors="coerce")
        w = (pd.to_numeric(pd.Series(weight).reset_index(drop=True), errors="coerce")
             if weight is not None else None)
        ok = p.notna() & v.notna()
        if w is not None:
            ok &= w.notna()
        self.iso.fit(p[ok].to_numpy(float), v[ok].to_numpy(float),
                     sample_weight=(w[ok].to_numpy(float) if w is not None else None))
        self.fitted = True
        return self

    def predict(self, pick) -> np.ndarray:
        p = pd.to_numeric(pd.Series(pick), errors="coerce").to_numpy(float)
        out = self.iso.predict(np.nan_to_num(p, nan=np.nanmax(p) if np.isfinite(p).any() else 0))
        return np.clip(out, 0.0, 1.0)

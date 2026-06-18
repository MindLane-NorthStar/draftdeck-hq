"""Read+market -> APEX+ recalibration (spec 3.7 / 5.5), replacing the global x3.5.

Default mode ('isotonic_blend') follows the spec's concrete recipe:
  1. IsotonicRegression maps the stage-two read -> outcome (monotone de-shrinkage
     that replaces the single x3.5 constant), fit on classes < Y.
  2. The calibrated read is blended with the market curve by a single convex
     weight w*, the least-squares-optimal mix on classes < Y, clipped to [0,1].
APEX+ = clip(w*.read_cal + (1-w*).market, 0, 1) — a monotone function of both.

A 'linear' mode (APEX+ = clip(market + K*(read - market))) is kept behind a flag
for A/B against the inherited x3.5 form.
"""
from __future__ import annotations
import numpy as np
from sklearn.isotonic import IsotonicRegression


class ApexCombiner:
    def __init__(self, mode: str = "isotonic_blend", K: float = 3.5):
        self.mode = mode
        self.K = K
        self.iso = None
        self.w = None

    @staticmethod
    def _arr(x):
        return np.asarray(x, dtype=float)

    def fit(self, read, market, outcome, weight=None) -> "ApexCombiner":
        r, m, y = self._arr(read), self._arr(market), self._arr(outcome)
        w = self._arr(weight) if weight is not None else np.ones_like(r)
        ok = ~(np.isnan(r) | np.isnan(m) | np.isnan(y) | np.isnan(w))
        r, m, y, w = r[ok], m[ok], y[ok], w[ok]
        if self.mode == "linear":
            return self
        self.iso = IsotonicRegression(increasing=True, out_of_bounds="clip")
        self.iso.fit(r, y, sample_weight=w)
        rc = self.iso.predict(r)
        # least-squares optimal convex weight: minimize ||w_*(rc-m)+(m-y)||^2_w
        num = float(np.sum(w * (rc - m) * (y - m)))
        den = float(np.sum(w * (rc - m) ** 2))
        self.w = float(np.clip(num / den, 0.0, 1.0)) if den > 0 else 0.5
        return self

    def predict(self, read, market) -> np.ndarray:
        r, m = self._arr(read), self._arr(market)
        if self.mode == "linear":
            return np.clip(m + self.K * (r - m), 0.0, 1.0)
        rc = self.iso.predict(np.nan_to_num(r, nan=float(np.nanmedian(r)) if np.isfinite(r).any() else 0.5))
        return np.clip(self.w * rc + (1.0 - self.w) * m, 0.0, 1.0)

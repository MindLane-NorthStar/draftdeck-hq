"""Stage-two model (Phase 7b Step 12).

A monotone-constrained gradient-boosted tree (sklearn HistGradientBoostingRegressor)
that predicts the position-adjusted within-class target from the compact modeling
matrix. Chosen because it (a) ingests NaN natively — so missing production/age stay
informative and are never zero-imputed, (b) supports per-feature monotonic
constraints (spec 3.7), and (c) supports native categorical splits for position
group. Regularized (shallow leaves, large min-leaf, L2) for the ~3-5k-row folds.

Degenerate numeric columns (constant or all-NaN within a fold — e.g. production
features in pre-2010 training windows where CFBD has no data) are dropped before
fitting; the HGBR binner requires >=2 distinct values. Predictions are aligned to
the fitted columns via `feature_names_in_`, so a fold that never saw a feature
also ignores it at score time.

The output is `read_model` in [0,1] — the retrained "read" that recalibrate.py
later combines with the market curve into APEX+.
"""
from __future__ import annotations
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor

from . import model_features as mf


def _usable_columns(X) -> list:
    keep = []
    for c in X.columns:
        if c in mf.CATEGORICAL:
            keep.append(c)
        elif X[c].nunique(dropna=True) >= 2:    # HGBR binner needs >=2 distinct
            keep.append(c)
    return keep


def train(X, y, sample_weight=None, random_state=0) -> HistGradientBoostingRegressor:
    keep = _usable_columns(X)
    Xk = X[keep]
    cats = [c for c in mf.CATEGORICAL if c in keep]
    model = HistGradientBoostingRegressor(
        loss="squared_error",
        learning_rate=0.06,
        max_iter=300,
        max_leaf_nodes=15,
        min_samples_leaf=40,
        l2_regularization=1.0,
        max_features=0.8,
        early_stopping=False,
        monotonic_cst=[mf.MONOTONE.get(c, 0) for c in keep],
        categorical_features=cats,
        random_state=random_state,
    )
    model.fit(Xk, y, sample_weight=sample_weight)
    return model


def predict(model, X) -> np.ndarray:
    Xk = X[list(model.feature_names_in_)]
    return np.clip(model.predict(Xk), 0.0, 1.0)

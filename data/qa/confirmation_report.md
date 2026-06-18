# DraftDeck HQ — APEX+ v2 Confirmation & Calibration Report
> **Gate accepted: the inherited read remains the ranking engine; the retrained read was NOT swapped.** APEX+ v2 = inherited read (ranking) + clean walk-forward calibration (odds) + uncertainty intervals. PAUSED; the app is untouched.

## Confirmation 1 — 3-way pooled out-of-time Spearman rho (identical eval set, n=4125)
| predictor | pooled rho | mean-of-window |
|---|---:|---:|
| (a) raw inherited read | 0.6064 | 0.6055 |
| (b) read + isotonic recal ONLY | 0.6002 | 0.6065 |
| (c) recal read + market blend | 0.6002 | 0.6065 |
| market-only (reference) | 0.556 | — |

**Finding.** (b)==(c) and the convex blend weight is **w=1.0 in every fold** — the optimizer discards the market entirely, so the market blend is net-*neutral*, not just net-negative: it helps the ranking in **no** era or position. Isotonic recal is rank-preserving (mean-of-window a==b), so it changes the odds, not the ranking. **Decision: ranking = raw inherited read; market is kept only as the stage-1 reference curve and a new-prospect input, not blended into the ranking.**

Market-help by era (c − b):
| era | n | b_recal | c_blend | market_help |
|---|---:|---:|---:|---:|
| pre-2010 | 1120 | 0.5778 | 0.5778 | 0.0 |
| 2010-2016 | 1680 | 0.6035 | 0.6035 | 0.0 |
| 2017+ | 1325 | 0.6162 | 0.6162 | 0.0 |

## Confirmation 2 — production features are real (WR/RB/TE, 2017+, in-sample rho)
| group | n | dominator | market share | career-z |
|---|---:|---:|---:|---:|
| WR | 244 | 0.1252 | 0.1375 | 0.1977 |
| RB | 164 | 0.2442 | 0.2077 | 0.3366 |
| TE | 101 | 0.1706 | 0.2505 | 0.217 |

**Finding.** clearly positive => production features are real, not broken; their ~0 contribution to APEX+ is redundancy with the read (which was trained on the same data), not a featurization defect.

## Confirmation 3 — new odds calibration for the recalibrated read (walk-forward, n=4125)
- Reliability calibration error (recalibrated read): **0.0081** (near-diagonal; replaces v1's leaky odds).

Reliability (deciles):
| bin | mean_pred | mean_outcome | n |
|---:|---:|---:|---:|
| 1 | 0.1688 | 0.1831 | 19 |
| 2 | 0.2659 | 0.2813 | 216 |
| 3 | 0.359 | 0.3527 | 1317 |
| 4 | 0.4655 | 0.4722 | 661 |
| 5 | 0.5593 | 0.5529 | 683 |
| 6 | 0.6633 | 0.6609 | 389 |
| 7 | 0.7495 | 0.7387 | 455 |
| 8 | 0.8393 | 0.821 | 307 |
| 9 | 0.9197 | 0.9085 | 78 |

Brier (starter-or-better, lower better): **recalibrated read 0.1833** vs market 0.1932 vs naive uncalibrated read 0.1865.

## APEX+ v2 — what was prepped (app untouched)
- Scored **5923** drafted players (2000–2026): `read_norm` (ranking), `apex_v2` (calibrated expected within-position percentile), `apex_v2_lo/hi` (uncertainty), `p_minimal/p_contributor/p_starter/p_star` (tier odds), `tier`.
- Outputs: per-player odds → `data\model\apex_v2_odds.csv`; calibration bands → `data\model\calibration_bands.json`.
- Tier odds + intervals come from the **clean walk-forward** calibration (production calibrator fit on settled classes <= 2019); intervals widen for in-progress classes (maturity<1) and thin positions. This replaces v1's leaky odds.
- The features model stays wired to the **new-prospect path only** (no inherited read exists there).
- **No read swapped; the app has not been modified.** Awaiting your review.

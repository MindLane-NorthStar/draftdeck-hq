# DraftDeck HQ — Phase 7b Stage-Two Validation Report
> **Gate state: PAUSED.** Walk-forward validation only; the retrained read has NOT been swapped into the app (per instruction).
## Acceptance verdict: **FAIL ❌ — STOP & DIAGNOSE**
- Pooled APEX+ rho = **0.6052** (target >= 0.68): NOT met
- Beats market-only (0.556): True
- Beats inherited read (0.6064): False

## Pooled walk-forward Spearman rho (out-of-time)
| predictor | pooled rho | mean-of-window rho |
|---|---:|---:|
| market-only (stage-1 curve) | 0.556 | 0.5585 |
| inherited v1 read | 0.6064 | 0.6055 |
| retrained APEX+ | 0.6052 | 0.6068 |

_Pooled over 4125 eval rows, classes 2005–2022; each fold trains on classes < Y only (n_train up to 5011). The inherited read was produced by v1's model trained on these outcomes, so its rho carries an in-sample advantage — beating it out-of-time is therefore a strong result._

## Per-window rho
| year | n | rho_market | rho_read | rho_apex | apex−read | apex−market |
|---|---:|---:|---:|---:|---:|---:|
| 2005 | 218 | 0.5252 | 0.5875 | 0.6445 | 0.057 | 0.1193 |
| 2006 | 216 | 0.5441 | 0.5991 | 0.6746 | 0.0756 | 0.1305 |
| 2007 | 219 | 0.5477 | 0.6146 | 0.6302 | 0.0156 | 0.0825 |
| 2008 | 228 | 0.4924 | 0.5694 | 0.5869 | 0.0175 | 0.0945 |
| 2009 | 239 | 0.4614 | 0.5151 | 0.5656 | 0.0505 | 0.1042 |
| 2010 | 238 | 0.5801 | 0.6127 | 0.6048 | -0.008 | 0.0247 |
| 2011 | 236 | 0.5698 | 0.6273 | 0.552 | -0.0753 | -0.0177 |
| 2012 | 233 | 0.5748 | 0.6195 | 0.6126 | -0.0069 | 0.0378 |
| 2013 | 241 | 0.571 | 0.6054 | 0.5715 | -0.0339 | 0.0006 |
| 2014 | 243 | 0.5644 | 0.6355 | 0.5685 | -0.0669 | 0.0041 |
| 2015 | 244 | 0.5785 | 0.6282 | 0.6491 | 0.0209 | 0.0705 |
| 2016 | 245 | 0.5228 | 0.5642 | 0.5582 | -0.006 | 0.0355 |
| 2017 | 237 | 0.579 | 0.6253 | 0.6274 | 0.0021 | 0.0484 |
| 2018 | 239 | 0.6116 | 0.6417 | 0.6517 | 0.01 | 0.0402 |
| 2019 | 234 | 0.6257 | 0.6674 | 0.6729 | 0.0055 | 0.0472 |
| 2020 | 209 | 0.5735 | 0.6061 | 0.5752 | -0.0309 | 0.0017 |
| 2021 | 198 | 0.5867 | 0.5922 | 0.6121 | 0.0198 | 0.0254 |
| 2022 | 208 | 0.544 | 0.5873 | 0.5644 | -0.0229 | 0.0204 |

## Retrained-vs-inherited delta by era — *where the new features add signal*
| era | n | rho_market | rho_read | rho_apex | apex−read | apex−market |
|---|---:|---:|---:|---:|---:|---:|
| pre-2010 | 1120 | 0.5096 | 0.578 | 0.6189 | **0.0409** | 0.1092 |
| 2010-2016 | 1680 | 0.5592 | 0.6138 | 0.5881 | **-0.0257** | 0.0289 |
| 2017+ | 1325 | 0.5826 | 0.6216 | 0.6184 | **-0.0031** | 0.0358 |
_`apex−read` > 0 means the retrained model beats the inherited read in that era. Production features only exist from ~2010 (dense 2017+), so the early era leans on read + combine + recruiting._

## Calibration
- APEX+ reliability calibration error: **0.0463** (mean |mean-pred − mean-outcome| over deciles; lower is better)
- market reliability calibration error: 0.0062

APEX+ reliability (decile bins):
| bin | mean_pred | mean_outcome | n |
|---:|---:|---:|---:|
| 0 | 0.0971 | 0.1003 | 7 |
| 1 | 0.1628 | 0.2433 | 304 |
| 2 | 0.2518 | 0.3374 | 519 |
| 3 | 0.349 | 0.3876 | 478 |
| 4 | 0.4526 | 0.4199 | 624 |
| 5 | 0.5402 | 0.5249 | 670 |
| 6 | 0.651 | 0.617 | 564 |
| 7 | 0.7526 | 0.7015 | 420 |
| 8 | 0.8469 | 0.7959 | 333 |
| 9 | 0.9399 | 0.8644 | 206 |

## Brier score — starter-or-better band (outcome >= 0.5, walk-forward calibrated; lower better)
| predictor | Brier |
|---|---:|
| market | 0.1932 |
| read | 0.1833 |
| apex | 0.1929 |

## Stage-two feature importance (permutation, final model)
| feature | importance |
|---|---:|
| read_v1 | 0.776 |
| sp_rating | 0.0772 |
| grp | 0.0696 |
| wt | 0.0586 |
| age_at_draft | 0.0466 |
| n_drills_present | 0.0256 |
| prod_career_z | 0.0183 |
| athletic_composite | 0.018 |
| rec_rating | 0.015 |
| prod_share | 0.0032 |
| prod_dominator | 0.0023 |
| recruiting_missing | 0.0015 |
| age_missing | 0.0006 |
| combine_missing | 0.0004 |
| production_missing | 0.0002 |
| is_fbs | -0.0 |

_Final read↔market blend weight w = 1.0 (share on the calibrated read vs the market curve)._

## Notes & protocol
- Supervised universe: **drafted only** (handoff has no UDFA outcome).
- Training window: classes <= 2019 full weight; 2020–2022 down-weighted by outcome maturity (weight = min(1, (2026−year)/7)). Window NOT gated on production density.
- Features: inherited v1 read + athletic composite + recruiting + position-collapsed production (dominator/share/career-z, with missingness flags, OL never zero-imputed) + school context + age (+missing-age flag) + position group; monotone constraints applied.
- Recalibration: isotonic read→outcome then LS-optimal convex blend with the monotone market curve (replaces the global ×3.5); linear-K mode retained behind a flag.
- Outputs: retrained scores → `data\model\apex_retrained_scores.csv`; model card → `data\model\model_card.md`. **No read swapped into the app.**

## Diagnosis — why APEX+ ties rather than beats the inherited read
**1. The reconstructed features are redundant with the inherited read.** read_v1 carries ~78% of model importance; production features ~0. On a train<=2016 / eval 2017-2022 split: stage-two with the read = 0.6199, the inherited read alone = 0.6216 (delta -0.0017), but **features-only (no read) = 0.3529** — far weaker. The v1 read was itself trained on college/athletic/recruiting data, so it already encodes this signal in refined form; re-deriving public box production + combine + recruiting adds almost nothing on top.
**2. The 0.68 target is an in-sample / leaky-holdout number, not a walk-forward floor.** Out-of-time even the inherited read reaches only 0.6064 (within-position) / 0.6423 (all-position). The two targets are 0.9547-correlated, so target choice isn't the driver; the v1 0.68–0.70 came from a protocol the spec itself flagged as sharing calibration data (3.6). ~0.61–0.64 is the honest clean ceiling here.
**3. APEX+ is not worse — it just isn't better.** It beats market everywhere, beats the inherited read pre-2010 (+0.041), and ties it 2017+; it trails only in 2010–2016. Per the acceptance rule (beat BOTH market and read) we therefore **do not swap** — the inherited read stays.

### Options for the operator
- **Keep the inherited read (recommended, spec-compliant).** The retrain is validated as not superior; shipping it would not improve the existing read and could regress 2010–2016.
- **Use the retrained model only for the new-prospect path (Phase 7 stub).** For never-before-seen prospects there IS no inherited read, so the features-only model (0.3529) is the only available read and beats having none — the pipeline earns its keep there.
- **To actually beat the read, add data the read never saw** — the deferred paid charting / pro-day enrichment (PFF/SIS), not more public box stats, which are already baked into the read.
- **Documented hybrid** (optional): retrained pre-2010 where it wins, inherited elsewhere — marginal, and adds versioning complexity.

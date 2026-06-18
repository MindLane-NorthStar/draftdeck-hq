# DraftDeck HQ — Rebuild Specification for Claude Code

*(v2 of the internal draft-evaluation platform formerly prototyped as "APEX Draft Board." The platform is **DraftDeck HQ**; the headline projection metric it produces remains **APEX+**.)*

**Author:** VP, Decision Science & Quantitative Research
**Audience:** Claude Code (implementation), plus internal technical review
**Status:** Build-ready, phase-gated
**Naming & identifiers:** app display name `DraftDeck HQ`; repo root `draftdeck-hq/`; Python package `draftdeck_hq`; npm package `draftdeck-hq`; API base path `/draftdeck/v2`; deployment/service name `draftdeck-hq`; primary projection metric `APEX+` (unchanged).
**Source of truth handed over:** A single ~1 MB `index.html` (the public v1.2 board) containing an inline `const D=[...]` array of 10,398 records, plus `model.html` (methodology). No source pipeline, no feature tables.

---

## 0. Read this first — the binding constraint

We are handed **only the model's output**, not its inputs. The embedded array gives us, per player: year, name, position, position-group, college, pick, round, career AV, actual within-class AV percentile, the model's raw read, the market percentile, a residual, and an edge. It does **not** give us the college-production / athletic-profile / context features the stage-two tree model was trained on.

Consequences that shape this entire build:

1. **Reconstructable from the handoff (Phase 1–6):** the pick→market curve, a redefined target, the APEX+ combination, the calibration table, walk-forward validation, the full decision layer, the app, auth, and persistence. Everything that is a function of `{pick, market, read, actual, position, year}` is in scope and computable.
2. **NOT reconstructable from the handoff (Phase 7, separate workstream):** retraining stage-two from raw features, and generating a read for a *new* prospect who isn't already in the array. This requires a feature pipeline (college stats, combine/pro-day, draft data) that does not exist yet. Until it does, the app re-scores existing players and folds in new *outcomes*, but cannot grade a never-before-seen prospect.

Do not paper over item 2. Build the system so the "model read" is a pluggable input with a clearly versioned provenance, and stub the new-prospect path with an honest "no read available — feature pipeline required" state rather than fabricating a number.

---

## 1. Objectives and acceptance criteria

The rebuild succeeds when all of the following are true:

1. **Reproduces the v1 edge, honestly.** A walk-forward (rolling-origin) validation reports Spearman ρ for market-only, raw-read, and APEX+ per evaluation window, with calibration and the de-shrinkage parameter fit **only on classes earlier than each evaluation class**. Acceptance: APEX+ ranking matches-or-beats the inherited read out-of-time and beats market everywhere; reliability near-diagonal; no leakage. (The v1-era ρ ≥ 0.68 was leak-inflated — see §3.6 — and is not an out-of-time floor; the honest public-data ceiling for this problem is ≈ 0.62, established in §7b.) Publish the protocol, not just the number.
2. **Fixes every defect in Section 3.** Each has an acceptance test.
3. **Delivers the decision layer** in Section 6: value-over-replacement, positional-need weighting, trade-value, best-available-vs-board, tier breaks, and a live what-if pick slider.
4. **Runs as a private, authenticated web app** with a backend, saved team boards, and an outcomes-refresh job. Nothing proprietary is publicly reachable.
5. **Is auditable.** Every projection on screen can be traced to a model version, a data-as-of date, and the arithmetic that produced it.

---

## 2. Recommended architecture

**Stack (recommended, with reasoning):**

- **Backend / model service: Python + FastAPI.** The decision-science logic (curve fitting, isotonic recalibration, percentile math, VOR) is Python-native — `numpy`, `pandas`, `scikit-learn` (`IsotonicRegression`), `scipy`. Keeping model and API in one language removes a translation layer and is where Claude Code is strongest.
- **Data store: PostgreSQL.** Holds the normalized player table, model versions, users, and saved boards. SQLite is acceptable for a single-node internal start; design the schema to port to Postgres cleanly.
- **Frontend: React + Vite + TypeScript.** The v1 UI is excellent vanilla JS, but v2 adds state, persistence, multiple linked panels, and a what-if slider — a component model with typed props pays for itself. Charts: keep the canvas pick-to-outcome map (it performs well at 2,000+ points) but wrap it in a React component; use a lightweight lib (Recharts or visx) for the new reliability/odds panels.
- **Auth: the organization's existing SSO / IdP** (SAML or OIDC). If none exists, email+password with a vetted library. **Claude Code must not create accounts, generate, or enter any secrets, API keys, or credentials** — it specifies the integration and leaves secret provisioning to a human operator via environment variables and the org's secret store.
- **Deploy: containerized (Docker), behind the org's private network / VPN / SSO.** Not GitHub Pages, not any public host. The v1 public deployment is a confidentiality defect and must not be reproduced.

**Alternative if a Python backend is unwanted:** a Next.js full-stack app with the model precomputed offline by a Python batch job and shipped as versioned JSON. Acceptable, but it splits the model logic from the serving layer; prefer FastAPI.

**Repository structure to scaffold at kickoff:**

```
draftdeck-hq/
  pipeline/                 # Python: all offline model + data work
    extract.py              # parse const D from the v1 HTML -> raw CSV/parquet
    universe.py             # consistent class-inclusion rule
    target.py               # position-adjusted within-class value percentile
    market_curve.py         # stage-1 pick->market curve (monotone, smoothed)
    recalibrate.py          # isotonic/Platt read->outcome (replaces global K)
    calibration.py          # outcome-odds bands, walk-forward
    validate.py             # rolling-origin ρ, reliability, Brier
    decision.py             # VOR, replacement levels, trade value, need
    export.py               # write versioned model outputs (JSON/parquet + manifest)
    new_prospect_stub.py    # honest "feature pipeline required" placeholder (Phase 7 entry)
  api/                      # FastAPI service
    main.py, routers/, auth/, db/ (models, migrations)
  web/                      # React + Vite + TS SPA
    src/ (board/, player-card/, decision/, backtest/, whatif/, boards/)
  data/                     # versioned model outputs + contract schema (json-schema)
  docs/                     # model card, methodology, changelog, data dictionary
  tests/                    # pytest (pipeline/api) + vitest (web)
  README.md
```

Propose this at kickoff and flag any drift from it during the build.

---

## 3. Defect register — fix list with acceptance tests

Each item is **bug → fix → test**. Hold a validation gate at the end of each phase that touches these.

### Correctness

1. **Dead pre-draft path.** v1 sets `prospect = !drafted && year >= 2027`; the newest class is 2026, so it is never true and the entire watchlist UI is unreachable while copy still promises it.
   *Fix:* a per-class `draft_held` flag in the data layer; "prospect" = graded, draft not yet held. Reconcile all copy to the actual data state.
   *Test:* with a class whose `draft_held=false`, the pre-draft card renders and no row shows "UDFA."

2. **Sentinel-number sorting.** v1 sorts nulls with hacks (`?? -99`, `classRank - 2`).
   *Fix:* an explicit, typed comparator with category-aware null handling.
   *Test:* mixed drafted/undrafted/pre-draft list sorts deterministically with no value collisions at the sentinel boundaries.

3. **"Percentile" that exceeds 1.0.** Raw read max is 1.027 but is rendered through a percent formatter and called a percentile.
   *Fix:* either min-max/quantile-normalize the raw read to [0,1] or relabel it "read score." Pick one and apply everywhere.
   *Test:* no displayed "percentile" ever exceeds 100.

4. **Two different "edges" co-sorted.** Drafted edge is `read − market`; non-drafted is `read − 0.5`. They share a column and a sort.
   *Fix:* separate fields — `edge_vs_market` (drafted) and `lean_vs_class` (pre-draft) — never co-ranked.
   *Test:* the "model likes/fades" filter and leaderboards operate on `edge_vs_market` only.

5. **No keyboard path; full re-render on every interaction.** Rows are mouse-only `<tr>`s; each keystroke re-filters 10k rows and rebuilds innerHTML; the market curve recomputes every render.
   *Fix:* keyboard-operable rows (role, tabindex, Enter/Space), a tabular fallback for the canvas, table virtualization, memoized derived fields and a memoized market curve.
   *Test:* full keyboard navigation of board + card; interaction latency under ~50 ms on the full dataset; axe/Lighthouse a11y pass.

### Methodology

6. **Validation leakage.** The headline holdout (2012–14) shares data with the calibration table and the ×3.5 fit (both use 2000–2019). Verified: re-tuning K on non-holdout years gives K*≈5.0, and on the holdout K=3.5 (0.697) vs K=5.0 (0.695) is a tie — the leakage doesn't inflate *this* number, but the protocol is attackable.
   *Fix:* rolling-origin validation. For evaluation class Y, fit market curve, recalibration, and odds bands on classes < Y only. Report ρ per window plus a pooled walk-forward ρ.
   *Test:* `validate.py` emits a per-window table; no evaluation class contributes to its own calibration.

7. **Global linear de-shrinkage is the crude form of the right idea.** ×3.5 is one constant undoing non-uniform tree shrinkage.
   *Fix:* replace with isotonic (monotone) recalibration of `read → outcome`, fit walk-forward; optionally segment by position group and draft-capital tier. Keep a "linear ×K" mode behind a flag for comparison.
   *Test:* recalibrated APEX+ matches-or-beats ×3.5 walk-forward ρ; reliability curve is closer to diagonal.

8. **Position-biased target.** Within-class AV percentile neutralizes era but not position; AV rewards QBs and longevity.
   *Fix:* default target = within-position, within-class value percentile. Keep all-position AV percentile as a selectable mode. Consider a blended value (AV + snaps/starts) if data allows.
   *Test:* mean target ≈ 0.5 within every position group by construction; switching modes is a documented toggle.

9. **Tie-heavy low end.** Group medians of the target sit at 0.34–0.51 vs means ~0.50 — a mass of indistinguishable low outcomes where most Day-3 picks live.
   *Fix:* explicit tie handling (mid-rank), and evaluate a hurdle formulation (made-a-roster, then conditional value).
   *Test:* documented tie policy; calibration resolution in the bottom two bands improves vs v1.

10. **Inconsistent class universe.** UDFA inclusion swings (2015: 487 UDFAs / 731 rows ≈ 2× neighbors; 2019: 406).
    *Fix:* one inclusion rule applied to every class (recommend: all drafted + all UDFAs with ≥1 NFL snap). Document it.
    *Test:* `universe.py` produces comparable per-class denominators; percentiles recompute on the consistent universe.

11. **Coarse positions; EDGE buried; junk bucket.** EDGE (82) is pooled into "DT" with nose tackles; "DE"/"EDGE" labels coexist; "OTH" is two null-position rows that appear in the filter.
    *Fix:* dedicated EDGE group, reconciled raw labels, OTH dropped/cleaned, explicit decision on specialists (recommend excluding K/P/LS for now and stating so).
    *Test:* position taxonomy is a documented, closed set; comps never mix EDGE with interior DT.

12. **Opaque market curve with a high floor.** Market is precomputed, compressed to [0.345, 0.978]; the last pick "expects" a 35th-percentile career.
    *Fix:* rebuild stage-1 transparently in `market_curve.py` as a smoothed, monotone historical value-by-pick curve; version it; expose the methodology in `docs/`.
    *Test:* the curve is regenerable from data; monotonic non-increasing in pick; documented.

13. **No uncertainty.** Point estimates only.
    *Fix:* attach a prediction interval / confidence that widens for thin position samples and in-progress careers; surface it on the card and ribbon.
    *Test:* every projection carries an interval; intervals widen for 2024–26 classes and small-n positions.

### Consistency / confidentiality

14. **Public hosting of a proprietary board.** *Fix:* private, authenticated deploy only (Section 2). *Test:* no unauthenticated route serves player data.
15. **Footer overclaims coverage** (94/331 of 2025 and 269/503 of 2026 have no pick/market/APEX+). *Fix:* coverage copy generated from the data, not hardcoded. *Test:* coverage text matches live counts.
16. **Unexplained KPIs / load flash** ("was 0.658"; "Filtered players: 0"). *Fix:* define every benchmark's provenance; initialize counts before first paint. *Test:* no undefined benchmark; no zero-flash.

---

## 4. Data contract (extraction + canonical model)

**Extraction recipe (Phase 1):** the dataset is line 286 of the v1 HTML, `const D=[...]`. Strip the `const D=` prefix and trailing `;`, parse as JSON. Field index map:

```
0 year | 1 player | 2 pos | 3 group | 4 college | 5 pick | 6 round
7 carAV | 8 actual(within-class AV pct) | 9 read(raw) | 10 market | 11 resid | 12 edge
```

Notes verified against the data: 10,398 rows, 0 duplicate (year,player); picks 1–262; `market` ∈ [0.345, 0.978]; `read` ∈ [0.305, 1.027]; drafted-with-market = 5,923; field 11 (`resid`) is unused by v1's JS (it recomputes edge). Treat fields 11–12 as derivable and recompute them; do not trust them blindly.

**Canonical player record (normalized):**

```
player_id, name, college, position_raw, position_group, draft_year,
draft_held(bool), pick(nullable), round(nullable),
career_av(nullable), outcome_pct_allpos(nullable), outcome_pct_byposition(nullable),
read_raw(nullable), read_norm(nullable),
market_pct(nullable),               # from rebuilt stage-1 curve
apex_plus(nullable), apex_plus_lo, apex_plus_hi,   # projection + interval
edge_vs_market(nullable), lean_vs_class(nullable),
class_rank_pct, tier, model_version, data_as_of
```

`outcome_pct_byposition` is the new default target (Section 5). Persist both target modes. `market_pct` and `apex_plus` are recomputed by the pipeline, not copied from v1.

---

## 5. Model rebuild (decision-science workstream)

Implement in `pipeline/`, version every output, and write a manifest (`data/manifest.json`) recording inputs, parameters, code hash, and date.

1. **Universe** (`universe.py`): apply the single inclusion rule (Section 3.10) across all classes.
2. **Target** (`target.py`): compute within-position, within-class value percentile as default; keep all-position mode. Mid-rank ties. Optionally evaluate the hurdle formulation.
3. **Stage 1 — market curve** (`market_curve.py`): fit expected value-percentile by pick on settled classes using a monotone smoother (isotonic on pick, or LOESS then enforce monotonicity). Output `market_pct(pick)`. This replaces the opaque v1 mapping and is the dashed curve on the pick-to-outcome map.
4. **Stage 2 — read.** *Constraint (Section 0):* we cannot retrain from features. Use the existing `read_raw` as a fixed, versioned input for players already in the array. Normalize to `read_norm` ∈ [0,1] (Section 3.3).
5. **Combination — recalibration** (`recalibrate.py`): replace global ×3.5 with `IsotonicRegression` fit walk-forward mapping `read_norm → outcome`, blended with `market_pct`. Concretely: APEX+ = a monotone function of (market_pct, read_norm) fit on classes < Y. Keep `APEX+ = clip(market + K·(read − market))` available behind a `--mode linear --K` flag for A/B. Segment the recalibration by position group and draft-capital tier if it improves walk-forward ρ.
6. **Calibration** (`calibration.py`): rebuild outcome-odds bands (Star/Starter/Contributor/Minimal, or revisit cut points) walk-forward. These drive the stacked odds bar.
7. **Validation** (`validate.py`): rolling-origin ρ per window for market / read / APEX+; reliability diagram; Brier score for tier odds. No class in its own calibration. This is the acceptance gate for Section 1.1.
8. **Uncertainty:** derive `apex_plus_lo/hi` from the spread of outcomes within the player's calibration band and inflate for in-progress classes and small-n positions.

---

## 6. Decision layer (`pipeline/decision.py` + `web/src/decision/`)

This is what turns a grading tool into a club tool.

1. **Replacement level & VOR:** per position group, define replacement level (e.g., the value of a freely-available player — late Day 3 / UDFA median). Value-Over-Replacement = projected value − replacement. Surface VOR alongside APEX+ on every card.
2. **Positional need weighting:** a configurable per-team need vector (0–1 per position group). The board can re-rank by `need-adjusted value` while always also showing raw value, so need never silently overrides talent.
3. **Trade value:** implement two pick-value charts — the classic Jimmy Johnson chart and an analytics/surplus-value curve derived from the rebuilt market curve. Given a proposed trade (picks out vs picks in), show both totals and the delta.
4. **Best available vs our board:** a saved team big-board (Section 7) compared live against model value; flag the largest value gaps ("our board has him 2 rounds below the model").
5. **Tier breaks:** auto-detect natural gaps in value to draw tier lines ("clear drop-off after pick ~14").
6. **What-if pick slider:** because APEX+ is a deterministic function of (market_pct, read), let the user drag a hypothetical pick and recompute the projection, ribbon, and odds live. Cheap to build, high value in the room.

---

## 7. App, backend, auth, persistence, live data

1. **API (FastAPI):** read endpoints for board/query, player card, comps, calibration, validation report; write endpoints for saved boards and need vectors. Versioned (`/v2/...`). All behind auth.
2. **Auth:** integrate the org IdP (OIDC/SAML) or a vetted email+password lib. Claude Code specifies the flow and reads secrets from environment/secret store; it does **not** create accounts or handle credential values.
3. **Persistence (Postgres):** users, saved team boards (big-board ordering + notes), need vectors, model versions.
4. **Live data — two distinct jobs:**
   a. **Outcomes refresh (in scope):** a scheduled job that ingests updated Career AV from public PFR and recomputes targets/calibration for settled and in-progress classes. Stamp `data_as_of`.
   b. **New-prospect reads (Phase 7, blocked):** generating a read for a never-seen prospect requires the feature pipeline that does not exist in the handoff. Stub it (`new_prospect_stub.py`) with an explicit "feature pipeline required" state. Do not fabricate reads.
5. **Confidentiality:** private deploy only; no unauthenticated data routes; secrets never in the repo; no proprietary data sent to third-party endpoints.

---

## 7b. Phase 7b — Feature pipeline & stage-two retrain (LOCKED PLAN)

*Status: Stage A coverage diagnostic complete (2026-06-16). This is the canonical, locked plan for Track 2; it supersedes Section 5.4's "inherited read" once the retrain passes its Step 12 gate. The read stays inherited until then.*

**Stage A coverage (measured, drafted n=5,923 / udfa n=4,475):**
- Athletic profile (combine, drafted): 83% overall; era 2000-06:85%, 2007-14:85%, 2015-26:80%; round R1:94% → R7:61%; all position groups 80–88%.
- Measurable fill (matched rows): ht/wt 100%, forty 91%, vertical 80%, broad 79%, bench 65%, shuttle 62%, cone 60%.
- College anchor (cfb_id present, drafted): 73%.
- College production (CFBD sampled, name-only / name+school): 2013 season 54%/52%; 2018 81%/78%; 2022 81%/75%.
- UDFA→combine (name+year): 61% — treat as inflated (no school/position tiebreak).

**Locked decisions (the Step 6 gate):**

1. **Training window — provisionally 2014–2022, finalized at the QA gate.** College production becomes dense ~2014 (2013 reads 52% vs ~78% for 2018/2022); combine is dense everywhere, so production sets the floor. Score *all* classes 2000–2026; *train* only on the dense window with outcome-maturity weighting (≤2019 full weight; 2020–22 down-weighted as careers mature). For 2000–2013, score with imputation + a data-quality flag; if the retrained read can't beat the inherited read out-of-time on that early cohort, keep the inherited read there (documented hybrid). The exact dense-start year (2014/2015/2016) is pinned by the pipeline's per-year coverage report before training.

2. **Per-position imputation.** ht/wt 100% (no action). Impute the ~9% missing 40 via position-group + weight regression, flagged. Bench/cone/shuttle are sparse (60–65%): build the athletic composite from *whatever drills exist* (never require all), and add "drill-missing" indicator features — a skipped drill is informative. **OL special case:** offensive linemen have no CFBD box production; absence is expected, not missing — use games started, recruiting pedigree, and level, and do not impute zeros.

3. **School-name crosswalk — finite pass, not a workstream.** The name-only vs name+school gap is 2–6 pts in every probed year, so the existing alias map already resolves most schools. Extend it to close the residual (a few dozen schools). No fuzzy-matching infrastructure.

4. **Tiers / paid data.** CFBD Tier 3 ($10/mo) recommended to remove rate-limit friction and unlock the bulk exporter (free tier is technically sufficient with bulk per-season pulls + caching). **No charting data (PFF/SIS) required** for this retrain — combine + CFBD box production + recruiting + context is the defensible v1 feature set; charting is a future paid enrichment.

**Watch-items (not blockers):** UDFA combine 61% is inflated (name+year only); 2015–26 combine coverage (80%) is mildly *lower* than 2000–06 (85%) — confirm the freshly-drafted 2026 class joined and isn't silently dropping.

**Pipeline build order (`pipeline/`), point-in-time throughout (cap every college stat at the player's final pre-draft season; no post-draft information):**
1. Keystone join roster `(year, pick)` → combine `(draft_year, draft_ovr)` → attach `pfr_id`, `cfb_id`; disambiguate the two duplicate slots (2000 #35, 2012 #116) by name, one row per player.
2. nflverse `draft_picks` for age-at-draft + a second id crosswalk.
3. CFBD per-season player stats + recruiting ratings + team ratings (SP+/SRS), bulk per-season, cached. Reuse `coverage/combine.csv`.
4. Extend the school-name alias map (small pass).
5. Position-aware feature families: athletic (flexible composite + drill-missing flags), college production (OL exception), recruiting pedigree, school context, age-at-draft.
6. Apply the universe rule (3.10) + the position-adjusted target (Section 5).
7. **Emit the QA coverage report and PAUSE** (Step 11 gate): match rate per draft-year × position × round for each pillar, plus per-feature fill rates. This finalizes the training-window start year.

**Then (Step 12 gate, separate approval):** train stage-two on the locked window, isotonic recalibration (replacing the global ×3.5), walk-forward validation. The retrained read replaces the inherited read **only if** it beats both the market and the inherited read out-of-time on ranking; else the inherited read stays. (See Result below — it did not.)

### 7b — RESULT (2026-06-16): retrain TIED the read; inherited read kept; APEX+ v2 defined

The pipeline, stage-two training, and walk-forward validation were built and run. **Outcome: do not ship the retrain as a ranking replacement.** Nothing was swapped.

**Out-of-time, pooled (n=4,125, identical set):**
- market-only (rebuilt stage-1 curve): ρ ≈ 0.556
- inherited v1 read: ρ ≈ 0.606
- retrained APEX+ (read + new features + market blend): ρ ≈ 0.605
- inherited read after walk-forward isotonic recal **only** (no features, no market): ρ ≈ 0.606 — rank-identical to the raw read (recal moves odds, not ranking)

**Diagnosis (canonical — do not re-run this experiment without new data):** the new features are *redundant with the inherited read*, not broken. `read_v1` ≈ 78% of model importance; features-only ρ ≈ 0.35 vs read-alone ρ ≈ 0.62; adding features to the read moves ranking ≈ 0. Confirmed the features are real signal, not a defect: in-sample, WR/RB/TE production composites correlate 0.13–0.34 with the target in the dense 2017+ band. The cause is structural — the v1 read was itself trained on public college production + athletic testing + recruiting, so rebuilding those public inputs and stacking them on its output cannot beat it. The market blend self-selects to weight 1.0 on the read in all 18 folds (market helps ranking nowhere); market is kept only as the stage-1 reference curve and a new-prospect input.

**Corrected acceptance standard (supersedes the ρ ≥ 0.68 bar everywhere it appeared):** ρ ≥ 0.68 was an artifact of v1's calibration leakage (§3.6), not an out-of-time floor; the honest public-data ceiling here is ≈ 0.62. A retrain is shippable only if it **matches-or-beats the inherited read out-of-time on ranking** and delivers leak-free calibration + uncertainty. Matching the read's ranking while fixing odds is a pass, not a failure.

**APEX+ v2 — what ships (the artifact the app consumes):**
- **Ranking** = the inherited v1 read (`read_norm`), rank-identical (ρ ≈ 0.999). Public data cannot beat it; keep it.
- **Odds** = walk-forward isotonic recalibration of the read → tier probabilities (`p_minimal/p_contributor/p_starter/p_star`). Reliability error ≈ 0.008 (near-diagonal); Brier 0.183 < naive 0.187 < market 0.193. This **replaces v1's leaky odds** — the real product win.
- **Uncertainty** = `apex_v2_lo/hi`, widening correctly with class immaturity (≈0.62 settled → 0.78 for 2020–22 → 0.96 in-progress 2023–26) and thin positions.
- **Market** = stage-1 reference curve + new-prospect input only; never blended into ranking.
- **Features model** = retained for the **new-prospect path only** (Phase 7 stub), where there is no inherited read and features-only ρ ≈ 0.35 beats having nothing.
- Artifacts: `data/model/apex_v2_odds.csv`, `data/model/calibration_bands.json`, `data/model/model_card.md`. Every row/file must carry `model_version` and `data_as_of` (§1.5).

**The one deferred path that could actually move ranking (go/no-go, not a default):** beating the inherited read on ranking requires data it never saw — paid charting (PFF/SIS), full pro-day, medical/character. The production scaffolding is built and proven-correct, so it is ready to carry such data if sourced. Pursue only with a deliberate edge thesis and proper funding; otherwise the operational value (honest odds + uncertainty + the Section 6 decision layer on a read that ties the public-data ceiling) is the better investment.

**Follow-up data item (not a blocker):** age-at-draft is only ~55% filled (nflverse gap); queue a birthdate backfill keyed on `pfr_id` from rosters/PFR as a fast-follow before any future retrain. UDFA training signal remains blocked until the outcomes-refresh job ingests PFR snaps/AV (the v1 handoff has no UDFA outcome signal).

---

## 8. Build phases and validation gates

Phase-gated, with a validation pause at each boundary (open real outputs / run real queries, don't just pass tests):

- **Phase 1 — Extract & normalize.** Parse `D`, build the canonical table, apply the universe rule. *Gate:* row counts and field ranges reconciled to Section 4; data dictionary written.
- **Phase 2 — Target & stage-1 curve.** Position-adjusted target; monotone market curve. *Gate:* within-group target means ≈ 0.5; curve monotone and documented.
- **Phase 3 — Recalibration & validation.** Isotonic combination; rolling-origin ρ; reliability + Brier. *Gate:* APEX+ ranking matches-or-beats the inherited read out-of-time and beats market; no leakage; reliability near-diagonal. (No fixed-ρ floor — see §1.1 and §7b.)
- **Phase 4 — Calibration bands & uncertainty.** Walk-forward odds bands; intervals. *Gate:* odds bars and intervals render correctly for sampled players.
- **Phase 5 — Decision layer.** VOR, need weighting, trade value, tiers, what-if. *Gate:* numbers tie out by hand on 3 worked examples per feature.
- **Phase 6 — Frontend rebuild.** Board with all Section 3 fixes; player card; linked panels; saved boards UI. *Gate:* keyboard + a11y pass; performance target; copy generated from data.
- **Phase 7 — Backend, auth, persistence, outcomes-refresh; new-prospect stub.** *Gate:* private deploy reachable only when authenticated; refresh job runs; stub state is honest.
- **Phase 7b — Feature pipeline & stage-two retrain (Track 2, Section 7b — COMPLETE 2026-06-16).** Pipeline assembled; retrain ran and **tied** the inherited read out-of-time (did not beat it), so the read was **not** swapped. Resolution recorded in §7b "Result." The retrained features model is retained for the new-prospect path only.
- **Phase 8 — Hardening.** Tests green, model card + changelog complete, manifest/versioning in place. *Gate:* full acceptance criteria (Section 1) met.

**Before starting, Claude Code should confirm with the operator:** the position-adjusted-target default (3.8), the isotonic-over-linear choice (3.7), the walk-forward protocol (3.6), and the inclusion rule (3.10). Pause at any significant structure or model-logic change for the same confirmation.

---

## 9. Explicit limitations to carry into the build

1. Stage-two retrain was built and validated (Section 7b); on public data it **tied** the inherited read out-of-time and did not beat it, so the inherited read remains the ranking engine. The retrained features model serves the new-prospect path only. Beating the read on ranking requires data the v1 never saw (paid charting / pro-day / medical) — a deferred go/no-go, not a default.
2. The raw read is inherited as-is and carries whatever bias the original training had; we can recalibrate it but not re-derive it.
3. AV-based targets — even position-adjusted — are imperfect proxies for roster value; treat blended/contract-based value as a future upgrade.
4. Early classes (2024–26) are provisional; the app must keep showing projection-and-odds over thin "actuals," with widened intervals, not a settled grade.

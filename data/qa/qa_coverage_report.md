# DraftDeck HQ — Phase 7b Feature-Coverage QA Report

> **Gate state: PAUSED before stage-two training (Step 11).** This report finalizes the training-window start year. No model has been fit.

Roster rows: **10,398** · report scope (minus OTH): **10,396** · supervised training universe: **5,923** (drafted-only).
Headline tables below are over the **5,923 drafted** players; **4,473 UDFA** rows have features assembled but no training target (see readiness section).

> **Universe note.** Universe rule (spec 3.10) = all drafted + UDFAs with >=1 NFL snap. The handoff carries NO career-AV/snap signal for undrafted players (all 4112 undrafted carav==0, 363 null), so the UDFA-with-snap branch matches 0 players and the supervised universe collapses to drafted-only. Including UDFAs as a training TARGET is BLOCKED pending a PFR snaps/AV ingest (Track-2 data item). UDFA *features* are assembled and reported under 'UDFA feature-readiness' so they are ready when that lands.

> **Method note.** cfbd_match here = matched to a CFBD player-season anywhere in the point-in-time window [draft_year-6, draft_year-1], preferring a school match but accepting name-only. Stage A probed a SINGLE prior season with name+school, so pipeline rates are expectedly higher than the Stage A anchors — not inflation. cfbd_production additionally requires position-appropriate box stats and excludes OL by design (spec 7b.2).

## (!) Data-freshness flags

- draft 2026: combine 0% but cfbd_match 88% — the nflverse combine release has not backfilled draft_year/draft_ovr for this class yet, so the (year,pick) keystone finds no combine row. The class DID join on the CFBD side; the athletic pillar returns once nflverse updates (or via a name+season combine fallback). NOT a silent drop.

## Overall pillar match rate (drafted) + Stage A reconciliation

| pillar | this run (drafted) | Stage A |
|---|---:|---:|
| combine | 82.5% | 83.0% |
| cfb_id_anchor | 71.9% | 73.0% |
| cfbd_match | 50.6% | (single-season probe; see method note) |
| cfbd_production | 37.3% | — (OL excluded by design) |
| recruiting | 63.8% | — |
| school_context | 89.6% | — |

Single-season probe tie-out (pipeline uses a multi-season window, so >=):
- draft 2014: cfbd_match **60.5%** vs Stage A name+school 52.0%
- draft 2019: cfbd_match **90.6%** vs Stage A name+school 78.0%
- draft 2023: cfbd_match **84.8%** vs Stage A name+school 75.0%

## CFBD player-season coverage by season — *the production-density driver*

College production can only be as dense as CFBD's player-season data. A player's final pre-draft season is `draft_year-1`, so a season's density caps the production coverage of the class drafted the next year.

| season | player-season rows | tier |
|---|---:|---|
| 2000 | 0 | empty |
| 2001 | 0 | empty |
| 2002 | 0 | empty |
| 2003 | 0 | empty |
| 2004 | 8 | sparse |
| 2005 | 60 | sparse |
| 2006 | 499 | sparse |
| 2007 | 1,170 | sparse |
| 2008 | 2,068 | sparse |
| 2009 | 3,068 | FBS-regulars |
| 2010 | 3,194 | FBS-regulars |
| 2011 | 3,292 | FBS-regulars |
| 2012 | 3,626 | FBS-regulars |
| 2013 | 4,175 | FBS-regulars |
| 2014 | 4,235 | FBS-regulars |
| 2015 | 4,329 | FBS-regulars |
| 2016 | 9,592 | dense (full rosters) |
| 2017 | 10,023 | dense (full rosters) |
| 2018 | 10,421 | dense (full rosters) |
| 2019 | 10,335 | dense (full rosters) |
| 2020 | 7,310 | FBS-regulars |
| 2021 | 10,798 | dense (full rosters) |
| 2022 | 13,155 | dense (full rosters) |
| 2023 | 12,639 | dense (full rosters) |
| 2024 | 12,848 | dense (full rosters) |
| 2025 | 13,449 | dense (full rosters) |

## Pillar match rate by DRAFT YEAR (drafted) — *the training-window finder*

Watch `cfbd_production`: it steps from ~29% (2010–2016) to ~78% at **draft 2017** (CFBD season 2016, when coverage went full-roster).

| year | n | combine | cfb_id_anchor | cfbd_match | cfbd_production | recruiting | school_context |
|---|---|---|---|---|---|---|---|
| 2000 | 170 | 83.5 | 38.8 | 0.0 | 0.0 | 0.0 | 0.0 |
| 2001 | 191 | 86.4 | 60.2 | 0.0 | 0.0 | 0.0 | 91.1 |
| 2002 | 173 | 87.3 | 61.8 | 0.0 | 0.0 | 1.2 | 87.3 |
| 2003 | 177 | 87.6 | 63.8 | 0.0 | 0.0 | 1.1 | 94.9 |
| 2004 | 175 | 89.1 | 65.7 | 0.0 | 0.0 | 8.0 | 93.1 |
| 2005 | 218 | 79.4 | 55.0 | 0.5 | 0.0 | 22.0 | 90.8 |
| 2006 | 216 | 82.4 | 67.1 | 0.0 | 0.0 | 40.3 | 90.3 |
| 2007 | 219 | 77.6 | 67.6 | 0.0 | 0.0 | 58.9 | 88.1 |
| 2008 | 228 | 87.7 | 73.7 | 0.4 | 0.0 | 64.0 | 87.3 |
| 2009 | 239 | 81.6 | 72.8 | 2.1 | 0.0 | 63.2 | 90.0 |
| 2010 | 238 | 82.8 | 75.6 | 65.5 | 27.7 | 70.6 | 91.2 |
| 2011 | 236 | 88.1 | 77.5 | 64.4 | 29.2 | 72.5 | 90.7 |
| 2012 | 233 | 85.4 | 74.7 | 58.4 | 28.3 | 78.5 | 91.0 |
| 2013 | 241 | 88.8 | 73.4 | 67.6 | 31.1 | 80.9 | 88.8 |
| 2014 | 243 | 87.7 | 80.7 | 60.5 | 28.8 | 75.7 | 88.5 |
| 2015 | 244 | 83.2 | 77.5 | 58.6 | 29.5 | 80.3 | 90.6 |
| 2016 | 245 | 84.9 | 79.2 | 65.3 | 29.8 | 81.2 | 91.0 |
| 2017 | 237 | 88.2 | 83.5 | 81.9 | 78.1 | 80.6 | 91.1 |
| 2018 | 239 | 84.9 | 76.6 | 88.3 | 78.7 | 82.0 | 91.2 |
| 2019 | 234 | 85.5 | 82.1 | 90.6 | 79.5 | 84.6 | 91.9 |
| 2020 | 209 | 99.0 | 96.2 | 87.1 | 76.6 | 86.1 | 95.7 |
| 2021 | 198 | 75.3 | 73.2 | 87.4 | 74.7 | 91.9 | 95.5 |
| 2022 | 208 | 97.6 | 91.3 | 85.1 | 73.6 | 90.4 | 93.8 |
| 2023 | 210 | 84.8 | 83.8 | 84.8 | 79.0 | 85.7 | 99.0 |
| 2024 | 231 | 86.6 | 86.6 | 83.5 | 73.2 | 85.3 | 99.6 |
| 2025 | 237 | 89.9 | 89.0 | 88.6 | 78.5 | 87.8 | 99.2 |
| 2026 | 234 | 0.0 | 0.0 | 87.6 | 76.1 | 79.5 | 98.3 |

## Pillar match rate by POSITION GROUP (drafted)

OL `cfbd_production` is ~0 **by design** (spec 7b.2: no box stats expected; OL lean on recruiting + school context + age).

| grp | n | combine | cfb_id_anchor | cfbd_match | cfbd_production | recruiting | school_context |
|---|---|---|---|---|---|---|---|
| DB | 1215 | 80.7 | 72.9 | 60.6 | 36.1 | 64.0 | 88.1 |
| DT | 1006 | 82.5 | 70.3 | 43.7 | 35.4 | 64.8 | 90.9 |
| LB | 679 | 84.1 | 77.0 | 54.5 | 32.0 | 64.4 | 91.5 |
| OL | 1061 | 79.5 | 54.1 | 23.5 | 0.0 | 59.6 | 88.0 |
| QB | 299 | 87.6 | 83.3 | 59.2 | 59.2 | 68.9 | 88.6 |
| RB | 543 | 85.6 | 81.4 | 61.1 | 61.1 | 66.1 | 90.8 |
| TE | 345 | 83.2 | 78.6 | 63.5 | 62.9 | 62.9 | 91.3 |
| WR | 775 | 83.7 | 78.5 | 61.4 | 60.9 | 64.6 | 89.7 |

## Pillar match rate by ROUND (drafted: R1–R7)

| round_lbl | n | combine | cfb_id_anchor | cfbd_match | cfbd_production | recruiting | school_context |
|---|---|---|---|---|---|---|---|
| R1 | 759 | 94.3 | 89.1 | 52.3 | 35.8 | 75.6 | 96.4 |
| R2 | 789 | 93.4 | 82.4 | 50.8 | 37.8 | 66.5 | 91.6 |
| R3 | 886 | 92.1 | 80.8 | 51.4 | 37.2 | 63.7 | 90.1 |
| R4 | 863 | 85.5 | 73.8 | 50.3 | 38.6 | 61.8 | 89.1 |
| R5 | 961 | 82.2 | 68.6 | 50.5 | 38.2 | 59.5 | 86.6 |
| R6 | 940 | 68.8 | 57.9 | 49.3 | 36.5 | 60.1 | 86.8 |
| R7 | 725 | 61.4 | 52.1 | 50.2 | 36.8 | 61.8 | 88.0 |

## Per-feature fill rate — general (% non-null over drafted universe)

- `ht`: 84.8%
- `wt`: 84.8%
- `forty`: 77.9%
- `forty_filled`: 84.9%
- `athletic_composite`: 85.0%
- `n_drills_present`: 100.0%
- `stars`: 63.8%
- `rating`: 63.8%
- `ranking`: 63.8%
- `sp_rating`: 89.3%
- `srs_rating`: 88.3%
- `conference`: 89.3%
- `is_fbs`: 100.0%
- `age_at_draft`: 96.6%
- `outcome_pct_byposition`: 92.0%

## Production-feature fill rate (% non-null over 2,999 CFBD-matched drafted players)

_Columns are position-specific by design — e.g. passing yards exist only for QBs, defensive tackles only for defenders._

- `car_passing_YDS`: 15.8%
- `car_rushing_YDS`: 38.1%
- `car_receiving_YDS`: 42.5%
- `car_defensive_TOT`: 58.9%
- `car_defensive_SACKS`: 58.9%
- `fin_passing_YDS`: 11.7%
- `fin_rushing_YDS`: 32.1%
- `fin_receiving_YDS`: 38.0%
- `fin_defensive_TOT`: 51.7%
- `dominator_rec`: 38.0%
- `dominator_rush`: 32.1%
- `rec_yd_share`: 38.0%
- `rush_yd_share`: 32.1%

## UDFA feature-readiness (4,473 undrafted rows, features-only — blocked from training pending PFR AV)

- `combine`: 41.4%
- `cfbd_match`: 56.9%
- `cfbd_production`: 44.5%
- `recruiting`: 65.9%
- `school_context`: 86.9%

## Recommendation to finalize the training window

- **Production density** (the binding pillar) reaches its full-roster regime at **draft year 2017** (CFBD season 2016). 2010–2016 is a usable but thinner middle tier (~60% match / ~29% box production, FBS regulars only); pre-2010 has effectively no CFBD production.
- **Athletic + recruiting + school context** are dense well before that, so production sets the floor.
- Suggested options for the operator: a **dense window 2017–2022** (full-roster production, mature outcomes) — tighter than the provisional 2014–2022 — or **2014–2022 with a production-density flag** for 2014–2016. Score all classes 2000–2026; 2026 athletics await the nflverse backfill.
- **No training has run.** Awaiting operator sign-off on the start year.

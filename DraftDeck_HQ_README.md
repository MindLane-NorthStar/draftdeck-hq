# DraftDeck HQ — Project README (read this first)

One-read orientation for any chat running alongside the DraftDeck HQ build. The
project instructions cover *how* I work; this file covers *where things stand* and
*which file answers what*.

**Project home:** `C:\Users\jlull\Joe's Projects\Apps - Personal\DraftDeck HQ`
**App / repo:** DraftDeck HQ (`draftdeck-hq`) · **Metric:** APEX+ (unchanged)
**Implementation:** Claude Code · **This project:** strategy, decision science, review

---

## Where things stand (as of 2026-06-16)

**Phase: model frozen as APEX+ v2; app wiring next.** Stage A, the feature pipeline,
the stage-two retrain, and walk-forward validation are all complete. The retrain
**tied** the inherited read out-of-time on ranking (public data can't beat a read
already trained on public data) and was **not** swapped — see Spec §7b "Result" for the
canonical write-up.

**What ships — APEX+ v2:** inherited v1 read for **ranking** (unchanged) + walk-forward
isotonic **odds** (replaces v1's leaky bands; reliability error ≈0.008) + **uncertainty
intervals**; market is reference-only; the features model serves the new-prospect path
only. Artifacts: `data/model/apex_v2_odds.csv`, `calibration_bands.json`, `model_card.md`.

**Immediate next action (Track 1, app session):** wire the APEX+ v2 odds/intervals into
the player card, ribbon, and backtest panels — replacing v1's leaky odds while the
inherited read keeps driving the ranking. Then the Section 6 decision layer, then auth +
private deploy (Convergence).

**Deferred go/no-go:** the only path to beating the read on *ranking* is data it never
saw (paid charting / pro-day / medical). Scaffolding is built and ready; pursue only
with a funded edge thesis.

*(Update this section as gates clear so a fresh chat always lands on the current step.)*

---

## The files in this project

- **`DraftDeck_HQ_Rebuild_Spec.md`** — the canonical build spec for Claude Code. Defect
  register with acceptance tests, target architecture, model rebuild, decision layer,
  the 8 phase gates, and the binding constraint. *Read this for any build question.*
- **`DraftDeck_HQ_Build_Runbook.md`** — the ordered, do-this-then-that checklist.
  Scoped so Claude Code executes and you approve at each GATE. Start here to act.
- **`apex_feature_coverage.py`** — one-shot diagnostic that measures how much athletic /
  college / anchor data is recoverable for the 10,398 players before any pipeline work.
- **`DraftDeck_HQ_README.md`** — this file.

---

## What's already locked (don't re-open without reason)

- **Reframe:** reconstruct the right pre-draft feature set and **retrain stage-two**
  against the existing outcomes — do **not** reverse-engineer the v1 black box.
- **Architecture:** full platform — Python/FastAPI model+API, React/Vite/TS frontend,
  Postgres, **private auth-gated** deploy (never public).
- **Model defaults (toggleable):** position-adjusted within-class target; isotonic
  recalibration replacing the global ×3.5; clean **walk-forward** validation.
- **Data sources:** nflverse combine (athletic profile; free; carries the
  `pfr_id`/`cfb_id` keystone crosswalk) + CollegeFootballData (college production; API
  key in local `.env`); everything **point-in-time**, no post-draft leakage.
- **Known data-cleaning items:** duplicate draft slots (2000 #35, 2012 #116), DE/EDGE
  label mixing, the 2-row "OTH" junk bucket, inconsistent UDFA universe across years.

---

## How the build flows

After Stage A, two tracks run in parallel and converge at integration: **Track 1** (app
rebuild on the inherited read — Claude Code can start anytime) and **Track 2** (feature
pipeline + retrain — gated on the Stage A coverage numbers). Every phase ends at a GATE
where you review real output before continuing.

**Acceptance guardrail:** the retrained APEX+ must beat **both** the draft market and the
inherited v1 read out-of-time. If it doesn't, we stop and diagnose — we never ship a
model worse than what we already have.

---

## Where I (this project) enter

Two checkpoints, both lightweight copy/paste:
1. **Coverage numbers** (Runbook Step 5) → I lock the feature plan and hand you the
   Track 2 kickoff prompt.
2. **Validation report** (Runbook Step 12) → I confirm the retrained model earns the
   swap, or we diagnose.

Everywhere else, Claude Code executes and you approve its gates.

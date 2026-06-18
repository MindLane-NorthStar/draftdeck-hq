# DraftDeck HQ — Build Runbook

Re-scoped so **Claude Code does the hands-on work and you approve.** Companion to
`DraftDeck_HQ_Rebuild_Spec.md`.

Project home (your folder):
`C:\Users\jlull\Joe's Projects\Apps - Personal\DraftDeck HQ`

> **Quoting note:** that path has spaces *and* an apostrophe, so any command that
> names it must wrap it in **double quotes**, e.g.
> `cd "C:\Users\jlull\Joe's Projects\Apps - Personal\DraftDeck HQ"`.
> Once Claude Code is running inside the folder, you won't need to retype it.

---

## What you personally touch (the whole project)

This is the honest answer to "is this scoped for minimal hands-on work?" Across the
entire build, the only things that require **you** are:

1. **Start Claude Code in the folder and tell it where `index.html` is.** Seconds.
2. **Get the free CFBD key and paste it into a local `.env` file.** One credential
   step — an agent can't create your account or receive the key through my chat.
3. **Say go / no-go at each GATE** after Claude Code shows you its output. This is
   judgment, and it's the part that *should* stay with you.
4. **Configure authentication and approve the production deploy.** Secrets and a
   live deploy of a proprietary tool must not happen on an agent's authority.
5. **Paste two results back to me** — the coverage numbers and the validation report
   — at the two points where my read changes the plan. Lightweight copy/paste.

Everything else — folders, installs, pulling data, building the pipeline, training the
model, scaffolding and coding the app, running every validation — is Claude Code.

Markers below: **GATE** = stop, look, approve. **You only** = an agent can't do it.

---

## STAGE A — Measure what's recoverable (Claude Code runs it)

**Step 1 — Open Claude Code in the project folder.**
Open PowerShell, then:
```
cd "C:\Users\jlull\Joe's Projects\Apps - Personal\DraftDeck HQ"
claude
```
(If `claude` isn't installed yet, install Claude Code from
`https://www.claude.com/claude-code` first, then re-run the two lines.)

**Step 2 — Drop four files into that folder** (drag-and-drop in File Explorer):
`DraftDeck_HQ_Rebuild_Spec.md`, this runbook, `apex_feature_coverage.py`, and the v1
`index.html`. That's the last manual file handling you do.

**Step 3 — Hand Claude Code one instruction.** Paste this into Claude Code:
> Read `DraftDeck_HQ_Rebuild_Spec.md` and `DraftDeck_HQ_Build_Runbook.md` for context.
> Create a `coverage` subfolder, move `index.html` and `apex_feature_coverage.py` into
> it, install pandas and requests, run the script, and show me the block it prints
> between the `=== PASTE THIS BACK ===` markers. Note the folder path has spaces and an
> apostrophe — quote it in any command.

Claude Code now does the folder setup, the installs, and the run. You watch.

**Step 4 — (You only, recommended) Add the CFBD key for the college-production probe.**
This is optional; skipping it only omits one diagnostic.
1. Go to `https://collegefootballdata.com/key`, enter your email, submit, and copy the
   key from the email you receive.
2. In the project folder, create a file named `.env` containing exactly one line:
   `CFBD_API_KEY=paste-your-key-here`
3. Tell Claude Code: *"Read CFBD_API_KEY from the .env file and re-run the coverage
   script, then add .env to .gitignore."*
The key stays on your machine, never enters my chat, and never gets committed.

**Step 5 — Send me the result.** Copy the `PASTE THIS BACK` block Claude Code surfaced
and paste it into our chat. (It contains no secrets.)

**Step 6 — GATE: I lock the feature plan.** From your numbers I finalize the training
window, the per-position imputation strategy, the school-name crosswalk scope, and
whether you need a paid CFBD tier or charting data — and I hand you the Track 2 kickoff
prompt to paste into Claude Code.

---

## After Stage A: two tracks, both run by Claude Code

The **app rebuild** (Track 1) runs on the inherited read and needs nothing from the
feature work, so Claude Code can start it immediately. The **feature pipeline + retrain**
(Track 2) waits on the Step 6 plan. You approve gates in both.

---

## TRACK 1 — Rebuild the app (Claude Code, start anytime)

**Step 7 — Kick off the scaffold + Phase 1.** Paste into Claude Code:
> Using this folder as the repo root, scaffold the structure from the architecture
> section of `DraftDeck_HQ_Rebuild_Spec.md`, then run Phase 1 (extract & normalize) from
> the `const D=[...]` array in `coverage/index.html`. Handle the two cleaning items the
> spec flags — the duplicate draft slots (2000 #35, 2012 #116) resolve to one player
> each, and the `DE`/`EDGE` labels reconcile into a real EDGE group. Pause at the Phase 1
> gate and show me the data dictionary and reconciled counts.

**Step 8 — GATE, then continue through Phases 2–6.** When it pauses, confirm the counts
(10,398 rows; 5,923 drafted), then tell it to proceed. It walks target & market curve
(2) → recalibration & validation (3) → calibration & uncertainty (4) → decision layer
(5) → frontend (6), pausing at each gate. Your only action per gate is to look at what
it shows (it will open the actual page / show worked examples) and say continue.

---

## TRACK 2 — Feature pipeline + retrain (Claude Code, after Step 6)

**Step 9 — Hand Claude Code the locked plan** I return in Step 6; tell it to build
`pipeline/` per Phase 7b.

**Step 10 — (You only) Make sure the CFBD key is available.** If you didn't already, do
Step 4's `.env`. Claude Code reads it; you never send the key to me.

**Step 11 — GATE: review the QA coverage report.** Claude Code pulls combine (the
`(year, pick)` keystone join), nflverse draft picks, CFBD stats/recruiting/ratings,
builds the school-name crosswalk, and assembles the point-in-time feature table, then
emits a QA report. You check that match rates line up with your Stage A numbers.

**Step 12 — GATE: approve (or reject) the retrained model.** Claude Code trains
stage-two on the locked window, recalibrates (isotonic, replacing the global ×3.5), and
runs walk-forward validation. **Paste the validation report back to me.** Acceptance: the
retrained APEX+ beats both the market and the inherited read out-of-time (target ρ ≥
0.68, reliability near-diagonal). If it doesn't, we stop and diagnose — we do not ship a
model worse than what you already have.

---

## CONVERGENCE — Integrate, secure, deploy

**Step 13 — Swap the read (Claude Code).** Point the app at the retrained read,
replacing the inherited one; re-run the app's validation panel to confirm parity.

**Step 14 — (You only) Authentication + secrets.** Claude Code builds the API, database,
and saved-board UI. You configure the auth integration (your org SSO/IdP) and supply any
secrets via environment variables / your secret store. Claude Code specifies the design
but does not create accounts, enter passwords, or handle credential values.

**Step 15 — (You only) Private deploy + confidentiality check.** Deploy behind your
private network / SSO — never a public host. Then verify by hand: open the app's data
URLs while logged out and confirm each refuses to serve player data. This is the
acceptance test for the biggest fix versus v1.

**Step 16 — Outcomes-refresh job (Claude Code).** Schedule the job that folds in updated
Career AV as careers age, stamping each projection with model version and data-as-of
date. (New-prospect reads remain gated on Track 2's pipeline — by design.)

---

### The only places you pause for me
Step 5 (coverage numbers → I size the feature plan) and Step 12 (validation report → I
confirm the model earns the swap). Those two checkpoints are where my read changes what
happens next; everywhere else, Claude Code executes and you approve its gates.

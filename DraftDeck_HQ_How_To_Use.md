# How to use DraftDeck HQ

*How good is each NFL Draft prospect likely to become — with honest odds and a confidence range.*

This page explains, in plain English, what DraftDeck HQ is, how it works, where its information comes from, and exactly how to use it. No prior football-analytics knowledge is assumed — every term is unpacked the first time it appears.

---

## Part 1 — What this is and how it works

### The short version

Every year, NFL teams pick college players in a draft. Some picks become stars; many never play a meaningful snap. DraftDeck HQ looks at every player drafted since the year 2000 and estimates **how good each player's NFL career is likely to be**, boiled down to a single number from 0 to 100 — the **DraftDeck Grade** — along with the **odds** of different career outcomes and an honest **confidence range** showing how sure (or unsure) we are.

It is a decision aid, not a crystal ball. Its biggest strength is that it's honest about what it doesn't know.

### The one idea behind it (the operating hypothesis)

Here's the core belief the whole tool is built on: **where a player gets drafted already tells you a great deal about how good he'll be.** Teams pour enormous effort into draft order, and on average that order is right — earlier picks really do have better careers than later picks. We call this the "draft market," and it's our starting point, or **baseline**.

But the market isn't perfect. Every year some players drafted late vastly outperform their slot (a "steal") and some early picks disappoint (a "reach" or a "bust"). A useful model earns its keep by spotting, ahead of time, **where a player's profile suggests he'll beat or fall short of his draft slot.** That gap — between what the pick alone predicts and what the player's profile predicts — is what we call **Value vs Pick**, and it's where the real insight lives.

So the logic in one sentence: *start with what the draft slot predicts, then adjust it up or down based on what the player's college and athletic profile say.*

### What the DraftDeck Grade actually measures

The DraftDeck Grade is a number from 0 to 100. It is a **percentile**, which simply means a rank expressed as "better than X% of his peers." A grade of **80 means the player projects to end up better than about 80% of players at his position.** A grade of 50 is exactly average for his position; a grade of 95 is elite.

Two important details:

- **It's adjusted by position.** A running back and an offensive lineman contribute to football in completely different ways that are hard to compare directly. So the grade always means the same thing *relative to a player's own position*. A 75 for a running back and a 75 for a guard both mean "projects to roughly the top quarter at his position," which lets you compare players across positions fairly.
- **The yardstick underneath it is Career AV.** AV stands for **Approximate Value**, a well-known measure (from the reference site Pro Football Reference) that rolls a player's entire career contribution into a single number. It's deliberately rough — hence "approximate" — but it lets you compare, say, a long-time starting tackle to a flashy receiver on one scale. The DraftDeck Grade is built by ranking players' career AV within their position and draft class, then turning that rank into the 0–100 percentile you see.

### The three things shown for every player

Every graded player carries three pieces of information, and you should read them together:

1. **The DraftDeck Grade (0–100)** — the headline projection described above.
2. **The outcome odds** — the probability the player lands in each of four career tiers:
   - **Star** — a top-tier, difference-making career.
   - **Starter** — a solid, regular NFL starter.
   - **Contributor** — a rotational or role player who sticks around.
   - **Minimal** — little to no lasting NFL impact.
   These odds are **calibrated**, which is a precise and important word. Calibrated means the percentages are honest in the long run: when the tool says a group of players has a 30% chance of becoming a Star, very close to 30% of them actually do — the same way a trustworthy weather forecast that says "30% chance of rain" is right about 30% of the time. Calibration is checked against thousands of real past careers.
3. **The confidence range** — a low-to-high band around the grade. **A wide band means the tool is genuinely unsure; a narrow band means the outcome is fairly settled.** This is the most important honesty feature in the whole tool. A player drafted in 2026 has barely played, so his band is very wide — the tool is openly saying *"it's too early to know."* A player drafted in 2008 has a finished career, so his band is narrow. The range also widens for positions with very few historical examples, where there's simply less to learn from.

### Where the information comes from (the sources)

The tool combines two kinds of data, and keeps them strictly separated in time (see below):

- **What we're predicting (the outcome):** real NFL career results, measured by Career AV from Pro Football Reference.
- **What we predict it from (the pre-draft profile):**
  - **The NFL Scouting Combine** — the official pre-draft event where prospects are measured and run athletic tests (sprint times, jumps, strength, agility). This is the "athletic profile."
  - **College production** — what the player actually did on the field in college (from a public college-football data source), such as yards, catches, and dominance relative to teammates.
  - **Recruiting ratings** — how highly regarded the player was coming out of high school.
  - **Context** — the strength of the college and conference he played in, and his age when drafted.

### Point-in-time: the rule that keeps it honest

Everything the tool uses about a player is **capped at his pre-draft window** — only information that existed *before* he was drafted. This is called **point-in-time** data, and it matters enormously. If we let the model peek at what happened *after* the draft, it would look brilliant in testing while learning nothing useful — like "predicting" yesterday's weather by reading today's newspaper. By locking every input to the moment before the pick, the tool is forced to make a genuine forecast, the same kind a team faces on draft day.

### How the grade is built (and one honest disclosure)

The build, in plain steps:

1. Start with the **draft slot** — what the pick number alone predicts (the market baseline).
2. The model **reads the player's profile** and forms an opinion of its own.
3. Where that read **disagrees with the market**, you get the player's edge — the Value vs Pick.
4. The raw read is then **calibrated into real-world odds**, using only *older* draft classes to set the translation — so no player ever helps grade himself.

Now the honest part, because it's central to trusting this tool: we attempted to **rebuild and improve** the underlying read using fresh college and athletic data. It **tied the original but did not beat it.** The reason is instructive rather than disappointing — the original read was *already* built on the same kind of public data, so rebuilding those same inputs couldn't add much. Rather than ship a model that was no better (or worse), we kept the proven engine for ranking players. **The genuine upgrades in this version are the honest odds, the confidence range, and the decision tools — not a flashier ranking.** Beating the ranking would require information the original never had access to (detailed game-charting, full medical and pro-day data), which is a deliberate future investment, not a default.

### How good is it, and how do we know? (validation)

We test the tool the hard way, called **walk-forward** (or out-of-time) testing: to grade any given draft class, the tool is only allowed to learn from **earlier** classes — never the class it's grading, and never the future. No player contributes to his own grade. This is the honest way to measure a forecaster, because it mimics real draft day, when the future is genuinely unknown.

The result, on that honest test: the grade's ranking lines up with real careers at about **0.6 on a 0-to-1 scale**, where 1.0 would be perfect foresight and 0 would be a coin flip. For context, the draft order by itself (just the pick numbers) scores around 0.55, so the grade beats the market. And roughly 0.6 is close to the realistic ceiling for *any* tool built on public data — NFL careers are genuinely hard to predict, shaped by coaching, injuries, scheme, and luck. We're not claiming clairvoyance; we're claiming an honest, well-calibrated edge.

### What it can't do (stated up front)

- **Drafted players only.** It does not grade undrafted free agents — the data needed to grade them honestly doesn't exist in our current sources, so they correctly show no grade ("—") rather than a made-up one.
- **No brand-new, not-yet-drafted prospects.** The tool re-scores draft history; producing a grade for a player who hasn't been in a draft yet requires a separate data pipeline, and the tool says so plainly rather than inventing a number.
- **Recent classes are provisional.** Players from 2023–2026 carry wide confidence ranges on purpose — the tool is telling you their careers haven't played out yet.
- **It's a decision aid.** Use it to inform judgment, not to replace it.

---

## Part 2 — How to actually use the tool

The app has three things you'll interact with: **the board** (the big sortable list of players), **the player card** (click any player to open it), and the **chart** (the model's track record). A set of **decision tools** is on the way — see "Coming soon" at the end.

### Orientation: the board and its columns

The board lists every graded player. Each row shows:

- **DraftDeck Grade** — the 0–100 projection. The board is sorted by this by default, best to worst.
- **Pick Value** — what the player's draft slot alone predicts. (An early pick has high Pick Value; a late pick has low Pick Value.)
- **Value vs Pick** — the Grade minus the Pick Value: how much the player beat or fell short of his draft slot. **Orange means he beat his slot (a steal); gray means he fell short (a reach).**
- **Career So Far** — how the player's actual career has gone to date, on the same 0–100 scale. For recent players this is thin and the confidence range is what matters.
- **Tier** — the player's most likely outcome bucket (Star / Starter / Contributor / Minimal).

You can sort by any column (click its header) and filter by position and draft year. Undrafted or ungraded players show a "—" and a "no grade" note — that's intentional honesty, not a glitch.

### Use case 1 — "Did my team get a steal or a reach with this pick?"

1. Find the player (sort or filter by year, or search by name).
2. Look at the **Value vs Pick** column.
3. **Orange and positive** = the model thinks he was a steal (beat his draft slot). **Gray and negative** = the model thinks he was a reach (fell short of his slot).

*Example:* a player drafted in the 6th round (low Pick Value) who carries a DraftDeck Grade of 70 will show a large orange Value vs Pick — the model is flagging him as a meaningful steal relative to where he went. A 1st-round pick with a Grade of 45 will show gray — drafted high, projected below that slot.

### Use case 2 — "How good is this prospect likely to be?"

1. Click the player to open his **card**.
2. Read the three things together: the **Grade** (headline), the **outcome odds bar** (his chances of Star / Starter / Contributor / Minimal), and the **confidence range**.
3. **Check the width of the range before you trust the grade.** A narrow range on an older player means the projection is solid. A very wide range on a 2024–2026 player means the tool is openly unsure — treat the grade as a soft early lean, not a verdict.

*Example:* a 2026 first-round pick might show a Grade near 80 but a confidence range stretching almost from 0 to 100. That's the tool being honest: the profile is promising, but nothing about his pro career is settled yet. Compare that to a 2009 player with a Grade of 80 and a tight range — there, 80 is a near-final assessment.

### Use case 3 — "Compare two players at the same position"

1. Filter the board to a single position (e.g., wide receivers).
2. Sort by **DraftDeck Grade**.
3. Compare not just the grades but the **odds bars** — two players with the same grade can have different shapes (one with a higher Star chance but also a higher Minimal chance is a boom-or-bust profile; one bunched in the middle is a safer, lower-ceiling profile).

### Use case 4 — "Find the best values in a draft class"

1. Filter the board to one draft year.
2. Sort by **Value vs Pick**, highest first.
3. The top of that list is where the model most disagreed with the draft — the players it believed were underdrafted. This is a fast way to see, in hindsight or in a recent class, where the value was hiding.

### Use case 5 — "Find the highest-ceiling players"

1. Open the odds and sort by **Star** probability (highest first).
2. This surfaces the players with the best shot at a top-tier career — useful when you care about upside rather than safety. Pair it with the confidence range to separate "high ceiling, and we're fairly sure" from "high ceiling, but very unproven."

### Use case 6 — "Check the model's track record"

1. Open the **chart** (the pick-to-outcome view).
2. It plots where players were drafted against how their careers actually turned out, with the model's expected curve drawn through it. The downward curve — earlier picks doing better on average — is the market baseline the tool starts from, and you can see how individual players landed above or below it.
3. There's a plain table version of the same chart for quick scanning or screen readers; the median outcome falls steadily as the pick number rises, which is exactly the real-world pattern.

### Reading an ungraded player honestly

If a player shows "—" instead of a grade, the tool has **no calibrated projection** for him (he's undrafted, or otherwise outside the graded set). Don't read the dash as "bad" — read it as "no honest grade available." That restraint is deliberate.

### Coming soon — the decision tools

The next version adds tools that turn grades into draft-room decisions:

- **Value over replacement** — how much better a player is than a freely-available alternative at his position.
- **Positional need weighting** — re-rank the board for your team's specific needs, while always still showing raw value so need never silently overrides talent.
- **Trade value** — compare picks in a proposed trade using both the classic value chart and an analytics-based one.
- **Tier breaks** — automatic lines showing natural drop-offs in value ("clear cliff after the top 14").
- **What-if pick slider** — drag a hypothetical draft position and watch the odds and the value-vs-pick update live.

When these arrive, this page will be expanded with step-by-step examples for each.

---

*DraftDeck HQ is a private, internal decision tool. Every projection on a player's card can be traced to a model version and a data-as-of date, so you always know how current the grade is.*

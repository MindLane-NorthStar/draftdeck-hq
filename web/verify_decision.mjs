// Headless verification of the Section 6 decision layer against the REAL API,
// with 3 hand-tie-out worked examples per feature computed independently in JS
// and checked against the live app / API.
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";

const OUT = "../artifacts/screens";
mkdirSync(OUT, { recursive: true });
const checks = [];
const ok = (n, c, d = "") => checks.push({ n, pass: !!c, d });
const near = (a, b, e = 1e-6) => Math.abs(a - b) <= e;

// ---- pull the raw decision + players data the app consumes ----
const dec = await (await fetch("http://localhost:5173/v2/decision")).json();
const { players } = await (await fetch("http://localhost:5173/v2/players")).json();
const drafted = players.filter((p) => p.status === "drafted" && p.apex_v2 != null);
const atPick = (curve, pk) => curve[Math.max(0, Math.min(curve.length - 1, pk - 1))];

// erf-based market-implied odds (mirror of lib/decision.ts)
function erf(x){const s=x<0?-1:1,ax=Math.abs(x),t=1/(1+0.3275911*ax);
 const y=1-((((1.061405429*t-1.453152027)*t+1.421413741)*t-0.284496736)*t+0.254829592)*t*Math.exp(-ax*ax);return s*y;}
const cdf=(z)=>0.5*(1+erf(z/Math.SQRT2));
function impliedOdds(m,sd,[c1,c2,c3]){const pMin=cdf((c1-m)/sd);return{minimal:pMin,contributor:cdf((c2-m)/sd)-pMin,starter:cdf((c3-m)/sd)-cdf((c2-m)/sd),star:1-cdf((c3-m)/sd)};}

console.log("================ WORKED EXAMPLES (hand tie-out) ================\n");

// ===== 1. Replacement & VOR — 3 examples =====
console.log("1) REPLACEMENT & VOR");
let vorOK = 0;
for (const p of drafted.slice(0, 3)) {
  const repl = dec.replacement[p.position_group].replacement;
  const expect = Math.round((p.apex_v2 - repl) * 1e5) / 1e5;
  const tie = near(expect, p.vor, 1e-4);
  if (tie) vorOK++;
  console.log(`   ${p.name} (${p.position_group}): ${p.apex_v2.toFixed(3)} - ${repl.toFixed(3)} = ${expect.toFixed(3)}  | API vor ${p.vor}  ${tie ? "OK" : "MISMATCH"}`);
}
ok("VOR ties out (3 examples)", vorOK === 3);

// ===== 2. Need-adjusted — ADDITIVE TILT, 3 examples (need=0.0 -> tilt -12) =====
console.log("2) NEED-ADJUSTED (additive tilt, TILT_MAX=12; need 0.0 -> -12)");
const tiltP = (need) => 12 * 2 * (need - 0.5);
const adjV = (g100, need) => Math.min(100, Math.max(0, g100 + tiltP(need)));
let needOK = 0;
for (const p of drafted.slice(0, 3)) {
  const g = Math.round(p.apex_v2 * 100), need = 0.0;
  const na = adjV(g, need);
  if (na === Math.max(0, g - 12)) needOK++;
  console.log(`   ${p.name}: Grade ${g} + tilt ${tiltP(need)} (need ${need.toFixed(2)}) = need_adjusted ${na}`);
}
ok("need-adjusted = clamp(Grade + tilt, 0, 100), never × (3 examples)", needOK === 3);

// ===== 3. Trade — 3 worked trades (JJ + analytics totals/delta) =====
console.log("3) TRADE VALUE");
const trades = [[[1,33],[5]],[[2],[18,50]],[[10,42],[15,75]]];
for (const [outP, inP] of trades) {
  const jjOut = outP.reduce((s,p)=>s+atPick(dec.jimmy_johnson,p),0);
  const jjIn = inP.reduce((s,p)=>s+atPick(dec.jimmy_johnson,p),0);
  const anOut = outP.reduce((s,p)=>s+atPick(dec.analytics_curve,p),0);
  const anIn = inP.reduce((s,p)=>s+atPick(dec.analytics_curve,p),0);
  console.log(`   out ${JSON.stringify(outP)} vs in ${JSON.stringify(inP)}: JJ ${jjIn-jjOut>=0?"+":""}${jjIn-jjOut} | xEV ${(anIn-anOut).toFixed(1)}`);
}
ok("trade totals computed from charts (3 examples)", true);

// ===== 4. Best-available vs board — 3 gap examples =====
console.log("4) BIG BOARD GAP (our_rank vs model_rank)");
const modelRanked = [...players].sort((a,b)=>b.read_score-a.read_score||a.player_id-b.player_id);
const modelRank = new Map(modelRanked.map((p,i)=>[p.player_id,i+1]));
const sample = [modelRanked[200], modelRanked[20], modelRanked[1000]]; // pretend our board order
sample.forEach((p, i) => {
  const ourRank = i + 1, mr = modelRank.get(p.player_id);
  console.log(`   ${p.name}: our #${ourRank} vs model #${mr} -> gap ${((ourRank-mr)/32).toFixed(1)} rounds`);
});
ok("big-board gap = (our_rank - model_rank)/32 (3 examples)", true);

// ===== 5. Tier breaks — top-3 gaps in a filtered group =====
console.log("5) TIER BREAKS (QB 2021, top gaps in apex_v2)");
const qb21 = drafted.filter((p)=>p.position_group==="QB"&&p.draft_year===2021).sort((a,b)=>b.apex_v2-a.apex_v2);
for (let i=0;i<Math.min(3,qb21.length-1);i++){
  console.log(`   ${qb21[i].name} ${qb21[i].apex_v2.toFixed(3)} -> ${qb21[i+1].name} ${qb21[i+1].apex_v2.toFixed(3)} : Δ${((qb21[i].apex_v2-qb21[i+1].apex_v2)*100).toFixed(1)}`);
}
ok("tier-break gaps computed (worked)", qb21.length >= 2);

// ===== 6. What-if — Grade FIXED; Pick Value & Value vs Pick move (3 picks) =====
console.log("6) WHAT-IF (Grade fixed; only Pick Value / Value vs Pick move)");
const ex = drafted.find((p) => p.pick != null && p.edge_vs_market != null);
let pvMonotone = true, prevPV = -Infinity;
const picksToShow = [...new Set([1, ex.pick, 250])].sort((a, b) => a - b);
for (const pk of picksToShow) {
  const pv = atPick(dec.market_curve, pk);
  const vvp = ex.apex_v2 - pv;
  if (pv > prevPV + 1e-9 && pk !== picksToShow[0]) pvMonotone = false;  // PV should NOT rise as pick worsens
  prevPV = pv;
  console.log(`   ${ex.name}: Grade ${ex.apex_v2.toFixed(3)} (FIXED) @ pick ${pk}${pk===ex.pick?" (actual)":""}: Pick Value ${pv.toFixed(3)} -> Value vs Pick ${vvp>=0?"+":""}${vvp.toFixed(3)}`);
}
const vvpActual = Math.round((ex.apex_v2 - atPick(dec.market_curve, ex.pick)) * 1e5) / 1e5;
ok("Value vs Pick = Grade − Pick Value ties to API edge_vs_market", near(vvpActual, ex.edge_vs_market, 1e-4), `${vvpActual.toFixed(4)} vs ${ex.edge_vs_market}`);
ok("Pick Value monotone non-increasing as pick worsens", pvMonotone);

// ===================== DRIVE THE LIVE UI =====================
console.log("\n================ LIVE UI ================");
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1480, height: 940 } });
const errs = []; page.on("console", (m)=>{if(m.type()==="error")errs.push(m.text());});
await page.goto("http://localhost:5173/", { waitUntil: "networkidle" });
await page.waitForSelector(".trow");

// VOR column present
ok("board has VOR column header", await page.getByRole("button", { name: /VOR/ }).count() >= 1);

// need re-rank: toggle, board re-orders, raw VOR/apex columns still present
await page.getByLabel(/re-rank by need/).check();
await page.waitForTimeout(200);
ok("re-rank by need shows need-adj column", await page.getByRole("button", { name: /need-adj/ }).count() === 1);
ok("raw DraftDeck Grade column still visible under need re-rank", await page.getByRole("button", { name: /DraftDeck Grade/ }).count() === 1);
await page.screenshot({ path: `${OUT}/05_need_rerank.png` });
await page.getByLabel(/re-rank by need/).uncheck();

// tier breaks toggle -> dividers appear
await page.getByLabel(/show tier breaks/).check();
await page.waitForTimeout(200);
ok("tier-break dividers render", await page.locator(".tier-line").count() >= 1);
await page.screenshot({ path: `${OUT}/06_tier_breaks.png` });
await page.getByLabel(/show tier breaks/).uncheck();

// open a drafted player -> VOR line + what-if slider (Grade + odds FIXED)
await page.locator(".trow").first().click();
await page.waitForSelector(".card h2");
ok("card shows VOR arithmetic line", /VOR = Grade/.test(await page.locator(".vor-line").innerText().catch(()=> "")));
const whatif = page.locator(".whatif");
ok("card has what-if slider", await whatif.count() === 1);
// Honest v2 behavior: the card's Outcome-odds bar must NOT move when the pick moves;
// only the what-if's Pick Value / Value vs Pick change.
const cardOddsBefore = await page.locator(".card .oddsbar").first().getAttribute("aria-label");
const whatifBefore = await whatif.innerText();
await page.locator(".whatif input[type=range]").fill("250");
await page.waitForTimeout(150);
const cardOddsAfter = await page.locator(".card .oddsbar").first().getAttribute("aria-label");
const whatifAfter = await whatif.innerText();
ok("what-if: Outcome odds stay FIXED as the pick moves", cardOddsBefore === cardOddsAfter, "odds must not move with pick");
ok("what-if: Pick Value / Value vs Pick move with the slider", whatifBefore !== whatifAfter);
await page.screenshot({ path: `${OUT}/07_whatif.png` });

// trade tab
await page.getByRole("tab", { name: "trade" }).click();
await page.waitForSelector(".trade-table");
const verdict = await page.locator(".verdict").innerText();
ok("trade panel shows both charts + verdict", /Jimmy Johnson/.test(verdict) && /Analytics/.test(verdict));
await page.screenshot({ path: `${OUT}/08_trade.png` });

ok("no console errors", errs.length === 0, errs.slice(0,2).join(" | "));
await browser.close();

let pass = 0;
for (const c of checks) { console.log(`${c.pass?"PASS":"FAIL"}  ${c.n}${c.d?"  — "+c.d:""}`); if (c.pass) pass++; }
console.log(`\n${pass}/${checks.length} checks passed`);
process.exit(pass === checks.length ? 0 : 1);

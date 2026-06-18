// Supplementary gate screenshots + Check 3 (divergent trade) and the >7-round
// big-board label. Seeds the session big-board via localStorage.
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";

const OUT = "../artifacts/screens";
mkdirSync(OUT, { recursive: true });

const { players } = await (await fetch("http://localhost:5173/v2/players")).json();
const dec = await (await fetch("http://localhost:5173/v2/decision")).json();
const ranked = [...players].sort((a, b) => b.read_score - a.read_score || a.player_id - b.player_id);
const seed = [ranked[1400].player_id, ranked[0].player_id, ranked[60].player_id, ranked[500].player_id];

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1480, height: 940 } });
await page.addInitScript((b) => localStorage.setItem("ddhq.ourboard", JSON.stringify(b)), seed);
await page.goto("http://localhost:5173/", { waitUntil: "networkidle" });
await page.waitForSelector(".trow");

// 13: default board — VOR next to DraftDeck Grade
await page.screenshot({ path: `${OUT}/13_board_vor.png` });

// 12: big-board gap flags (>7 rounds -> plain rank label per the fix)
await page.getByRole("tab", { name: "our board" }).click();
await page.waitForSelector(".bb-row");
await page.screenshot({ path: `${OUT}/12_bigboard_gaps.png` });
const flag = (await page.locator(".panel .hint").last().innerText()).trim();
const gapCells = await page.locator(".bb-row .gap").allInnerTexts();
console.log("big-board flag:", flag);
console.log("big-board gap cells:", gapCells);

// 14: CHECK 3 — divergent trade (1 early pick out for 2 mid-rounders in)
const atPick = (c, p) => c[Math.max(0, Math.min(c.length - 1, p - 1))];
const out = [2], inn = [18, 50];
const jjOut = out.reduce((s, p) => s + atPick(dec.jimmy_johnson, p), 0);
const jjIn = inn.reduce((s, p) => s + atPick(dec.jimmy_johnson, p), 0);
const anOut = out.reduce((s, p) => s + atPick(dec.analytics_curve, p), 0);
const anIn = inn.reduce((s, p) => s + atPick(dec.analytics_curve, p), 0);
console.log(`\nCHECK 3 divergent trade  out #2  vs  in #18,#50`);
console.log(`  Jimmy Johnson: out ${jjOut}  in ${jjIn}  delta ${jjIn - jjOut}  -> ${jjIn - jjOut >= 0 ? "win" : "lose"}`);
console.log(`  Analytics xEV: out ${anOut.toFixed(1)}  in ${anIn.toFixed(1)}  delta ${(anIn - anOut).toFixed(1)}  -> ${anIn - anOut >= 0 ? "win" : "lose"}`);
console.log(`  charts DISAGREE: ${Math.sign(jjIn - jjOut) !== Math.sign(anIn - anOut)}`);

await page.getByRole("tab", { name: "trade" }).click();
await page.waitForSelector(".trade-table");
await page.getByLabel("Picks sent").fill("2");
await page.getByLabel("Picks received").fill("18, 50");
await page.waitForTimeout(150);
const verdict = (await page.locator(".verdict").innerText()).replace(/\s+/g, " ").trim();
console.log("\nUI verdict:", verdict);
await page.screenshot({ path: `${OUT}/14_trade_divergent.png` });

await browser.close();
console.log("\nwrote 12_bigboard_gaps.png, 13_board_vor.png, 14_trade_divergent.png");

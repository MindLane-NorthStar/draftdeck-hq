// Section 6.2 — positional need as a bounded SYMMETRIC ADDITIVE TILT.
// Worked examples + guarantees (hand tie-out) and live-UI screenshots.
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";

const OUT = "../artifacts/screens";
mkdirSync(OUT, { recursive: true });
const checks = [];
const ok = (n, c, d = "") => { checks.push({ n, pass: !!c, d }); };

// --- mirror lib/decision.ts exactly (FULL precision, like the app) ---
const TILT_MAX = 12, NEUTRAL = 0.5;
const tilt = (need) => TILT_MAX * 2 * ((need ?? NEUTRAL) - NEUTRAL);
const clamp = (x) => Math.min(100, Math.max(0, x));
const needAdjFull = (p, nd) => p.apex_v2 == null ? null : clamp(p.apex_v2 * 100 + tilt(nd[p.position_group]));
const needAdjG = (g100, need) => clamp(g100 + tilt(need));

const { players } = await (await fetch("http://localhost:5173/v2/players")).json();
const N = players.length;
const drafted = players.filter((p) => p.status === "drafted" && p.apex_v2 != null)
  .sort((a, b) => b.apex_v2 - a.apex_v2 || a.player_id - b.player_id);
const G = (p) => +(p.apex_v2 * 100).toFixed(1);
const groups = [...new Set(players.map((p) => p.position_group))];

console.log("================ NEED = ADDITIVE TILT (TILT_MAX = 12) ================\n");

// ===== 3 worked examples on real players =====
console.log("WORKED EXAMPLES (Grade, need, tilt, Grade+tilt, need_adjusted, clamped?)");
const top = drafted[0];
const mid = drafted.reduce((b, p) => Math.abs(G(p) - 60) < Math.abs(G(b) - 60) ? p : b, drafted[0]);
for (const { p, need } of [{ p: top, need: 0.0 }, { p: top, need: 1.0 }, { p: mid, need: 1.0 }]) {
  const g = G(p), t = tilt(need), raw = g + t, adj = needAdjG(g, need);
  console.log(`  ${p.name} (${p.position_group}): Grade ${g} | need ${need.toFixed(2)} | tilt ${t >= 0 ? "+" : ""}${t} | ${g}${t >= 0 ? "+" : ""}${t}=${raw.toFixed(1)} -> need_adjusted ${adj.toFixed(1)}${adj !== +raw.toFixed(4) ? " (CLAMPED)" : ""}`);
}

// ===== guarantees (the spec's exact numbers) =====
console.log("\nGUARANTEES");
ok("zeroing subtracts at most TILT_MAX: 95 @ 0.0 -> 83", needAdjG(95, 0.0) === 83, `got ${needAdjG(95, 0.0)}`);
ok("max-need adds at most TILT_MAX: 60 @ 1.0 -> 72", needAdjG(60, 1.0) === 72, `got ${needAdjG(60, 1.0)}`);
ok("need cannot override a real talent gap: 95@0.0 (83) > 60@1.0 (72)", needAdjG(95, 0.0) > needAdjG(60, 1.0));
ok("neutral 0.5 => zero tilt", tilt(0.5) === 0);
ok("tilt symmetric & bounded to +/-TILT_MAX", tilt(0) === -TILT_MAX && tilt(1) === TILT_MAX);
console.log(`  95@0.0=${needAdjG(95,0)}  60@1.0=${needAdjG(60,1)}  95@1.0=${needAdjG(95,1)} (clamped from 107)`);

// ===== neutral-reset reproduces EXACT pure-Grade order (computed, full precision) =====
const pureGrade = [...players].sort((a, b) =>
  ((b.apex_v2 ?? -1) - (a.apex_v2 ?? -1)) || a.player_id - b.player_id).map((p) => p.player_id);
const neutral = Object.fromEntries(groups.map((g) => [g, 0.5]));
const neutralRerank = [...players].sort((a, b) => {
  const na = needAdjFull(a, neutral), nb = needAdjFull(b, neutral);
  if (na == null && nb == null) return a.player_id - b.player_id;
  if (na == null) return 1; if (nb == null) return -1;
  return nb - na || a.player_id - b.player_id;
}).map((p) => p.player_id);
ok("neutral (0.5) re-rank == pure-Grade order (exact)", JSON.stringify(pureGrade) === JSON.stringify(neutralRerank));

// ===== cross-tilt guarantee: a talent gap > 2*TILT_MAX (24) can't be overridden even
// by MAX opposite tilts — H (high grade) at LOW need stays above L (lower grade) at HIGH need.
const H = top;                                       // Grade ~100
const L = drafted.find((p) => p.position_group !== H.position_group && G(p) < G(H) - 24 && G(p) > 50);
const crossNeed = { ...neutral, [H.position_group]: 0.0, [L.position_group]: 1.0 };
ok(`talent gap > 24 holds under opposite tilts: ${H.name} (low need) still > ${L.name} (high need)`,
  needAdjFull(H, crossNeed) > needAdjFull(L, crossNeed),
  `${G(H)}->${needAdjFull(H, crossNeed)} vs ${G(L)}->${needAdjFull(L, crossNeed)}`);

// Garrett-style pushed-down rank under his own group LOW
const lowGroup = H.position_group;
const seed = { ...neutral, [lowGroup]: 0.0 };
const tiltedRank = [...players].sort((a, b) => {
  const na = needAdjFull(a, seed), nb = needAdjFull(b, seed);
  if (na == null && nb == null) return a.player_id - b.player_id;
  if (na == null) return 1; if (nb == null) return -1;
  return nb - na || a.player_id - b.player_id;
}).findIndex((p) => p.player_id === H.player_id) + 1;
ok(`${H.name} pushed down (was #1, now #${tiltedRank}) but still top 1%`, tiltedRank > 1 && tiltedRank <= N * 0.01);

// ===================== LIVE UI =====================
console.log("\n================ LIVE UI ================");
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1480, height: 940 } });
const errs = []; page.on("console", (m) => { if (m.type() === "error") errs.push(m.text()); });
await page.addInitScript((s) => localStorage.setItem("ddhq.need.tilt", JSON.stringify(s)), seed);
await page.goto("http://localhost:5173/", { waitUntil: "networkidle" });
await page.waitForSelector(".trow");
const topNames = async () => (await page.locator(".trow .name").allInnerTexts()).slice(0, 12);
const defaultTop = await topNames();

await page.getByLabel(/re-rank by need/).check();
await page.waitForTimeout(200);
ok("need tilt active badge shows", await page.locator(".pill", { hasText: /need tilt active/ }).count() === 1);
ok("raw DraftDeck Grade column still visible", await page.getByRole("button", { name: /DraftDeck Grade/ }).count() === 1);
ok("VOR column still visible", await page.getByRole("button", { name: /VOR/ }).count() >= 1);
ok("need-adj (tilt) column shows", await page.getByRole("button", { name: /need-adj/ }).count() === 1);
ok("low-need group changed the top order", JSON.stringify(defaultTop) !== JSON.stringify(await topNames()));

// scroll the pushed-down high-grade player into view; assert raw Grade still shown + tilt -12
await page.locator(".scroll").evaluate((el, y) => { el.scrollTop = y; }, (tiltedRank - 6) * 38);
await page.waitForTimeout(250);
const hRow = page.locator(".trow", { has: page.locator(".name", { hasText: H.name }) }).first();
await hRow.scrollIntoViewIfNeeded().catch(() => {});
const gradeCell = (await hRow.locator(".grade-cell").innerText().catch(() => "")).trim();
const needAdjCell = (await hRow.locator(".needadj-cell").innerText().catch(() => "")).replace(/\s+/g, " ").trim();
ok(`${H.name} row still shows raw Grade ${Math.round(G(H))}`, gradeCell === String(Math.round(G(H))), `cell="${gradeCell}"`);
ok(`${H.name} row shows tilt -12 and need-adj ${Math.round(needAdjFull(H, seed))}`,
  /−12|-12/.test(needAdjCell) && needAdjCell.includes(String(Math.round(needAdjFull(H, seed)))), `cell="${needAdjCell}"`);
console.log(`  ${H.name}: was #1 (Grade ${Math.round(G(H))}) -> tilted #${tiltedRank} (top ${(tiltedRank/N*100).toFixed(2)}%), need-adj cell "${needAdjCell}", raw Grade cell "${gradeCell}"`);
await page.screenshot({ path: `${OUT}/15_need_tilt.png` });

// reset to neutral -> pure-Grade order restored
await page.getByRole("tab", { name: "need" }).click();
await page.getByRole("button", { name: /reset all to neutral/ }).click();
await page.getByRole("tab", { name: "player" }).click().catch(() => {});
await page.locator(".scroll").evaluate((el) => { el.scrollTop = 0; });
await page.waitForTimeout(200);
ok("neutral reset restores pure-Grade order (top-12 == default)", JSON.stringify(await topNames()) === JSON.stringify(defaultTop));
ok("need tilt active badge gone at neutral", await page.locator(".pill", { hasText: /need tilt active/ }).count() === 0);
await page.screenshot({ path: `${OUT}/16_need_reset.png` });

ok("no console errors", errs.length === 0, errs.slice(0, 2).join(" | "));
await browser.close();

let pass = 0;
for (const c of checks) { console.log(`${c.pass ? "PASS" : "FAIL"}  ${c.n}${c.d ? "  — " + c.d : ""}`); if (c.pass) pass++; }
console.log(`\n${pass}/${checks.length} checks passed`);
process.exit(pass === checks.length ? 0 : 1);

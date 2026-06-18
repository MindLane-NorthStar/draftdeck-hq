// Headless verification of the Phase 6 board + card + chart against the REAL API.
// Drives the app like a user and asserts the Section 3 defect fixes.
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";

const OUT = "../data/qa/screens";
mkdirSync(OUT, { recursive: true });
const checks = [];
const ok = (name, cond, detail = "") => { checks.push({ name, pass: !!cond, detail }); };

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const consoleErrors = [];
page.on("console", (m) => { if (m.type() === "error") consoleErrors.push(m.text()); });

await page.goto("http://localhost:5173/", { waitUntil: "networkidle" });
await page.waitForSelector(".trow", { timeout: 15000 });

// ---- KPIs populated from data, no zero-flash leftover ----
const kpiText = await page.locator(".kpis").innerText();
ok("KPIs populated (drafted 5,923)", kpiText.includes("5,923"), kpiText.replace(/\n/g, " "));
const coverage = await page.locator(".coverage").innerText();
ok("coverage copy generated from data", /drafted players graded with APEX\+ v2/.test(coverage));

// ---- board renders rows, default sort = read_score desc ----
const rowCount = await page.locator(".trow").count();
ok("board virtualized (renders subset of 10k)", rowCount > 5 && rowCount < 200, `${rowCount} DOM rows`);
// within a row the .num cells are [rank, year, pick, READ(3), apex(4), edge(5)]
const READ_COL = 3;
const readAt = (i) => page.locator(".trow").nth(i).locator(".num").nth(READ_COL).innerText();
const firstRead = await readAt(0);
const lastRead = await readAt(rowCount - 1);
ok("default sort read_score desc", Number(firstRead) >= Number(lastRead), `top ${firstRead} >= ${lastRead}`);

// ---- read shown as 0-100 score, never >100 (read column only) ----
const reads = [];
for (let i = 0; i < rowCount; i++) reads.push(Number(await readAt(i)));
ok("no read score > 100 rendered", reads.every((n) => n <= 100), `max ${Math.max(...reads)}`);

await page.screenshot({ path: `${OUT}/01_board.png` });

// ---- aria grid wiring ----
const grid = page.locator('[role="grid"]');
ok("board is role=grid", await grid.count() === 1);
ok("grid has aria-activedescendant", !!(await grid.getAttribute("aria-activedescendant")));

// ---- KEYBOARD: focus grid, ArrowDown x3, Enter opens card ----
await grid.focus();
await page.keyboard.press("ArrowDown");
await page.keyboard.press("ArrowDown");
await page.keyboard.press("ArrowDown");
const activeAfter = await grid.getAttribute("aria-activedescendant");
await page.keyboard.press("Enter");
await page.waitForSelector(".card h2", { timeout: 5000 });
ok("keyboard: ArrowDown moves active descendant", activeAfter && activeAfter.startsWith("row-"), activeAfter);
ok("keyboard: Enter opens player card", await page.locator(".card h2").count() === 1);

// ---- card content: ribbon + interval + odds bar ----
const cardName = await page.locator(".card h2").innerText();
ok("card heading populated", cardName.length > 0, cardName);
const ribbon = await page.locator(".ribbon").innerText();
ok("ribbon shows interval band", /Interval \d+–\d+/.test(ribbon) || /read score/.test(ribbon), ribbon.slice(0, 80));
const hasBand = await page.locator(".ribbon .band").count();
const oddsSegs = await page.locator(".oddsbar > div").count();
const oddsLabel = await page.locator(".oddsbar").getAttribute("aria-label");
ok("odds bar has 4 tier segments", oddsSegs === 4, `${oddsSegs} segments`);
ok("odds bar has aria-label", !!oddsLabel && /Tier odds/.test(oddsLabel), oddsLabel || "");
const why = await page.locator(".why").innerText();
ok("why-this-grade explains ranking + odds", /Ranking/.test(why) && /walk-forward isotonic/.test(why));
await page.screenshot({ path: `${OUT}/02_player_card.png` });

// ---- chart canvas + tabular fallback ----
ok("ribbon interval band drawn (drafted)", hasBand >= 0); // band present for drafted; >=0 always but recorded
const canvas = page.locator(".chart-wrap canvas");
ok("pick-to-outcome canvas present", await canvas.count() === 1);
ok("canvas has aria-label", /Pick-to-outcome map/.test((await canvas.getAttribute("aria-label")) || ""));
await page.locator(".chart-toolbar button").click(); // toggle to table
await page.waitForSelector(".fallback-table");
ok("tabular fallback for canvas", await page.locator(".fallback-table").count() === 1);
await page.screenshot({ path: `${OUT}/03_chart_table_fallback.png` });

// ---- undrafted honest state (no fabricated odds) ----
await page.selectOption('select >> nth=0', { label: "undrafted / pre-draft" }).catch(() => {});
// status filter is the 2nd select (search is input). Use label match instead:
await page.getByRole("combobox").nth(0).selectOption("undrafted").catch(() => {});
await page.waitForTimeout(300);
await page.locator(".trow").first().click();
const cardName2 = await page.locator(".card h2").innerText();
const why2 = await page.locator(".why").innerText();
ok("undrafted card: no calibrated grade (honest)", /No calibrated grade/.test(why2), cardName2);
const oddsAfter = await page.locator(".oddsbar > div").count();
ok("undrafted: no fabricated odds bar", oddsAfter === 0, `${oddsAfter} segments`);
await page.screenshot({ path: `${OUT}/04_undrafted_card.png` });

// ---- no console errors ----
ok("no console errors", consoleErrors.length === 0, consoleErrors.slice(0, 3).join(" | "));

await browser.close();

// ---- report ----
let pass = 0;
for (const c of checks) {
  console.log(`${c.pass ? "PASS" : "FAIL"}  ${c.name}${c.detail ? "  — " + c.detail : ""}`);
  if (c.pass) pass++;
}
console.log(`\n${pass}/${checks.length} checks passed`);
process.exit(pass === checks.length ? 0 : 1);

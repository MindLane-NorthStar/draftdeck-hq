// Proof that the SINGLE combined server (FastAPI serving built React + /v2 API)
// serves UI + API on ONE port. Points at :8000 (NOT the Vite dev server).
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
const OUT = "../artifacts/screens";
mkdirSync(OUT, { recursive: true });
const BASE = "http://localhost:8000";
const checks = [];
const ok = (n, c, d = "") => checks.push({ n, pass: !!c, d });

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1480, height: 940 } });
const errs = []; page.on("console", (m) => { if (m.type() === "error") errs.push(m.text()); });

// 1) Board loads at / (served by FastAPI from web/dist)
await page.goto(BASE + "/", { waitUntil: "networkidle" });
await page.waitForSelector(".trow", { timeout: 10000 });
ok("Board loads at / from the combined server", await page.locator(".trow").count() > 0);
// API was reached from the same origin (board has data)
ok("/v2 API reached same-origin (board populated)", await page.locator(".trow .grade-cell").count() > 0);
// Dark Roast theme: body carries the dark-roast gradient; panels use the dark token
const theme = await page.evaluate(() => ({
  grad: getComputedStyle(document.body).backgroundImage,
  panel: getComputedStyle(document.querySelector(".app")).backgroundColor,
}));
ok("Dark Roast theme applied (body gradient + dark panel)",
  theme.grad.includes("gradient") && /rgb/.test(theme.panel) && Number(theme.panel.match(/\d+/)[0]) < 70,
  `panel ${theme.panel}`);
await page.screenshot({ path: `${OUT}/17_combined_board.png` });

// 2) Player card opens
await page.locator(".trow").first().click();
await page.waitForSelector(".card h2");
ok("player card opens with DraftDeck Grade section", /DraftDeck Grade/.test(await page.locator(".card").innerText()));
await page.screenshot({ path: `${OUT}/18_combined_card.png` });

// 3) How-to page loads (served same-origin via /v2/how-to-use markdown)
await page.locator(".nav a", { hasText: "How to use" }).click();
await page.waitForSelector(".howto", { timeout: 8000 });
await page.waitForFunction(() => document.querySelector(".howto") &&
  document.querySelector(".howto").innerText.length > 200, null, { timeout: 8000 }).catch(() => {});
ok("How-to page loads", (await page.locator(".howto").innerText()).length > 200);
await page.screenshot({ path: `${OUT}/19_combined_howto.png` });

// 4) direct API fetch from the page origin
const health = await page.evaluate(async () => (await fetch("/v2/health")).json());
ok("/v2/health returns data on same origin", health.ok === true, JSON.stringify(health));

ok("no console errors", errs.length === 0, errs.slice(0, 2).join(" | "));
await browser.close();

let pass = 0;
for (const c of checks) { console.log(`${c.pass ? "PASS" : "FAIL"}  ${c.n}${c.d ? "  — " + c.d : ""}`); if (c.pass) pass++; }
console.log(`\n${pass}/${checks.length} checks passed (combined server, one port)`);
process.exit(pass === checks.length ? 0 : 1);

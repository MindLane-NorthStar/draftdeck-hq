// Step 3 re-verify: the virtualized Board renders + scrolls at BOTH mobile (390x844)
// and desktop (1280x800), keyboard nav works, the header stays aligned with rows, and
// virtualization is preserved (rendered rows << 10,398). Served by uvicorn :8000.
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
const OUT = "../artifacts/screens";
mkdirSync(OUT, { recursive: true });
const BASE = "http://localhost:8000";
const checks = [];
const ok = (n, c, d = "") => checks.push({ n, pass: !!c, d });

async function run(width, height, label, shot) {
  const page = await (await browser).newPage({ viewport: { width, height } });
  await page.goto(BASE + "/", { waitUntil: "networkidle" });
  await page.waitForSelector(".thead", { state: "attached", timeout: 10000 });
  await page.waitForTimeout(400);

  const rows0 = await page.locator(".trow").count();
  const dims = await page.evaluate(() => {
    const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return { w: Math.round(b.width), h: Math.round(b.height), left: Math.round(b.left) }; };
    return { left: r(".left"), board: r(".board"), scroll: r(".scroll"), thead: r(".thead"), row: r(".trow") };
  });
  ok(`${label}: rows render (got ${rows0})`, rows0 > 0);
  ok(`${label}: virtualization preserved (${rows0} rendered, not all 10,398)`, rows0 > 0 && rows0 < 200);
  ok(`${label}: scroll viewport has real size (${dims.scroll?.w}x${dims.scroll?.h})`, (dims.scroll?.h ?? 0) > 50 && (dims.scroll?.w ?? 0) > 50);
  ok(`${label}: header aligned with rows (same left edge)`, dims.thead && dims.row && dims.thead.left === dims.row.left, `thead.left=${dims.thead?.left} row.left=${dims.row?.left}`);

  // vertical scroll renders DIFFERENT rows (virtualization windowing works)
  const firstBefore = await page.locator(".trow .name").first().innerText().catch(() => "");
  await page.locator(".scroll").evaluate((el) => { el.scrollTop = 1500; });
  await page.waitForTimeout(250);
  const firstAfter = await page.locator(".trow .name").first().innerText().catch(() => "");
  ok(`${label}: vertical scroll windows new rows`, firstBefore !== firstAfter, `top row "${firstBefore}" -> "${firstAfter}"`);
  await page.locator(".scroll").evaluate((el) => { el.scrollTop = 0; });
  await page.waitForTimeout(150);

  // keyboard nav: focus grid, ArrowDown moves the active descendant
  await page.locator(".scroll").focus();
  const act0 = await page.locator(".scroll").getAttribute("aria-activedescendant");
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("ArrowDown");
  await page.waitForTimeout(150);
  const act1 = await page.locator(".scroll").getAttribute("aria-activedescendant");
  ok(`${label}: keyboard nav moves selection`, act0 !== act1, `${act0} -> ${act1}`);

  if (shot) await page.screenshot({ path: `${OUT}/${shot}` });
  console.log(`[${label}] rows=${rows0} left=${dims.left?.w}x${dims.left?.h} scroll=${dims.scroll?.w}x${dims.scroll?.h} thead.left=${dims.thead?.left} row.left=${dims.row?.left}`);
  await page.close();
}

const browser = chromium.launch();
await run(1280, 800, "DESKTOP 1280", null);
await run(390, 844, "MOBILE 390", "21_mobile_after_fix.png");
(await browser).close();

let pass = 0;
for (const c of checks) { console.log(`${c.pass ? "PASS" : "FAIL"}  ${c.n}${c.d ? "  — " + c.d : ""}`); if (c.pass) pass++; }
console.log(`\n${pass}/${checks.length} checks passed`);
process.exit(pass === checks.length ? 0 : 1);

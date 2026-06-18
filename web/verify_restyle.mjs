import { chromium } from "playwright";
import { mkdirSync } from "node:fs";

const OUT = "../artifacts/screens";
mkdirSync(OUT, { recursive: true });
const checks = [];
const ok = (n, c, d = "") => checks.push({ n, pass: !!c, d });

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1480, height: 940 } });
const errs = []; page.on("console", (m) => { if (m.type() === "error") errs.push(m.text()); });
await page.goto("http://localhost:5173/", { waitUntil: "networkidle" });
await page.waitForSelector(".trow");

// ---- Dark Roast theme applied ----
const bodyBg = await page.evaluate(() => getComputedStyle(document.body).backgroundImage);
ok("page background is a gradient", /linear-gradient/.test(bodyBg), bodyBg.slice(0, 40));
const panelBg = await page.evaluate(() => {
  const el = document.querySelector(".header"); return el ? getComputedStyle(el).backgroundColor : "";
});
ok("panel uses Dark Roast surface #2f2419", panelBg === "rgb(47, 36, 25)", panelBg);

// ---- sticky nav + title + subheading ----
ok("sticky topnav present", await page.locator(".topnav").count() === 1);
ok("title is exactly 'DraftDeck HQ'", (await page.locator(".topnav .brand h1").innerText()) === "DraftDeck HQ");
ok("muted subheading present", /How good is each NFL Draft prospect/.test(await page.locator(".topnav .subhead").innerText()));
const navPos = await page.evaluate(() => getComputedStyle(document.querySelector(".topnav")).position);
ok("topnav is sticky", navPos === "sticky", navPos);

// ---- board columns renamed; no read-score column ----
const headers = await page.locator(".thead button").allInnerTexts();
const hjoin = headers.join(" | ");
// headers render uppercase via CSS text-transform; compare case-insensitively
ok("board has 'DraftDeck Grade' column", headers.some((h) => /draftdeck grade/i.test(h)), hjoin);
ok("board has 'Value vs Pick' column", headers.some((h) => /value vs pick/i.test(h)));
ok("board has NO 'read score' column", !headers.some((h) => /read score/i.test(h)), hjoin);
ok("board sorted by Grade desc by default", headers.some((h) => /draftdeck grade ▼/i.test(h)), hjoin);

// ---- Value vs Pick coloring is orange / gray (not green/red) ----
const edgeColors = await page.evaluate(() => {
  const out = {};
  const pos = document.querySelector(".trow .delta.pos-edge");
  const neg = document.querySelector(".trow .delta.neg-edge");
  if (pos) out.pos = getComputedStyle(pos).color;
  if (neg) out.neg = getComputedStyle(neg).color;
  return out;
});
ok("beat-the-slot = orange #e8853d", edgeColors.pos === "rgb(232, 133, 61)", edgeColors.pos || "none");
ok("fell-short = gray #8c8780", edgeColors.neg === "rgb(140, 135, 128)", edgeColors.neg || "none");

// ---- zero APEX / 'read score' anywhere in the board DOM ----
let html = await page.content();
ok("board view: no 'APEX' in DOM", !/APEX/.test(html));
ok("board view: no 'read score' in DOM", !/read score/i.test(html));
await page.screenshot({ path: `${OUT}/09_board_darkroast.png` });

// ---- player card labels ----
await page.locator(".trow").first().click();
await page.waitForSelector(".card h2");
const cardText = await page.locator(".card").innerText();
ok("card: 'DraftDeck Grade' heading", /DraftDeck Grade/.test(cardText));
ok("card: 'Confidence range' label", /Confidence range/.test(cardText));
ok("card: 'Outcome odds' label", /outcome odds/i.test(cardText));
ok("card: 'Pick Value' label", /Pick Value/.test(cardText));
html = await page.content();
ok("card view: no 'APEX' in DOM", !/APEX/.test(html), (html.match(/.{0,12}APEX.{0,12}/) || [""])[0]);
ok("card view: no 'read score' in DOM", !/read score/i.test(html));
await page.screenshot({ path: `${OUT}/10_card_darkroast.png` });

// ---- undrafted honest state ----
await page.getByRole("combobox").nth(0).selectOption("undrafted").catch(() => {});
await page.waitForTimeout(300);
await page.locator(".trow").first().click();
const undrCard = await page.locator(".card").innerText();
ok("undrafted card: 'uncalibrated — not a grade'", /uncalibrated — not a grade/.test(undrCard));
ok("undrafted card: 'no DraftDeck Grade'", /no DraftDeck Grade/i.test(undrCard));

// ---- How to use page from the markdown file, via nav ----
await page.getByRole("link", { name: "How to use" }).click();
await page.waitForSelector(".howto h1");
const h1 = await page.locator(".howto h1").innerText();
ok("How-to page renders markdown H1 from file", /How to use DraftDeck HQ/.test(h1), h1);
const howtoLen = (await page.locator(".howto").innerText()).length;
ok("How-to page has full content (not summarized)", howtoLen > 6000, `${howtoLen} chars`);
ok("How-to reached via sticky nav (aria-current)", await page.locator('.topnav .nav a[aria-current="page"]').innerText() === "How to use");
await page.screenshot({ path: `${OUT}/11_howto.png`, fullPage: false });

ok("no console errors", errs.length === 0, errs.slice(0, 2).join(" | "));
await browser.close();

let pass = 0;
for (const c of checks) { console.log(`${c.pass ? "PASS" : "FAIL"}  ${c.n}${c.d ? "  — " + c.d : ""}`); if (c.pass) pass++; }
console.log(`\n${pass}/${checks.length} checks passed`);
process.exit(pass === checks.length ? 0 : 1);

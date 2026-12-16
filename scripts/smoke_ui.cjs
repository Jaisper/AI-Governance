// Røgtest af webbrugerfladen i en rigtig browser (specs/026).
//
// Går de vigtigste skærme igennem for hvert AI-system i en kørende server og fejler ved JavaScript-fejl,
// serverfejl, fejlsiden »Noget gik galt« eller tomme skærme. Afprøver også hurtige skift mellem systemer og
// statusdialogen, hvor Implementeret kræver en henvisning til evidensen (specs/024).
//
// Brug (serveren skal køre, fx med referencescenarierne importeret):
//   aigov --db /tmp/smoke.db import examples/tae-helbredsvurdering.yaml
//   aigov --db /tmp/smoke.db serve --port 8000 &
//   node scripts/smoke_ui.cjs http://127.0.0.1:8000
const { chromium } = require("playwright");

const base = (process.argv[2] || "http://127.0.0.1:8000").replace(/\/$/, "");
const problems = [];
let where = "start";

async function api(path) {
  const r = await fetch(base + path, { headers: { "X-Requested-With": "aigov" } });
  if (!r.ok) throw new Error(`${path}: HTTP ${r.status}`);
  return r.json();
}

// Skift af #-adresse er en navigation i samme side: vent, til webfladens kald er færdige
async function settle(page) {
  await page.waitForLoadState("networkidle");
  await page.waitForTimeout(150);
  await page.waitForLoadState("networkidle");
}

async function visit(page, hash) {
  await page.goto(`${base}/${hash}`);
  await settle(page);
  const text = (await page.locator("#main").innerText()).trim();
  if (!text) problems.push(`${where}: tom skærm`);
  if (text.includes("Noget gik galt")) problems.push(`${where}: fejlside – ${text.slice(0, 200)}`);
  return text;
}

async function screens(page, items) {
  for (const [hash, label] of [["#/", "Inventar"], ["#/krav", "Kravbibliotek"], ["#/guide", "Brugervejledning"],
                               ["#/teknisk", "Teknisk dokumentation"]]) {
    where = label;
    await visit(page, hash);
  }
  for (const item of items) {
    const sid = encodeURIComponent(item.id);
    const st = await api(`/api/systems/${sid}`);
    for (const tab of ["registrering", "vurdering", "integration", "dossier", "dpia"]) {
      where = `${item.id} ${tab}`;
      await visit(page, `#/system/${sid}/${tab}`);
    }
    for (const d of (st.documents || []).filter((x) => x.triggered && x.type !== "dpia")) {   // DPIA har sin egen fane
      where = `${item.id} dokument ${d.type}`;
      await visit(page, `#/system/${sid}/dok/${d.type}`);
    }
  }
}

// En tidligere skærm, der stadig henter data, må ikke vise en fejl eller skrive over den nyeste (specs/026)
async function fastSwitching(page, items) {
  if (items.length < 2) return;
  where = "hurtige skift";
  for (const item of items) await page.goto(`${base}/#/system/${encodeURIComponent(item.id)}/dossier`);
  await page.goto(`${base}/#/system/${encodeURIComponent(items[0].id)}/vurdering`);
  await settle(page);
  const text = await page.locator("#main").innerText();
  if (text.includes("Noget gik galt")) problems.push(`${where}: fejlside – ${text.slice(0, 200)}`);
  if (!text.includes(items[0].name)) problems.push(`${where}: viser ikke det seneste system (${items[0].name})`);
}

// Statusdialogen (specs/024): Implementeret kræver en henvisning, som derefter vises under kravet
async function statusDialog(page, item) {
  const sid = encodeURIComponent(item.id);
  where = `${item.id} statusdialog`;
  await visit(page, `#/system/${sid}/vurdering`);
  const open = (await api(`/api/systems/${sid}`)).obligations.find((o) => o.status === "open");
  if (!open) return;
  const req = open.requirement_id;
  const sel = page.locator(`select[data-req="${req}"]`);
  try {
    await sel.scrollIntoViewIfNeeded({ timeout: 5000 });
  } catch {
    problems.push(`${where}: kravet ${req} vises ikke på vurderingen`);
    return;
  }
  await sel.selectOption("implemented");
  await page.locator('[data-m="yes"]').click();
  if (!(await page.locator(".m-err").innerText()).includes("evidensen")) problems.push(`${where}: dialogen kræver ikke en henvisning`);
  await page.fill("#m-ref", "SMOKE-1");
  await page.locator('[data-m="yes"]').click();
  try {
    await page.locator(`.obl:has(select[data-req="${req}"])`).getByText("SMOKE-1").waitFor({ timeout: 5000 });
  } catch {
    problems.push(`${where}: henvisningen vises ikke under ${req}`);
  }
}

async function main() {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1300, height: 900 } });
  page.on("pageerror", (e) => problems.push(`${where}: JavaScript-fejl – ${e.message}`));
  page.on("console", (m) => { if (m.type() === "error") problems.push(`${where}: konsolfejl – ${m.text()}`); });
  page.on("response", (r) => { if (r.url().includes("/api/") && r.status() >= 500) problems.push(`${where}: ${r.status()} fra ${r.url()}`); });
  try {
    const { items } = await api("/api/systems");
    if (!items.length) problems.push("Inventaret er tomt – importér mindst ét referencescenarie før røgtesten");
    await screens(page, items);
    await fastSwitching(page, items);
    if (items.length) await statusDialog(page, items[0]);
  } catch (e) {
    problems.push(`${where}: ${e.message}`);
  } finally {
    await browser.close();
  }
  if (problems.length) {
    console.error(`Røgtesten fandt ${problems.length} problem(er):\n- ` + problems.join("\n- "));
    process.exit(1);
  }
  console.log("Røgtest OK: alle skærme gennemgået uden fejl.");
}

main();

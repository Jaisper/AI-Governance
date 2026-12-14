// AI Governance – webbrugerflade. Vanilla JS, ingen build. Al tekst escapes via html``.

// ------------------------------------------------------------------ hjælpere
class Raw { constructor(s) { this.s = s; } }
const raw = (s) => new Raw(s);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmt = (v) => (v == null ? "" : v instanceof Raw ? v.s : Array.isArray(v) ? v.map(fmt).join("") : esc(v));
function html(strings, ...vals) {
  let out = "";
  strings.forEach((s, i) => { out += s; if (i < vals.length) out += fmt(vals[i]); });
  return raw(out);
}
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
const main = () => $("#main");

async function api(path, { method = "GET", body } = {}) {
  // Browser-demoen (GitHub Pages) sætter en transport, der kalder Python-API'et i Pyodide i stedet for HTTP.
  if (window.AIGOV_TRANSPORT) {
    const r = await window.AIGOV_TRANSPORT(method, path, body);
    if (r.status >= 400) {
      const err = new Error((r.data && r.data.detail) || `HTTP ${r.status}`);
      err.status = r.status;
      throw err;
    }
    return r.data;
  }
  const res = await fetch(path.replace(/^\//, ""), {
    method,
    // X-Requested-With: CSRF-værn – serveren afviser ændrende kald uden den (specs/018 FR-3)
    headers: { "X-Requested-With": "aigov", ...(body ? { "Content-Type": "application/json" } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = res.headers.get("content-type")?.includes("json") ? await res.json() : await res.text();
  if (!res.ok) {
    const err = new Error((data && data.detail) || `HTTP ${res.status}`);
    err.status = res.status;
    throw err;
  }
  return data;
}

function toast(msg, bad = false) {
  const t = $("#toast");
  t.textContent = msg;
  t.className = "toast show" + (bad ? " bad" : "");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => (t.className = "toast"), 2600);
}

// ------------------------------------------------------------------ ordbog
const RISK = {
  prohibited: { label: "Forbudt", long: "Forbudt AI-praksis", phrase: "forbudt AI-praksis", text: "Systemet må ikke anvendes (AI Act art. 5)." },
  high: { label: "Højrisiko", long: "Højrisiko-AI", phrase: "højrisiko-AI", text: "Omfattet af bilag III – fulde krav til risikostyring, data, tilsyn og dokumentation." },
  limited: { label: "Begrænset risiko", long: "Begrænset risiko", phrase: "AI med begrænset risiko", text: "Gennemsigtighedsforpligtelser efter art. 50." },
  minimal: { label: "Minimal risiko", long: "Minimal risiko", phrase: "AI med minimal risiko", text: "Ingen særlige AI Act-krav ud over AI-færdigheder (art. 4)." },
  undetermined: { label: "Ikke fastlagt", long: "Risikoklasse ikke fastlagt", phrase: "ikke fastlagt – der mangler svar", text: "Forbudte praksisser og anvendelsesområder skal besvares, før risikoklassen kan fastlægges. Indtil da gælder governance-niveau 1." },
  out_of_scope: { label: "Ikke AI", long: "Ikke et AI-system", phrase: "ikke et AI-system", text: "Uden for AI Act – men stadig et IKT-aktiv efter DORA." },
};
const ROLE = { provider_and_deployer: "Udbyder og idriftsætter", deployer: "Idriftsætter", "n/a": "–" };
const ROLES = { provider: "Udbyder", deployer: "Idriftsætter", downstream_provider: "Downstream-udbyder", gpai_provider: "GPAI-udbyder" };
// specs/011: vurderingens status, kildetype og anvendelsestidspunkt
const CSTATUS = {
  complete: { label: "Fuldstændig", cls: "pill-ok", text: "Alle afgørende svar er givet, og der er ingen åbne juridiske punkter." },
  pending_answers: { label: "Afventer svar", cls: "pill-warn", text: "Der mangler afgørende svar – vurderingen bygger på forsigtige antagelser." },
  pending_legal_review: { label: "Afventer juridisk vurdering", cls: "pill-warn", text: "Et eller flere punkter skal vurderes af Legal/Compliance eller DPO." },
  inconsistent: { label: "Modstridende svar", cls: "pill-bad", text: "Svarene modsiger hinanden. Godkendelser og synkronisering er blokeret, indtil de er rettet." },
};
const SOURCE_TYPE = { binding_eu: "EU-ret", binding_dk: "Dansk ret", supervisory: "Tilsynspraksis", supervisory_by_analogy: "Tilsynspraksis (analogt)",
  internal_policy: "Intern politik", internal_interpretation: "Intern fortolkning" };
const DPIA_ST = { not_relevant: "Ikke relevant", required: "Påkrævet", decided_required: "Påkrævet (beslutning)",
  decided_not_required: "Ikke påkrævet (beslutning)", pending_controller_decision: "Afventer beslutning", required_by_policy: "Påkrævet (intern politik)" };
const ASSESSMENT = { not_relevant: "Ikke relevant", required: "Påkrævet efter loven (art. 35(3) eller Datatilsynets liste)",
  presumed_required: "Formodes påkrævet (to eller flere EDPB-kriterier)", judgement_required: "Kræver vurdering", not_indicated: "Ikke indikeret" };
const STATUS = { open: "Åben", in_progress: "I gang", implemented: "Implementeret", not_applicable: "Ikke relevant" };
const SYNC = { never: "Ikke synkroniseret", current: "Ajour", changed: "Ændret siden sidste sync" };
const SOURCE = { user: "Bruger", fasttrack: "Fasttrack", import: "Import", servicenow: "ServiceNow", aris: "ARIS", decision_focus: "Decision Focus", agent: "Assistent – brugerens svar", agent_inferred: "Assistent" };
const LIFECYCLE = { idea: "Idé", development: "Udvikling", pilot: "Pilot", production: "Produktion", retired: "Udfaset" };
const AREA_ORDER = ["ai_act", "dora", "gdpr", "sector"];
const AREA_DESC = {
  ai_act: "Risikoklasse, rolle og AI-specifikke krav",
  dora: "IKT-risiko, kritiske funktioner og leverandører",
  gdpr: "Personoplysninger, DPIA og automatiske afgørelser",
  sector: "Solvens II, EIOPA, IDD, forsikringsaftaleloven, hvidvask",
};
const FACTS = {
  ai_act: [["ai_act.risk_class", "Risikoklasse"], ["ai_act.role", "Rolle"], ["ai_act.uses_gpai", "Bygger på GPAI-model"], ["ai_act.transparency_obligation", "Gennemsigtighedspligt"]],
  dora: [["dora.supports_cif", "Kritisk/vigtig funktion"], ["dora.third_party", "IKT-tredjepart"]],
  gdpr: [["gdpr.personal_data", "Personoplysninger"], ["gdpr.art22", "Automatisk afgørelse (art. 22)"], ["gdpr.dpia_required", "DPIA påkrævet"]],
};
const SECTOR_FLAGS = [
  ["use.underwriting", "Tegning/prisfastsættelse (fair pricing)"], ["pen.life_health_cover", "Liv-/sundhedsdækning (bilag III 5c)"],
  ["dk.fal3a_risk", "Arvelige egenskaber (FAL § 3 a)"], ["use.claims", "Skadesbehandling (TAE/sundhed)"],
  ["use.pension_advice", "Pensionsrådgivning (IDD)"], ["sii.provisions_impact", "Påvirker hensættelser (aktuarfunktion)"],
  ["use.investment", "Investering (prudent person)"], ["use.aml", "Hvidvask"], ["use.marketing", "Målretning (IDD POG)"],
  ["use.hr", "HR/medarbejdere"], ["fin.decision_model", "Beslutningsmodel (modelrisiko, ORSA)"],
];
const FACT_LABEL = Object.fromEntries([...Object.values(FACTS).flat(), ...SECTOR_FLAGS,
  ["ai_act.in_scope", "AI-system (art. 3)"], ["ai_act.scope_review_needed", "Scope-afklaring nødvendig"], ["ai_act.is_provider", "Udbyder"],
  ["ai_act.is_deployer", "Idriftsætter"], ["ai_act.gpai_provider", "Udbyder af GPAI-model"], ["ai_act.art6_3_derogation", "Undtagelse art. 6(3)"],
  ["dora.in_scope", "Omfattet af DORA"]]);

function factValue(key, facts) {
  const v = facts?.[key];
  if (key === "ai_act.risk_class") return RISK[v]?.label ?? "–";
  if (key === "ai_act.role") return ROLE[v] ?? "–";
  if (key === "gdpr.dpia_required" && facts["gdpr.dpia_status"]) return DPIA_ST[facts["gdpr.dpia_status"]] ?? (v ? "Ja" : "Nej");
  if (key === "dora.supports_cif" && facts["dora.cif_unknown"]) return "Uafklaret";
  if (v === true) return "Ja";
  if (v === false) return "Nej";
  return v == null ? "–" : String(v);
}
// Fakta, der bygger på ubesvarede spørgsmål, er antagelser (specs/009) – de må ikke ligne svar.
// Strenge antagelser vises som "Ja · antaget"; øvrige standardværdier som "–" (afventer svar).
const FACT_DEPS = {
  "ai_act.role": ["sourcing", "modifies_purchased_system", "markets_under_own_name"],
  "ai_act.uses_gpai": ["uses_gpai"],
  "ai_act.transparency_obligation": ["interacts_with_persons", "generates_content"],
  "dora.supports_cif": ["supports_critical_function"],
  "dora.third_party": ["sourcing", "external_services"],
  "gdpr.personal_data": ["personal_data"],
  "gdpr.art22": ["affects_natural_persons", "decision_role", "legal_or_similar_effect"],
  "gdpr.dpia_required": ["personal_data", "special_categories", "data_subjects", "data_subject_count", "technology_maturity",
    "share_of_customer_base", "processing_duration", "location_data", "breach_physical_harm"],
};
function factMissing(key, st) {
  const deps = FACT_DEPS[key] || [];
  return deps.filter((q) => (st.applicable || []).includes(q) && !st.system.answers[q]);
}
function factShown(key, facts, st) {
  const v = factValue(key, facts);
  if (!st || !factMissing(key, st).length) return v;
  if (key === "dora.supports_cif" && facts["dora.cif_unknown"]) return v;   // "Uafklaret" siger det selv
  if (facts?.[key] === true)
    return html`${v} <span class="pill pill-assumed" title="Ikke besvaret endnu – den strengeste fortolkning antages, til spørgsmålet er besvaret">antaget</span>`;
  return html`<span class="muted" title="Afventer svar">–</span>`;
}
const areaChip = (a, short = true) => html`<span class="chip area-${a}">${short ? S.meta.areas[a].short : S.meta.areas[a].label}</span>`;
const destChip = (t) => html`<span class="chip chip-dest t-${t}">${S.meta.targets[t].label}</span>`;
const riskBadge = (r) => r ? html`<span class="chip solid badge-risk risk-${r}">${RISK[r]?.label ?? r}</span>` : html`<span class="pill">Ikke vurderet</span>`;
const tierBadge = (t) => t ? html`<span class="tier tier-${t}" title="Governance-niveau ${t}">${t}</span>` : html`<span class="muted">–</span>`;
const bar = (frac, ok) => html`<div class="bar ${ok ? "ok" : ""}"><span style="width:${Math.round((frac || 0) * 100)}%"></span></div>`;
const fmtTime = (iso) => iso ? new Date(iso).toLocaleString("da-DK", { dateStyle: "short", timeStyle: "short" }) : "";

// ------------------------------------------------------------------ tilstand
const S = { meta: null, sid: null, state: null, prev: null, errors: {}, justSaved: null, appeared: new Set(), integ: null, area: "all", ownerFilter: null, chat: [], chatBusy: false };
const qById = (id) => S.meta.questions.find((q) => q.id === id);
// DPO'en vælges fra de konfigurerede roller, når de findes – ellers fritekst (specs/014 FR-4)
function dpoInput(value, attrs) {
  const dpos = S.meta.dpos || [];
  if (!dpos.length) return html`<input class="text" placeholder="DPO (navn)" value="${value || ""}" ${raw(attrs)}>`;
  return html`<select class="text" ${raw(attrs)}><option value="">Vælg DPO …</option>
    ${dpos.map((d) => html`<option value="${d.user}" ${d.name === value || d.user === value ? raw("selected") : ""}>${d.name}</option>`)}</select>`;
}
// Mangler de afgørende svar, giver klassifikationen "undetermined" (Ikke fastlagt) – specs/009
const assessedRisk = (st) => st.classification?.facts["ai_act.risk_class"] ?? null;

// ------------------------------------------------------------------ router
async function route() {
  const parts = location.hash.replace(/^#\/?/, "").split("/").filter(Boolean);
  S.book = parts[0] === "guide" || parts[0] === "teknisk" ? parts[0] : null;
  $$(".mainnav a").forEach((a) => a.classList.toggle("active",
    (parts[0] === "krav" && a.dataset.nav === "krav") || (parts[0] === "guide" && a.dataset.nav === "guide") ||
    (parts[0] === "teknisk" && a.dataset.nav === "teknisk") ||
    ((!parts[0] || parts[0] === "system") && a.dataset.nav === "inventar")));
  try {
    if (!parts.length) return await viewPortfolio();
    if (parts[0] === "krav") return await viewLibrary();
    if (parts[0] === "guide" || parts[0] === "teknisk") return await viewGuide(parts[1], parts[2], parts[0]);
    if (parts[0] === "fasttrack" && parts[1]) return await viewFastTrack(decodeURIComponent(parts[1]));
    if (parts[0] === "system" && parts[1]) {
      const sid = decodeURIComponent(parts[1]);
      if (S.sid !== sid) { S.sid = sid; S.state = null; S.prev = null; S.chat = []; S.errors = {}; closeDrawer(); }
      if (!S.state) S.state = await api(`/api/systems/${sid}`);
      const tab = parts[2] || S.state.next_step;
      if (tab === "registrering") return viewRegistration(parts[3]);
      if (tab === "vurdering") return viewAssessment();
      if (tab === "integration") return await viewIntegration();
      if (tab === "dossier") return await viewDossier();
      if (tab === "dpia") return await viewDpia();
      if (tab === "dok" && parts[3]) return await viewDoc(decodeURIComponent(parts[3]));
      if (tab === "gentjek") return await viewFastTrack(S.state.system.fasttrack?.profile, S.state);
    }
    location.hash = "#/";
  } catch (e) {
    main().innerHTML = html`<div class="card empty"><h2>Noget gik galt</h2><p class="muted">${e.message}</p><p style="margin-top:14px"><a class="btn" href="#/">Til inventaret</a></p></div>`.s;
  }
}

// ------------------------------------------------------------------ 1. portefølje
async function viewPortfolio() {
  S.sid = null;
  const data = await api("/api/systems");
  S.portfolio = data;
  S.pf = S.pf || { q: "", risk: null, incomplete: false };
  renderPortfolio();
}

function renderPortfolio() {
  const { kpi, items } = S.portfolio;
  const f = S.pf;
  const shown = items.filter((i) =>
    (!f.q || `${i.name} ${i.owner || ""} ${i.business_unit || ""}`.toLowerCase().includes(f.q.toLowerCase())) &&
    (!f.risk || i.risk_class === f.risk) && (!f.incomplete || i.next_step === "registrering"));
  const riskCounts = Object.keys(RISK).map((r) => [r, items.filter((i) => i.risk_class === r).length]).filter(([, n]) => n);

  const kpis = [
    ["AI-systemer", kpi.total], ["Højrisiko / forbudt", kpi.high_or_prohibited, kpi.prohibited > 0],
    ["DORA-kritiske", kpi.dora_critical], ["Åbne krav", kpi.open_obligations],
    ["Ufuldstændige registreringer", kpi.incomplete], ["Ikke ajour i målsystemer", kpi.out_of_sync],
    ...(kpi.stale ? [["Forældede vurderinger", kpi.stale, true]] : []),
  ];
  main().innerHTML = html`
    <div class="page-head">
      <div><h1>AI-inventar</h1><p class="muted">Alle AI-systemer med regulatorisk status og integration til ServiceNow, Decision Focus og ARIS.</p></div>
      <div class="spacer"></div>
      ${guideLink("inventar", "Brugervejledning")}
      <button class="btn btn-primary" data-action="new-system">+ Registrér AI-system</button>
    </div>
    ${items.length === 0 ? html`
      <div class="card empty">
        <h2>Inventaret er tomt</h2>
        <p class="muted">Start med at registrere det første AI-system. Det tager typisk 10-20 minutter.</p>
        <p style="margin-top:16px"><button class="btn btn-primary" data-action="new-system">Registrér første AI-system</button></p>
      </div>` : html`
    <div class="kpis">${kpis.map(([l, v, alert]) => html`<div class="card kpi ${alert ? "alert" : ""}"><div class="v">${v}</div><div class="l">${l}</div></div>`)}</div>
    <div class="card card-pad" style="margin-top:12px">
      <div class="row" style="margin-bottom:10px"><h3>Risikoprofil efter EU AI Act</h3><span class="spacer"></span>
        ${riskCounts.map(([r, n]) => html`<span class="chip risk-${r}">${RISK[r].label} · ${n}</span>`)}</div>
      <div class="stacked">${riskCounts.map(([r, n]) => html`<span class="risk-${r}" style="width:${(n / items.length) * 100}%" title="${RISK[r].label}: ${n}"></span>`)}</div>
    </div>
    <div class="card" style="margin-top:12px">
      <div class="filters">
        <input class="search" type="search" placeholder="Søg system, ejer eller enhed…" value="${f.q}" data-input="pf-q" aria-label="Søg">
        <button class="togglechip" aria-pressed="${!f.risk}" data-action="pf-risk" data-v="">Alle</button>
        ${Object.keys(RISK).map((r) => html`<button class="togglechip" aria-pressed="${f.risk === r}" data-action="pf-risk" data-v="${r}">${RISK[r].label}</button>`)}
        <span class="spacer"></span>
        <label class="small row"><input type="checkbox" data-input="pf-incomplete" ${f.incomplete ? raw("checked") : ""}> Kun ufuldstændige</label>
        ${kpi.archived ? html`<label class="small row"><input type="checkbox" data-input="pf-archived" ${f.archived ? raw("checked") : ""}> Vis arkiverede (${kpi.archived})</label>` : ""}
      </div>
      <table class="grid stack-sm inv">
        <thead><tr><th>System</th><th>Livscyklus</th><th>EU AI Act</th><th>DORA</th><th>DPIA</th><th>Niveau</th><th>Registrering</th><th>Krav</th><th title="ServiceNow · Decision Focus · ARIS">Integration</th></tr></thead>
        <tbody>${shown.map((i) => html`
          <tr class="click" data-action="open-system" data-id="${i.id}" tabindex="0">
            <td><div class="sysname">${i.name}${i.fasttrack === "active" ? html` <span class="pill pill-ft" title="Registreret via fasttrack">Fasttrack</span>` : ""}</div><div class="tiny muted">${[i.business_unit, i.owner].filter(Boolean).join(" · ") || i.id}</div></td>
            <td data-label="Livscyklus">${LIFECYCLE[i.lifecycle] || "–"}</td>
            <td data-label="EU AI Act">${riskBadge(i.risk_class)}${i.stale ? html` <span class="pill pill-warn" title="Genberegning giver et andet resultat – åbn systemet og genberegn">Forældet</span>` : ""}</td>
            <td data-label="DORA">${i.dora_cif_unknown ? html`<span class="pill pill-warn">Uafklaret</span>` : i.dora_cif ? html`<span class="chip area-dora">Kritisk</span>` : html`<span class="muted">–</span>`}</td>
            <td data-label="DPIA">${i.dpia ? html`<span class="chip area-gdpr">Påkrævet</span>` : html`<span class="muted">–</span>`}</td>
            <td data-label="Niveau">${tierBadge(i.tier)}</td>
            <td data-label="Registrering"><div class="row" style="flex-wrap:nowrap">${bar(i.completeness, i.completeness >= 1)}<span class="tiny muted">${Math.round(i.completeness * 100)}%</span></div></td>
            <td data-label="Krav"><div class="row" style="flex-wrap:nowrap">${bar(i.obligations_total ? i.obligations_done / i.obligations_total : 0, true)}<span class="tiny muted">${i.obligations_done}/${i.obligations_total}</span></div></td>
            <td data-label="Integration"><span class="dots">${[["servicenow", "SN"], ["decision_focus", "DF"], ["aris", "AR"]].map(([t, a]) =>
              html`<span class="dot ${i.sync[t]}" title="${S.meta.targets[t].label}: ${SYNC[i.sync[t]]}">${a}</span>`)}</span></td>
          </tr>`)}
        ${shown.length === 0 ? html`<tr><td colspan="9" class="muted" style="text-align:center;padding:28px">Ingen systemer matcher filtrene.</td></tr>` : ""}
        </tbody>
      </table>
    </div>`}
    ${f.archived && S.portfolio.archived.length ? html`
    <div class="card" style="margin-top:12px">
      <div class="card-pad"><h3>Arkiverede systemer</h3><p class="small muted">Indgår ikke i nøgletal og krav. Data og revisionsspor er bevaret og kan gendannes.</p></div>
      <table class="grid">
        <thead><tr><th>System</th><th>Arkiveret</th><th>Begrundelse</th><th></th></tr></thead>
        <tbody>${S.portfolio.archived.map((i) => html`
          <tr class="click archived-row" data-action="open-system" data-id="${i.id}" tabindex="0">
            <td><div class="sysname">${i.name}</div><div class="tiny muted">${i.id}</div></td>
            <td class="small">${fmtTime(i.archived.at)}<div class="tiny muted">${i.archived.by}</div></td>
            <td class="small">${i.archived.reason}</td>
            <td><button class="btn btn-sm" data-action="restore" data-id="${i.id}">Gendan</button></td>
          </tr>`)}</tbody>
      </table>
    </div>` : ""}`.s;
}

// ------------------------------------------------------------------ systemramme
function systemShell(active, body) {
  const page = active;
  if (active === "dpia" || active === "dok") active = "vurdering";
  const st = S.state;
  const c = st.classification;
  const risk = assessedRisk(st);
  const obs = st.obligations;
  const done = obs.filter((o) => ["implemented", "not_applicable"].includes(o.status)).length;
  const syncVals = Object.values(st.sync);
  const steps = [
    ["registrering", "Registrering", `${Math.round(st.completeness * 100)}% udfyldt`, st.next_step !== "registrering"],
    ["vurdering", "Vurdering", obs.length ? `${done}/${obs.length} krav håndteret` : "Afventer registrering", obs.length > 0 && done === obs.length],
    ["integration", "Integration", syncVals.every((v) => v === "current") ? "Alle målsystemer ajour" : `${syncVals.filter((v) => v !== "current").length} af 3 mangler`, syncVals.every((v) => v === "current")],
    ["dossier", "Dossier", "Svar, begrundelser og revisionsspor", false],
  ];
  return html`
    <div class="crumbs"><a href="#/">AI-inventar</a> / ${st.system.id}</div>
    <div class="syshead">
      <h1>${st.system.name}</h1>
      ${riskBadge(risk)}
      ${c ? html`<span class="row small muted">Governance-niveau ${tierBadge(c.governance_tier)}</span>` : ""}
      ${st.system.archived ? html`<span class="pill pill-archived">Arkiveret</span>` : ""}
      <span class="spacer"></span>
      ${guideLink(page)}
      ${active === "registrering" && !st.system.archived ? html`<button class="btn" data-action="open-assistant">✦ Assistent</button>` : ""}
      ${st.system.archived ? "" : html`<button class="btn btn-ghost btn-danger-ghost" data-action="archive" title="Fjern fra inventaret – historikken bevares">🗑 Slet/arkivér</button>`}
    </div>
    <nav class="flow" aria-label="Forløb">
      ${steps.map(([id, t, s, isDone], i) => html`
        <a href="#/system/${st.system.id}/${id}" class="${id === active ? "active" : ""} ${isDone ? "done" : ""}" ${id === active ? raw('aria-current="page"') : ""}>
          <span class="num">${isDone && id !== active ? "✓" : i + 1}</span>
          <span><div class="t">${t}</div><div class="s">${s}</div></span>
        </a>`)}
    </nav>
    ${st.system.archived ? html`<div class="banner banner-warn banner-archived" role="status">
      <span>🗄 <b>Arkiveret</b> ${fmtTime(st.system.archived.at)} af ${st.system.archived.by}: „${st.system.archived.reason}“.
        Systemet er skrivebeskyttet og indgår ikke i inventaret; dossier og revisionsspor er bevaret.</span>
      <button class="btn btn-sm" data-action="restore">Gendan</button></div>` : ""}
    ${fastTrackBanner(st, page)}
    ${risk === "prohibited" ? html`<div class="banner banner-bad" role="alert">⛔ Systemet indeholder forbudt AI-praksis (AI Act art. 5) og må ikke anvendes. Eskalér til AI-komitéen.</div>` : ""}
    ${st.system.archived && !["dossier", "dpia", "dok"].includes(page) ? html`<div class="locked" inert>${body}</div>` : body}`;
}

// ------------------------------------------------------------------ 2. registrering
function viewRegistration(sectionId) {
  const st = S.state;
  const sections = S.meta.sections;
  const sec = sections.find((s) => s.id === sectionId) || sections.find((s) => !st.sections.find((x) => x.id === s.id).complete) || sections[0];
  S.section = sec.id;
  renderRegistration();
}

function renderRegistration() {
  const st = S.state;
  const sections = S.meta.sections;
  const sec = sections.find((s) => s.id === S.section);
  const idx = sections.indexOf(sec);
  const secState = Object.fromEntries(st.sections.map((s) => [s.id, s]));
  const qs = S.meta.questions.filter((q) => q.section === sec.id && st.applicable.includes(q.id));
  const next = sections[idx + 1];
  const prev = sections[idx - 1];
  const missing = st.missing_required.length + st.sections.reduce((n, s) => n + s.unconfirmed.length, 0);

  const stepsNav = html`
    <nav class="card steps" aria-label="Trin i registreringen">
      ${sections.map((s, i) => {
        const ss = secState[s.id];
        const cls = [s.id === sec.id ? "active" : "", ss.complete ? "complete" : ss.unconfirmed.length ? "attention" : ""].join(" ");
        return html`<a href="#/system/${st.system.id}/registrering/${s.id}" class="${cls}">
          <span class="ic">${ss.complete ? "✓" : ss.unconfirmed.length ? "!" : i + 1}</span>
          <span><div class="st">${s.title}</div>
            <div class="sm">${s.informs.map((a) => html`<span class="areadot area-${a}" title="${S.meta.areas[a].label}"></span>`)}
              <span>${ss.answered}/${ss.required} påkrævede</span></div></span></a>`;
      })}
      <div class="steps-foot">
        <div class="row small" style="justify-content:space-between"><span class="muted">Samlet</span><b>${Math.round(st.completeness * 100)}%</b></div>
        ${bar(st.completeness, st.completeness >= 1)}
      </div>
    </nav>`;

  const lookup = sec.id === "basis" ? html`
    <div class="lookup">
      <div class="row"><span class="chip t-servicenow">ServiceNow</span><b class="small">Findes systemet allerede i CMDB? Hent oplysningerne i stedet for at taste dem.</b>${gq("registrering/hent-data-fra-servicenow", "Hentede svar skal bekræftes")}</div>
      <form class="row" style="margin-top:10px" data-form="lookup">
        <input name="q" placeholder="Søg på navn eller sys_id" aria-label="Søg i ServiceNow" value="${S.lookupQ || ""}">
        <button class="btn btn-sm" type="submit">Søg</button>
      </form>
      ${S.lookupErr ? html`<div class="errbox">${S.lookupErr}</div>` : ""}
      ${S.lookupHits ? html`<ul>${S.lookupHits.length ? S.lookupHits.map((h) => html`<li><div><b>${h.name}</b><div class="tiny muted">${h.owner || ""} ${h.ref}</div></div><span class="spacer"></span>
        <button class="btn btn-sm" data-action="prefill" data-system="servicenow" data-ref="${h.ref}">Brug</button></li>`) : html`<li class="muted small">Ingen match – udfyld manuelt nedenfor.</li>`}</ul>` : ""}
    </div>` : "";

  main().innerHTML = systemShell("registrering", html`
    <div class="reg">
      ${stepsNav}
      <section class="card" aria-labelledby="sec-title">
        <div class="sec-head">
          <div class="tiny muted" style="font-weight:650;text-transform:uppercase;letter-spacing:.05em">Trin ${idx + 1} af ${sections.length}</div>
          <h2 id="sec-title">${sec.title}</h2>
          <p>${sec.description}</p>
          <div class="q-meta" style="margin:10px 0 0">${sec.informs.map((a) => areaChip(a, false))}</div>
        </div>
        ${lookup}
        ${qs.map(renderQuestion)}
        <div class="sec-foot">
          ${prev ? html`<a class="btn btn-ghost" href="#/system/${st.system.id}/registrering/${prev.id}">← ${prev.title}</a>` : ""}
          <span class="spacer"></span>
          ${next ? html`<a class="btn btn-primary" href="#/system/${st.system.id}/registrering/${next.id}">Næste: ${next.title} →</a>`
            : missing ? html`<span class="small muted">${missing} svar mangler eller skal bekræftes</span><a class="btn" href="#/system/${st.system.id}/vurdering">Se foreløbig vurdering</a>`
            : html`<a class="btn btn-primary" href="#/system/${st.system.id}/vurdering">Se vurdering →</a>`}
        </div>
      </section>
      ${renderPanel()}
    </div>`).s;
  S.appeared.clear();
  S.justSaved = null;
}

function renderQuestion(q) {
  const a = S.state.system.answers[q.id];
  const v = a?.value;
  const err = S.errors[q.id];
  const unconfirmed = a && !a.confirmed;
  const name = `q-${q.id}`;
  let input;
  if (q.type === "text") {
    input = html`<input class="text" id="${name}" ${q.help ? raw(`aria-describedby="${name}-hint"`) : ""} data-q="${q.id}" value="${v ?? ""}" autocomplete="off">`;
  } else if (q.type === "longtext") {
    input = html`<textarea class="text" id="${name}" ${q.help ? raw(`aria-describedby="${name}-hint"`) : ""} data-q="${q.id}">${v ?? ""}</textarea>`;
  } else if (q.type === "bool") {
    input = html`<div class="seg" role="group" aria-labelledby="${name}-l">
      <button type="button" data-action="set-bool" data-q="${q.id}" data-v="true" aria-pressed="${v === true}">Ja</button>
      <button type="button" data-action="set-bool" data-q="${q.id}" data-v="false" aria-pressed="${v === false}">Nej</button></div>`;
  } else {
    const multi = q.type === "multichoice";
    const opts = Object.entries(q.options);
    const sel = multi ? new Set(v || []) : new Set(v != null ? [v] : []);
    if (!multi && opts.length <= 3) {
      input = html`<div class="seg" role="group" aria-labelledby="${name}-l">${opts.map(([k, l]) =>
        html`<button type="button" data-action="set-choice" data-q="${q.id}" data-v="${k}" aria-pressed="${sel.has(k)}" ${q.option_help?.[k] ? raw(`title="${esc(q.option_help[k])}"`) : ""}>${l}</button>`)}</div>
        ${opts.some(([k]) => q.option_help?.[k]) ? html`<div class="tiny muted" style="margin-top:4px">${opts.filter(([k]) => q.option_help?.[k]).map(([k, l]) => `${l}: ${q.option_help[k]}`).join(" · ")}</div>` : ""}`;
    } else {
      input = html`<div class="opts" role="group" aria-labelledby="${name}-l">${opts.map(([k, l]) => html`
        <label class="opt ${sel.has(k) ? "on" : ""} ${q.id === "prohibited_practices" && k !== "none" ? "danger" : ""}">
          <input type="${multi ? "checkbox" : "radio"}" name="${name}" data-q="${q.id}" data-opt="${k}" ${sel.has(k) ? raw("checked") : ""}>
          <span>${l}${q.option_help?.[k] ? html`<small class="opt-help">${q.option_help[k]}</small>` : ""}</span></label>`)}</div>`;
    }
  }
  const open = !!S.help?.[q.id];
  const dests = q.destinations.map((d) => S.meta.targets[d]?.label || d);
  return html`
    <div class="q ${unconfirmed ? "unconfirmed" : ""} ${err ? "error" : ""} ${S.appeared.has(q.id) ? "appear" : ""}" data-qwrap="${q.id}">
      <div class="q-tools">
        ${S.justSaved === q.id ? html`<span class="saved">✓ Gemt</span>` : ""}
        ${a && !q.required ? html`<button class="linkbtn tiny" data-action="clear" data-q="${q.id}">Ryd</button>` : ""}
      </div>
      <label class="q-label" id="${name}-l" for="${name}">${q.text}${q.required ? html`<span class="req" title="Påkrævet">*</span>` : ""}</label>
      <div class="q-meta">
        ${q.informs.map((x) => areaChip(x))}
        ${q.destinations.length ? q.destinations.map(destChip) : html`<span class="chip chip-dest t-governance_store" title="Opbevares kun i governance-store">Kun governance-store</span>`}
        <button class="linkbtn tiny" data-action="toggle-help" data-q="${q.id}" aria-expanded="${open}" aria-controls="${name}-why">${open ? "Skjul" : "Hvorfor spørger vi?"}</button>
      </div>
      ${q.help ? html`<div class="q-hint" id="${name}-hint">${q.help}</div>` : ""}
      ${open ? html`<div class="q-help" id="${name}-why">
        ${q.why ? html`<p>${q.why}</p>` : ""}
        <p class="tiny">${q.reference ? html`<span class="ref">${q.reference}</span> ` : ""}Indgår i ${q.informs.map((x) => S.meta.areas[x].label).join(", ")}${dests.length ? ` · sendes til ${dests.join(", ")}` : " · opbevares kun i governance-store"}.</p>
        ${q.guide ? html`<p class="tiny"><a href="#/guide/${q.guide}">Læs mere i vejledningen →</a></p>` : ""}
      </div>` : ""}
      ${input}
      ${err ? html`<div class="q-err" role="alert">${err}</div>` : ""}
      ${a?.source === "fasttrack" && !unconfirmed ? html`<div class="q-ft"><span class="pill pill-ft">Fasttrack</span> ${a.note || "Udfyldt af fasttracket."}</div>` : ""}
      ${unconfirmed ? html`<div class="q-src">⚠ ${a.source === "agent_inferred" ? "Foreslået af assistenten" : `Hentet fra ${SOURCE[a.source] || a.source}`} – kontrollér og bekræft.
        <button class="btn btn-sm" data-action="confirm" data-q="${q.id}">Bekræft</button></div>` : ""}
    </div>`;
}

function areaPending(area) {
  const st = S.state;
  return S.meta.questions.filter((q) => q.required && q.informs.includes(area) && st.applicable.includes(q.id) &&
    (!st.system.answers[q.id] || !st.system.answers[q.id].confirmed)).length;
}

function renderPanel() {
  const c = S.state.classification;
  const facts = c?.facts || {};
  const pf = S.prev?.classification?.facts || {};
  const changed = (k) => S.prev && JSON.stringify(pf[k]) !== JSON.stringify(facts[k]);
  const risk = facts["ai_act.risk_class"];
  const aiPending = areaPending("ai_act");
  const riskReason = c?.rationale.find((r) => r.fact === "ai_act.risk_class");
  const hasRiskInputs = S.state.system.answers.use_cases && S.state.system.answers.prohibited_practices;
  const counts = Object.fromEntries(AREA_ORDER.map((a) => [a, S.state.obligations.filter((o) => o.area === a).length]));

  return html`
    <aside class="panel" aria-label="Regulatorisk billede" aria-live="polite">
      ${hasRiskInputs && risk ? html`
        <div class="riskcard risk-${risk} ${changed("ai_act.risk_class") ? "flash" : ""}">
          <div class="k">EU AI Act ${aiPending ? "· foreløbig" : ""}</div>
          <div class="v">${RISK[risk].long}</div>
          <p>${riskReason?.reason || RISK[risk].text}</p>
        </div>` : html`
        <div class="riskcard pending">
          <div class="k muted">EU AI Act</div>
          <div class="v" style="font-size:17px">Risikoklasse afventer</div>
          <p class="muted">Udfyld <b>Anvendelse og påvirkning</b> for at se klassifikationen.</p>
        </div>`}
      <div class="card" style="margin-top:12px">
        <div class="card-head"><h3>Regulatorisk billede</h3><span class="spacer"></span>
          ${c ? html`<span class="row small muted">Niveau ${tierBadge(c.governance_tier)}</span>` : ""}</div>
        ${["ai_act", "dora", "gdpr"].map((a) => {
          const pending = areaPending(a);
          return html`<div class="area-block">
            <h4>${areaChip(a, false)}<span class="spacer"></span>${pending ? html`<span class="pill pill-warn">${pending} svar mangler</span>` : html`<span class="pill pill-ok">Afklaret</span>`}</h4>
            <dl class="kv">${FACTS[a].filter(([k]) => k !== "ai_act.risk_class").map(([k, l]) =>
              html`<dt>${l}</dt><dd class="${changed(k) ? "flash" : ""}">${factShown(k, facts, S.state)}</dd>`)}</dl></div>`;
        })}
        <div class="area-block">
          <h4>${areaChip("sector", false)}</h4>
          ${(() => { const on = SECTOR_FLAGS.filter(([k]) => facts[k]); return on.length
            ? html`<div class="row">${on.map(([k, l]) => html`<span class="pill ${changed(k) ? "flash" : ""}">${l}</span>`)}</div>`
            : html`<p class="small muted">Ingen sektorspecifikke regler aktiveret endnu.</p>`; })()}
        </div>
        <div class="area-block">
          <h4>Gældende krav <span class="spacer"></span><b>${S.state.obligations.length}</b></h4>
          <div class="row">${AREA_ORDER.filter((a) => counts[a]).map((a) => html`<span class="chip area-${a}">${S.meta.areas[a].short} ${counts[a]}</span>`)}</div>
        </div>
      </div>
      ${c?.open_points.length ? html`<div class="card card-pad" style="margin-top:12px"><h3>Åbne punkter ${gq("faq/hvorfor-giver-ved-ikke-strengere-krav", "Hvorfor giver \"ved ikke\" strengere krav?")}</h3>
        <ul class="open-points">${c.open_points.map((p) => html`<li class="${p.startsWith("FORBUDT") ? "bad" : ""}">${p}</li>`)}</ul></div>` : ""}
    </aside>`;
}

// Gem-kald serialiseres, så et hurtigt klik efter en tekstændring ikke giver forældet tilstand
let saveQueue = Promise.resolve();
function saveAnswers(answers, opts = {}) {
  saveQueue = saveQueue.then(() => doSave(answers, opts));
  return saveQueue;
}
async function doSave(answers, { focusId } = {}) {
  const before = new Set(S.state.applicable);
  const qid = Object.keys(answers)[0];
  try {
    const res = await api(`/api/systems/${S.sid}/answers`, { method: "PATCH", body: { answers } });
    S.prev = S.state;
    S.state = res;
    for (const k of Object.keys(answers)) delete S.errors[k];
    for (const e of res.errors) { const [k, ...rest] = e.split(": "); S.errors[k] = rest.join(": ") || e; }
    res.applicable.filter((id) => !before.has(id)).forEach((id) => S.appeared.add(id));
    if (!res.errors.length) S.justSaved = qid;
  } catch (e) {
    toast(e.message, true);
  }
  rerenderKeepingFocus(focusId);
}

function rerenderKeepingFocus(focusId) {
  const active = document.activeElement;
  const id = focusId || active?.id;
  const sel = active && "selectionStart" in active ? [active.selectionStart, active.selectionEnd] : null;
  const scroll = window.scrollY;
  renderRegistration();
  window.scrollTo(0, scroll);
  const el = id && document.getElementById(id);
  if (el) { el.focus({ preventScroll: true }); if (sel && el.setSelectionRange) try { el.setSelectionRange(...sel); } catch { } }
}

// ------------------------------------------------------------------ assistent
function openDrawer() {
  const d = $("#drawer");
  d.hidden = false;
  renderDrawer();
  if (!S.chat.length) sendChat(null);
  setTimeout(() => $("#chat-input")?.focus(), 50);
}
function closeDrawer() { const d = $("#drawer"); if (d) d.hidden = true; }
function renderDrawer() {
  const d = $("#drawer");
  if (d.hidden) return;
  d.innerHTML = html`
    <div class="dh"><b>✦ Assistent</b><span class="tiny" style="opacity:.75">Claude · registrerer svar i formularen</span><span class="spacer"></span>
      <button class="btn btn-ghost btn-sm" data-action="close-assistant" aria-label="Luk">✕</button></div>
    <div class="msgs" id="msgs">
      <div class="msg sys">Assistenten stiller spørgsmål, slår op i ServiceNow/ARIS og udfylder formularen. Klassifikationen beregnes altid af systemets regler.</div>
      ${S.chat.map((m) => html`<div class="msg ${m.who}">${m.text}</div>`)}
      ${S.chatBusy ? html`<div class="typing">Assistenten arbejder…</div>` : ""}
    </div>
    <form class="composer" data-form="chat">
      <textarea id="chat-input" name="m" placeholder="Skriv til assistenten…" aria-label="Besked" ${S.chatBusy ? raw("disabled") : ""}></textarea>
      <button class="btn btn-primary" type="submit" ${S.chatBusy ? raw("disabled") : ""}>Send</button>
    </form>`.s;
  const m = $("#msgs");
  m.scrollTop = m.scrollHeight;
}
async function sendChat(text) {
  if (text) S.chat.push({ who: "u", text });
  S.chatBusy = true;
  renderDrawer();
  try {
    const res = await api(`/api/systems/${S.sid}/chat`, { method: "POST", body: text ? { message: text } : {} });
    res.replies.forEach((r) => S.chat.push({ who: "a", text: r }));
    S.prev = S.state;
    S.state = res.state;
    if (location.hash.includes("/registrering")) renderRegistration();
  } catch (e) {
    S.chat.push({ who: "sys", text: e.status === 503 ? `Assistenten er ikke tilgængelig i dette miljø: ${e.message}\nDu kan udfylde formularen direkte.` : e.message });
  }
  S.chatBusy = false;
  renderDrawer();
  $("#chat-input")?.focus();
}

// ------------------------------------------------------------------ 3. vurdering
function viewAssessment() {
  const st = S.state;
  const c = st.classification;
  if (!c || !Object.keys(st.system.answers).length) {
    main().innerHTML = systemShell("vurdering", html`<div class="card empty"><h2>Ingen vurdering endnu</h2>
      <p class="muted">Besvar spørgsmålene i registreringen først.</p>
      <p style="margin-top:14px"><a class="btn btn-primary" href="#/system/${st.system.id}/registrering">Gå til registrering</a></p></div>`).s;
    return;
  }
  const f = c.facts;
  const risk = f["ai_act.risk_class"];
  const obs = st.obligations;
  const byArea = Object.fromEntries(AREA_ORDER.map((a) => [a, obs.filter((o) => o.area === a)]));
  const doneOf = (list) => list.filter((o) => ["implemented", "not_applicable"].includes(o.status)).length;
  const area = S.area;
  const owners = ["decision_focus", "servicenow", "aris", "governance_store"];
  let list = area === "all" ? obs : byArea[area];
  if (S.ownerFilter) list = list.filter((o) => o.system_of_record === S.ownerFilter);
  const rationale = c.rationale.filter((r) => area === "all" || (r.fact.split(".")[0] === area));
  const riskReason = c.rationale.find((r) => r.fact === "ai_act.risk_class");
  const today = new Date().toISOString().slice(0, 10);
  const incomplete = st.next_step === "registrering";

  main().innerHTML = systemShell("vurdering", html`
    ${staleBanner(st)}
    ${incomplete ? html`<div class="banner banner-warn">Vurderingen er foreløbig – ${st.missing_required.length} påkrævede svar mangler eller er ubekræftede. <a href="#/system/${st.system.id}/registrering">Færdiggør registreringen</a></div>` : ""}
    <div class="card verdict">
      <div class="big risk-${risk}">${RISK[risk]?.long}</div>
      <div>
        <h2>${st.system.name} er vurderet som ${RISK[risk]?.phrase} ${gq(risk === "high" ? "faq/hvorfor-er-mit-system-hoejrisiko" : "vurdering/risikoklasse-efter-eu-ai-act", "Risikoklasser efter EU AI Act")}</h2>
        <p class="muted">${riskReason?.reason} <span class="ref">${riskReason?.reference}</span></p>
        ${f["ai_act.prohibition_pending_review"] ? html`<div class="banner banner-bad" style="margin:10px 0 0">Mulig forbudt praksis – systemet behandles som forbudt, indtil Legal har vurderet det (AI Act art. 5).</div>` : ""}
        <p class="small" style="margin-top:8px"><span class="pill ${CSTATUS[c.status]?.cls}">${CSTATUS[c.status]?.label}</span>
          <span class="muted">${CSTATUS[c.status]?.text} Vurderet pr. ${c.as_of} · regelversion <span class="mono">${c.rule_version}</span>.</span></p>
        ${c.open_points.length ? html`<ul class="open-points" style="margin-top:10px">${c.open_points.map((p) => html`<li class="${p.startsWith("FORBUDT") ? "bad" : ""}">${p}</li>`)}</ul>` : ""}
      </div>
      <dl class="facts">
        <dt>Rolle</dt><dd>${factMissing("ai_act.role", st).length ? html`<span class="muted">–</span>` : (f["ai_act.roles"] || []).map((r) => ROLES[r] || r).join(", ") || ROLE[f["ai_act.role"]] || "–"}</dd>
        <dt>Governance-niveau ${gq("vurdering/governance-niveau", "Governance-niveau 1-3")}</dt><dd>${tierBadge(c.governance_tier)}</dd>
        <dt>Revurdering</dt><dd>hver ${c.review_interval_months}. måned</dd>
        <dt>DORA-kritisk</dt><dd>${factShown("dora.supports_cif", f, st)}</dd>
        <dt>DPIA</dt><dd>${factShown("gdpr.dpia_required", f, st)}</dd>
      </dl>
    </div>
    ${decisionCards(st, f)}
    ${f["gdpr.personal_data"] ? dpiaCard(st, f) : ""}
    ${docsCard(st)}
    <p class="tiny muted" style="margin:10px 2px">Vurderingen er beslutningsstøtte. Den er ikke en juridisk godkendelse og erstatter ikke Legal/Compliance' og DPO'ens vurdering.</p>

    <div class="areas" role="tablist" aria-label="Regulatoriske områder">
      ${AREA_ORDER.map((a) => html`
        <button class="card areacard area-${a} ${area === a ? "sel" : ""}" role="tab" aria-selected="${area === a}" data-action="area" data-v="${a}">
          <div class="row"><span class="l">${S.meta.areas[a].label}</span><span class="spacer"></span><span class="n">${byArea[a].length}</span></div>
          <div class="s">${AREA_DESC[a]}</div>
          ${bar(byArea[a].length ? doneOf(byArea[a]) / byArea[a].length : 0, true)}
          <div class="tiny muted" style="margin-top:4px">${doneOf(byArea[a])} af ${byArea[a].length} krav håndteret</div>
        </button>`)}
    </div>

    <div class="section-title"><h2>${area === "all" ? "Konklusioner" : `Konklusioner – ${S.meta.areas[area].label}`}</h2>
      ${area !== "all" ? html`<button class="linkbtn small" data-action="area" data-v="all">Vis alle områder</button>` : ""}</div>
    <div class="card">
      ${area === "sector" ? html`<ul class="concl">${SECTOR_FLAGS.map(([k, l]) => html`<li><span class="f">${l}</span><span>${f[k] ? "Aktiveret af anvendelse/svar" : "Ikke relevant"}</span><span>${f[k] ? html`<span class="pill pill-ok">Ja</span>` : html`<span class="muted">–</span>`}</span></li>`)}</ul>`
        : html`<ul class="concl">${rationale.map((r) => html`<li><span class="f">${FACT_LABEL[r.fact] || r.fact}</span>
          <span><b>${factShown(r.fact, f, st)}</b> – ${r.reason}</span><span class="ref">${r.reference || ""}</span></li>`)}</ul>`}
    </div>

    <div class="section-title"><h2>Krav ${gq("vurdering/regulatorisk-billede-og-krav", "Krav og kravstatus")}</h2><span class="muted small">${list.length} krav</span><span class="spacer"></span>
      <span class="small muted">Ejes i:</span>
      <button class="togglechip" aria-pressed="${!S.ownerFilter}" data-action="owner" data-v="">Alle</button>
      ${owners.map((t) => html`<button class="togglechip" aria-pressed="${S.ownerFilter === t}" data-action="owner" data-v="${t}">${S.meta.targets[t].label}</button>`)}
    </div>
    <div class="card">
      ${list.length ? (area === "all" ? AREA_ORDER : [area]).map((ar) => {
        const group = list.filter((o) => o.area === ar);
        return group.length ? html`${area === "all" ? html`<div class="grouphead">${areaChip(ar, false)}<span class="tiny muted">${doneOf(group)} af ${group.length} håndteret</span></div>` : ""}
          ${group.map(renderObligation)}` : "";
      }) : html`<p class="card-pad muted">Ingen krav i dette udsnit.</p>`}
    </div>

    ${incidentCard(st)}

    <div class="two" style="margin-top:20px">
      <div class="card card-pad"><h3 style="margin-bottom:8px">Relevante frister</h3>
        <ul class="timeline">${S.meta.timeline.map((m) => html`<li class="${m.date < today ? "past" : ""}"><span class="mono">${m.date}</span>
          <span><b>${m.regulation}</b> – ${m.event} ${m.verify ? html`<span class="pill pill-warn">verificér</span>` : ""}</span></li>`)}</ul></div>
      <div class="card card-pad"><h3>Næste skridt</h3>
        <p class="muted small" style="margin:6px 0 14px">Indlejr de relevante data i ServiceNow, Decision Focus og ARIS. Du ser præcis, hvilke felter der sendes, før noget skrives.</p>
        <a class="btn btn-primary" href="#/system/${st.system.id}/integration">Gå til integration →</a></div>
    </div>`).s;
}

// Pligter ved en hændelse (specs/014 FR-6): AI Act, DORA og GDPR art. 33-34 – parallelle spor
function incidentCard(st) {
  const inc = st.incidents;
  if (!inc || !inc.tracks.length) return "";
  return html`<div class="card card-pad" style="margin-top:20px" id="incidents">
    <h3>Ved en hændelse</h3>
    <p class="small muted" style="margin:4px 0 10px">En hændelse kan på samme tid være en alvorlig hændelse efter AI Act, en IKT-hændelse efter DORA og et brud på persondatasikkerheden efter GDPR. Sporene håndteres parallelt.</p>
    ${inc.tracks.map((t) => html`<div class="inc-track"><div class="row"><b>${t.label}</b><span class="spacer"></span><span class="ref">${t.reference}</span></div>
      <ul class="small">${t.duties.map((d) => html`<li>${d.condition ? html`<i>${d.condition}:</i> ` : ""}${d.text}${d.deadline ? html` <span class="pill pill-warn">${d.deadline}</span>` : ""} <span class="ref">${d.reference}</span></li>`)}</ul></div>`)}
  </div>`;
}

function obCoverage(o) {
  const cv = (S.state?.system.fasttrack?.coverage || []).find((c) => c.requirement === o.requirement_id);
  return cv ? html`<div class="ev">${coveredPill(cv)}<span>${coveredText(cv)}</span></div>` : "";
}

const renderObligation = (o) => html`
        <div class="obl ${o.severity === "critical" ? "crit" : ""}">
          <div>
            <h3>${areaChip(o.area)} <span class="mono">${o.requirement_id}</span> ${o.title}</h3>
            <div class="row" style="margin-top:4px"><span class="ref">${o.regulation} · ${o.reference}</span>
              <span class="pill" title="Kildetype">${SOURCE_TYPE[o.source_type] || o.source_type}</span>
              ${o.verification !== "verified_primary" ? html`<span class="pill pill-warn" title="${o.verification === "pending_legal_review" ? "Afventer juridisk vurdering" : "Ikke verificeret mod primærkilden"}">${o.verification === "pending_legal_review" ? "Afventer Legal" : "Ikke verificeret"}</span>` : ""}
              ${o.applicability === "future" ? html`<span class="pill pill-assumed">Gælder fra ${o.applies_from}</span>` : ""}
              ${o.applicability === "not_applicable_transitional" ? html`<span class="pill pill-assumed" title="AI Act art. 111(2)">Overgangsregel</span>` : ""}
              ${o.scope === "entity" ? html`<span class="pill" title="Opfyldes på virksomhedsniveau">Virksomhed</span>` : ""}
              ${o.reconfirm ? html`<span class="pill pill-warn" title="Kravets tekst er ændret, siden status blev sat">Skal genbekræftes</span>` : ""}</div>
            <p class="ctl">${o.control}</p>
            ${o.applicability !== "current" && o.preparation ? html`<p class="tiny muted"><b>Forberedelse:</b> ${o.preparation}</p>` : ""}
            <div class="ev"><span class="muted">Evidens:</span>${o.evidence.map((e) => html`<span class="pill">${e}</span>`)}</div>
            ${obCoverage(o)}
          </div>
          <div class="side">
            <select class="status s-${o.status}" data-action-change="status" data-req="${o.requirement_id}" aria-label="Status for ${o.requirement_id}">
              ${Object.entries(STATUS).map(([k, l]) => html`<option value="${k}" ${o.status === k ? raw("selected") : ""}>${l}</option>`)}
            </select>
            <div class="row" style="justify-content:flex-end"><span class="tiny muted">Ejes i</span>${destChip(o.system_of_record)}</div>
            ${o.operational_system ? html`<div class="row" style="justify-content:flex-end"><span class="tiny muted">Drift i</span>${destChip(o.operational_system)}</div>` : ""}
          </div>
        </div>`;

// ------------------------------------------------------------------ 4. integration
async function viewIntegration() {
  S.integ = await api(`/api/systems/${S.sid}/integration`);
  renderIntegration();
}
function renderIntegration() {
  const st = S.state;
  const { targets, governance_store: gs } = S.integ;
  const pillFor = (s) => s === "current" ? "pill-ok" : s === "changed" ? "pill-warn" : "";
  const col = (t) => {
    const d = targets[t];
    return html`
      <section class="card tcol t-${t}" aria-labelledby="h-${t}">
        <div class="hd"><h3 id="h-${t}">${d.label}</h3><div class="tiny muted">${d.role}</div>
          <div class="row" style="margin-top:8px"><span class="pill ${pillFor(d.status)}">${SYNC[d.status]}</span></div>
          ${d.synced_at ? html`<div class="tiny muted" style="margin-top:4px">Sidst ${fmtTime(d.synced_at)} · <span class="mono">${d.external_id}</span></div>` : ""}
        </div>
        <div class="bd">
          <p class="small">${d.purpose}</p>
          <table class="fields">${d.fields.map((x) => html`<tr><td class="mono">${x.field}</td><td>${typeof x.value === "boolean" ? (x.value ? "Ja" : "Nej") : Array.isArray(x.value) ? x.value.join(", ") : x.value}</td></tr>`)}</table>
          ${t === "decision_focus" ? html`<p class="small" style="margin-top:10px"><b>${d.assessments.length} kravvurderinger</b> – én pr. gældende krav:</p>
            <div class="row" style="margin-top:6px">${d.assessments.slice(0, 12).map((a) => html`<span class="pill mono">${a.requirement_id}</span>`)}${d.assessments.length > 12 ? html`<span class="tiny muted">+${d.assessments.length - 12} flere</span>` : ""}</div>` : ""}
          ${t === "aris" && d.control_points.length ? html`<p class="small" style="margin-top:10px"><b>Kontrolpunkter der skal modelleres</b></p>
            <ul class="rules">${d.control_points.map((cp) => html`<li><b>${cp.type === "human_oversight" ? "Menneskeligt tilsyn" : "Manuel fallback"}:</b> ${cp.description || "– ikke beskrevet"}</li>`)}</ul>` : ""}
          ${d.rules?.length ? html`<p class="small" style="margin-top:10px"><b>${t === "aris" ? "Modelleringskrav" : "Driftsregler"}</b></p><ul class="rules">${d.rules.map((r) => html`<li>${r}</li>`)}</ul>` : ""}
          ${S.syncErr?.[t] ? html`<div class="errbox">${S.syncErr[t]}</div>` : ""}
        </div>
        <div class="ft"><button class="btn ${d.status === "current" || st.next_step === "registrering" ? "" : "btn-primary"}" style="width:100%" data-action="sync" data-target="${t}" ${d.status === "current" || st.next_step === "registrering" ? raw("disabled") : ""}>
          ${d.status === "current" ? "✓ Ajour" : st.next_step === "registrering" ? "Afventer færdig registrering" : `Synkronisér til ${d.label}`}</button></div>
      </section>`;
  };
  main().innerHTML = systemShell("integration", html`
    <div class="flowline">
      <span class="chip t-governance_store">Governance-store</span> er system of record. Hvert målsystem får <b>kun</b> de felter, det skal bruge – styret af datamappingen.
      ${gq("integration/synkronisering", "Forhåndsvisning og synkronisering")}
    </div>
    ${st.next_step === "registrering" ? html`<div class="banner banner-warn">Registreringen er ikke færdig – der kan først synkroniseres, når alle påkrævede svar er givet og bekræftet. Forhåndsvisningen nedenfor viser, hvad der vil blive sendt. <a href="#/system/${st.system.id}/registrering">Færdiggør registreringen</a></div>` : ""}
    <div class="integ">
      ${["servicenow", "decision_focus", "aris"].map(col)}
      <section class="card tcol t-governance_store">
        <div class="hd"><h3>${gs.label}</h3><div class="tiny muted">${gs.role}</div></div>
        <div class="bd"><p class="small">${gs.purpose}</p>
          <table class="fields">${gs.items.map((i) => html`<tr><td>${i.label}</td><td>${i.value}</td></tr>`)}</table>
          <p class="small" style="margin-top:10px"><b>Bliver kun her</b></p>
          ${(() => {
            const only = S.meta.questions.filter((q) => gs.store_only_answers.includes(q.id));
            const shown = S.showAllStore ? only : only.slice(0, 6);
            return html`<ul class="rules">${shown.map((q) => html`<li>${q.text}</li>`)}</ul>
              ${only.length > 6 ? html`<button class="linkbtn tiny" style="margin-top:6px" data-action="toggle-store">${S.showAllStore ? "Vis færre" : `+ ${only.length - 6} flere`}</button>` : ""}`;
          })()}
        </div>
        <div class="ft"><a class="btn" style="width:100%" href="#/system/${st.system.id}/dossier">Åbn dossier</a></div>
      </section>
    </div>`).s;
}

function confirmModal({ title, body, ok, danger = false, input = null }) {
  // input: { label, placeholder, required } – så resolves modalen med den indtastede tekst
  return new Promise((resolve) => {
    const root = $("#modal-root");
    root.innerHTML = html`<div class="modal-bg"><div class="modal" role="dialog" aria-modal="true" aria-labelledby="m-t">
      <div class="mb"><h2 id="m-t">${title}</h2>${body}
        ${input ? html`<label class="m-label" for="m-in">${input.label}</label>
          <textarea id="m-in" rows="3" placeholder="${input.placeholder || ""}"></textarea><div class="m-err" role="alert"></div>` : ""}</div>
      <div class="mf"><button class="btn" data-m="no">Annullér</button><button class="btn ${danger ? "btn-danger" : "btn-primary"}" data-m="yes">${ok}</button></div></div></div>`.s;
    const done = (v) => { root.innerHTML = ""; document.removeEventListener("keydown", onKey); resolve(v); };
    const onKey = (e) => { if (e.key === "Escape") done(false); };
    document.addEventListener("keydown", onKey);
    root.querySelector('[data-m="yes"]').onclick = () => {
      if (!input) return done(true);
      const v = root.querySelector("#m-in").value.trim();
      if (input.required && !v) { root.querySelector(".m-err").textContent = input.required; root.querySelector("#m-in").focus(); return; }
      done(v);
    };
    root.querySelector('[data-m="no"]').onclick = () => done(false);
    root.querySelector(".modal-bg").onclick = (e) => { if (e.target.classList.contains("modal-bg")) done(false); };
    const inp = root.querySelector("#m-in");
    if (inp) inp.oninput = () => { root.querySelector(".m-err").textContent = ""; };
    (inp || root.querySelector('[data-m="yes"]')).focus();
  });
}

// ------------------------------------------------------------------ DPIA (specs/006-dpia)
const DPIA_STATUS = { draft: "Udkast", dpo_review: "Til DPO-vurdering", approved: "Godkendt" };
const DPIA_FIELD = { risks: "risikovurdering", dpo_name: "DPO", dpo_advice: "DPO-rådgivning", prior_consultation: "forudgående høring", residual_high_risk: "vurdering af restrisiko", residual_rationale: "begrundelse for restrisiko",
  "sections.description": "beskrivelse", "sections.purpose": "formål og grundlag", "sections.necessity": "nødvendighed",
  "sections.measures": "foranstaltninger", "sections.data_subjects_views": "de registreredes synspunkter" };
const LEVEL = { 1: "Lav", 2: "Middel", 3: "Høj", 4: "Meget høj" };

// Platformsdækning for fasttrack-agenter (specs/010): dokumentet laves én gang for platformen, ikke pr. agent
const coveredPill = (cv) => cv.reference ? html`<span class="pill pill-ft" title="${cv.basis}">Dækket af platformen</span>`
  : html`<span class="pill pill-warn" title="${cv.basis}">Afventer platformen</span>`;
const coveredText = (cv) => cv.reference ? html`${cv.label}: <b>${cv.reference}</b>` : html`${cv.label} – angives af Compliance (gælder alle agenter)`;

function dpiaCard(st, f) {
  const cv = (st.documents || []).find((x) => x.type === "dpia")?.covered;
  if (cv && !st.system.dpia) return html`
    <div class="card card-pad dpia-card">
      <div>
        <div class="row"><span class="chip area-gdpr">GDPR art. 35</span><h3>Konsekvensanalyse (DPIA) ${gq("registrering/fasttrack-for-copilot-studio-agenter", "Fasttrack og fælles DPIA")}</h3>${coveredPill(cv)}</div>
        <p class="small" style="margin-top:6px">${coveredText(cv)}. Agenten er registreret via fasttrack og ligger inden for platformens behandling – der skal ikke laves en DPIA for den enkelte agent.</p>
      </div>
      <a class="btn" href="#/system/${st.system.id}/dpia">Se screening</a>
    </div>`;
  const d = st.system.dpia;
  const req = f["gdpr.dpia_required"];
  const pend = factMissing("gdpr.dpia_required", st);
  if (req && !d && pend.length) return html`
    <div class="card card-pad dpia-card">
      <div>
        <div class="row"><span class="chip area-gdpr">GDPR art. 35</span><h3>Konsekvensanalyse (DPIA) ${gq("dpia/screeningen", "DPIA-screeningen")}</h3><span class="pill pill-assumed">Foreløbig</span></div>
        <p class="small" style="margin-top:6px">DPIA <b>antages</b> påkrævet, fordi ${pend.length} spørgsmål om personoplysninger ikke er besvaret endnu. Besvar dem først – så afgøres det, om der skal laves en DPIA.</p>
      </div>
      <a class="btn" href="#/system/${st.system.id}/registrering/data">Besvar spørgsmålene</a>
    </div>`;
  const n = (f["gdpr.dpia_criteria"] || []).length;
  const mand = (f["gdpr.dpia_mandatory_basis"] || []).length;
  return html`
    <div class="card card-pad dpia-card ${req && !d ? "todo" : ""}">
      <div>
        <div class="row"><span class="chip area-gdpr">GDPR art. 35</span><h3>Konsekvensanalyse (DPIA) ${gq("dpia/screeningen", "DPIA-screeningen")}</h3>
          ${d ? html`<span class="pill dpia-${d.status}">${DPIA_STATUS[d.status]}</span>${d.needs_review ? html`<span class="pill pill-warn">Skal genbekræftes</span>` : ""}` : req ? html`<span class="pill pill-bad">Ikke oprettet</span>` : ""}</div>
        <p class="small" style="margin-top:6px"><b>${DPIA_ST[f["gdpr.dpia_status"]] || (req ? "Påkrævet" : "Ikke påkrævet")}</b> – ${n} af 9 EDPB-kriterier opfyldt${mand ? " · obligatorisk efter art. 35(3)" : ""}${(f["gdpr.dpia_national_basis"] || []).length ? " · Datatilsynets liste" : ""}${(f["gdpr.dpia_policy_basis"] || []).length ? " · intern politik" : ""}${d?.review_due ? ` · revurderes senest ${d.review_due}` : ""}.</p>
      </div>
      <a class="btn ${req && (!d || d.status !== "approved") ? "btn-primary" : ""}" href="#/system/${st.system.id}/dpia">${d ? "Åbn DPIA" : req ? "Opret DPIA" : "Se screening"}</a>
    </div>`;
}

// Styrede beslutninger (specs/011 FR-2/FR-4): træffes af Legal/Compliance eller den dataansvarlige – aldrig via svar
// Forældet vurdering (specs/012 FR-2): genberegning i dag giver et andet resultat
function staleBanner(st) {
  const a = st.assessment;
  if (!a || a.current || st.system.archived) return "";
  return html`<div class="banner banner-warn"><b>Vurderingen er forældet.</b> ${a.reasons.join(" ")} Synkronisering er blokeret, indtil den er genberegnet.
    <button class="btn btn-sm" style="margin-left:8px" data-action="reassess">Genberegn</button></div>`;
}

function decisionCards(st, f) {
  const dec = st.system.decisions || {};
  const out = [];
  const a63 = f["ai_act.art6_3_status"];
  if (["claimed", "approved", "rejected"].includes(a63)) {
    const d = dec.art6_3;
    out.push(html`<div class="card card-pad dpia-card ${a63 === "claimed" ? "todo" : ""}"><div>
      <div class="row"><span class="chip area-ai_act">AI Act art. 6(3)-(4)</span><h3>Undtagelse fra højrisiko</h3>
        <span class="pill ${a63 === "approved" ? "pill-ok" : a63 === "rejected" ? "pill-bad" : "pill-warn"}">${{ claimed: "Afventer godkendelse", approved: "Godkendt", rejected: "Afvist" }[a63]}</span></div>
      <p class="small" style="margin-top:6px">${a63 === "claimed" ? "Undtagelsen er gjort gældende, men systemet behandles som højrisiko, indtil Legal/Compliance har godkendt art. 6(4)-vurderingen." : html`${d.decided_by}, ${d.decided_at.slice(0, 10)}: ${d.rationale}${d.reference ? html` · <span class="mono">${d.reference}</span>` : ""}`}</p></div>
      ${st.system.archived ? "" : html`<button class="btn ${a63 === "claimed" ? "btn-primary" : ""}" data-action="decide" data-kind="art6_3">${a63 === "claimed" ? "Træf beslutning" : "Ny beslutning"}</button>`}</div>`);
  }
  const t111 = f["ai_act.art111_2_status"];
  if (["claimed", "confirmed", "rejected"].includes(t111)) {
    const d = dec.art111_2;
    out.push(html`<div class="card card-pad dpia-card ${t111 === "claimed" ? "todo" : ""}"><div>
      <div class="row"><span class="chip area-ai_act">AI Act art. 111(2)</span><h3>Overgangsregel for systemer i brug før 2.12.2027</h3>
        <span class="pill ${t111 === "confirmed" ? "pill-ok" : t111 === "rejected" ? "pill-bad" : "pill-warn"}">${{ claimed: "Afventer Legal", confirmed: "Bekræftet", rejected: "Afvist" }[t111]}</span></div>
      <p class="small" style="margin-top:6px">${t111 === "claimed" ? "Overgangsreglen er gjort gældende, men højrisikokravene vises som gældende eller kommende krav, indtil Legal har bekræftet ibrugtagningsdatoen, og at senere ændringer ikke er væsentlige designændringer."
        : html`${d.decided_by}, ${d.decided_at.slice(0, 10)}: ${d.rationale}`}</p></div>
      ${st.system.archived ? "" : html`<button class="btn ${t111 === "claimed" ? "btn-primary" : ""}" data-action="decide" data-kind="art111_2">${t111 === "claimed" ? "Træf beslutning" : "Ny beslutning"}</button>`}</div>`);
  }
  // Art. 49-undtagelse ved tredjelandsoverførsel (specs/016 FR-4)
  const g49 = f["gdpr.art49_status"];
  if (["claimed", "approved", "rejected"].includes(g49)) {
    const d = dec.gdpr_art49;
    out.push(html`<div class="card card-pad dpia-card ${g49 === "claimed" ? "todo" : ""}"><div>
      <div class="row"><span class="chip area-gdpr">GDPR art. 49</span><h3>Overførsel efter en undtagelse</h3>
        <span class="pill ${g49 === "approved" ? "pill-ok" : g49 === "rejected" ? "pill-bad" : "pill-warn"}">${{ claimed: "Afventer Legal", approved: "Godkendt", rejected: "Afvist" }[g49]}</span></div>
      <p class="small" style="margin-top:6px">${g49 === "claimed" ? "Overførslen til tredjelandet bygger på en undtagelse i art. 49. Undtagelserne kan kun bruges lejlighedsvis – Legal vurderer, om de kan bruges her."
        : html`${d.decided_by}, ${d.decided_at.slice(0, 10)}: ${d.rationale}`}</p></div>
      ${st.system.archived ? "" : html`<button class="btn ${g49 === "claimed" ? "btn-primary" : ""}" data-action="decide" data-kind="gdpr_art49">${g49 === "claimed" ? "Træf beslutning" : "Ny beslutning"}</button>`}</div>`);
  }
  const ds = f["gdpr.dpia_status"];
  if (["pending_controller_decision", "decided_required", "decided_not_required"].includes(ds) && !st.system.fasttrack?.covered?.includes("GDPR-ART35")) {
    const d = dec.dpia_screening;
    out.push(html`<div class="card card-pad dpia-card ${ds === "pending_controller_decision" ? "todo" : ""}"><div>
      <div class="row"><span class="chip area-gdpr">GDPR art. 35(1)</span><h3>Den dataansvarliges DPIA-beslutning</h3><span class="pill ${ds === "pending_controller_decision" ? "pill-warn" : "pill-ok"}">${DPIA_ST[ds]}</span></div>
      <p class="small" style="margin-top:6px">${ds === "pending_controller_decision"
        ? html`Screeningen: <b>${ASSESSMENT[f["gdpr.dpia_assessment"]]}</b>. Den dataansvarlige afgør efter DPO'ens rådgivning, om behandlingen sandsynligvis indebærer høj risiko.`
        : html`${d.decided_by}, ${d.decided_at.slice(0, 10)}: ${d.rationale}`}</p></div>
      ${st.system.archived ? "" : html`<button class="btn ${ds === "pending_controller_decision" ? "btn-primary" : ""}" data-action="decide" data-kind="dpia_screening">${ds === "pending_controller_decision" ? "Træf beslutning" : "Ny beslutning"}</button>`}</div>`);
  }
  return out;
}

async function decide(kind) {
  const f = S.state.classification.facts;
  const a63 = kind === "art6_3", t111 = kind === "art111_2", g49 = kind === "gdpr_art49";
  const opts = a63 ? [["approved", "Godkend undtagelsen (art. 6(4)-vurderingen er dokumenteret)"], ["rejected", "Afvis – systemet er højrisiko"]]
    : g49 ? [["approved", "Godkend – lejlighedsvis overførsel efter art. 49"], ["rejected", "Afvis – overførslen må ikke ske"]]
    : t111 ? [["confirmed", "Bekræft – systemet er taget i brug før 2.12.2027, og designet ændres ikke væsentligt"], ["rejected", "Afvis – højrisikokravene gælder"]]
    : [["dpia_required", "Der skal udføres en DPIA"], ["no_high_risk", "Behandlingen indebærer sandsynligvis ikke høj risiko"]];
  // Formodning om DPIA (WP248: to eller flere kriterier): fravalg kræver begrundelse pr. kriterium (specs/013 FR-5)
  const presumed = kind === "dpia_screening" && f["gdpr.dpia_assessment"] === "presumed_required";
  const crit = presumed ? (await api(`/api/systems/${S.sid}/dpia`)).screening.criteria.filter((c) => c.met) : [];
  const root = $("#modal-root");
  root.innerHTML = html`<div class="modal-bg"><div class="modal" role="dialog" aria-modal="true" aria-labelledby="m-t">
    <div class="mb"><h2 id="m-t">${a63 ? "Beslutning om art. 6(3)-undtagelsen" : g49 ? "Beslutning om overførsel efter art. 49" : t111 ? "Beslutning om overgangsreglen (art. 111(2))" : "Den dataansvarliges DPIA-beslutning"}</h2>
      <p class="small muted">${a63 ? "Beslutningen bindes til de svar, den bygger på. Ændres de, bortfalder den, og systemet behandles igen som højrisiko."
        : g49 ? "Beslutningen bindes til placering, leverandør, formål og følsomme oplysninger. Ændres de, bortfalder den. Undtagelserne i art. 49 kan kun bruges lejlighedsvis (EDPB-retningslinjer 2/2018)."
        : t111 ? html`Ibrugtagning: <b>${f["ai_act.art111_2_basis"]?.placed_on_market_date}</b>. Beslutningen bindes til datoen og svaret om designændringer og bortfalder, hvis de ændres. Test under virkelige forhold er ikke ibrugtagning (art. 3(57)).`
        : html`Screeningen: <b>${ASSESSMENT[f["gdpr.dpia_assessment"]]}</b>. Beslutningen bindes til screeningen og bortfalder, hvis den ændres. DPO'ens rådgivning skal registreres (art. 35(2)).`}</p>
      ${opts.map(([v, l], i) => html`<label class="row small" style="margin-top:6px"><input type="radio" name="m-out" value="${v}" ${i === 0 ? raw("checked") : ""}> ${l}</label>`)}
      <label class="m-label" for="m-rat">Begrundelse</label><textarea id="m-rat" rows="3"></textarea>
      ${presumed ? html`<div id="m-crit" hidden>
          <div class="banner banner-warn small" style="margin-top:10px">Screeningen formoder, at en DPIA er påkrævet (EDPB WP248: to eller flere kriterier). Fraviger du formodningen, skal du for hvert opfyldt kriterium begrunde, hvorfor det ikke medfører høj risiko.</div>
          ${crit.map((c) => html`<label class="m-label" for="m-crit-${c.id}">${c.title} <span class="ref">${c.reference}</span></label><textarea id="m-crit-${c.id}" data-crit="${c.id}" rows="2"></textarea>`)}
        </div>` : ""}
      ${a63 ? html`<label class="m-label" for="m-ref">Registrering i EU-databasen (art. 49(2))${f["ai_act.is_provider"] ? " – kan tilføjes senere; indtil da står et åbent punkt" : ""}</label><input id="m-ref" class="text">`
        : t111 || g49 ? ""
        : html`<label class="m-label" for="m-dpo-name">DPO'en, der har rådgivet</label>${dpoInput("", 'id="m-dpo-name"')}
          <label class="m-label" for="m-dpo">DPO'ens rådgivning</label><textarea id="m-dpo" rows="3"></textarea>`}
      <div class="m-err" role="alert"></div></div>
    <div class="mf"><button class="btn" data-m="no">Annullér</button><button class="btn btn-primary" data-m="yes">Registrér beslutning</button></div></div></div>`.s;
  const close = () => { root.innerHTML = ""; };
  root.querySelector('[data-m="no"]').onclick = close;
  const critBox = root.querySelector("#m-crit");
  if (critBox) root.querySelectorAll('input[name="m-out"]').forEach((r) => {
    r.onchange = () => { critBox.hidden = root.querySelector('input[name="m-out"]:checked').value !== "no_high_risk"; };
  });
  root.querySelector('[data-m="yes"]').onclick = async () => {
    const body = { outcome: root.querySelector('input[name="m-out"]:checked').value, rationale: $("#m-rat").value.trim(),
      reference: $("#m-ref")?.value.trim() || "", dpo_advice: $("#m-dpo")?.value.trim() || "",
      dpo_name: $("#m-dpo-name")?.value.trim() || "",
      criteria_rationale: Object.fromEntries([...root.querySelectorAll("[data-crit]")].map((x) => [x.dataset.crit, x.value.trim()])) };
    try {
      S.state = await api(`/api/systems/${S.sid}/decisions/${kind}`, { method: "POST", body });
      close(); toast("Beslutningen er registreret"); viewAssessment();
    } catch (e) { const m = root.querySelector(".m-err"); m.textContent = e.message; m.scrollIntoView({ block: "nearest" }); }
  };
  $("#m-rat").focus();
}

async function viewDpia() {
  S.dpia = await api(`/api/systems/${S.sid}/dpia`);
  renderDpia();
}

function scoreChip(l, s, th) {
  const n = l && s ? l * s : null;
  return html`<span class="score ${n == null ? "" : n >= th ? "hi" : n >= 5 ? "mid" : "lo"}" title="Sandsynlighed × konsekvens">${n == null ? "–" : n}</span>`;
}
function levelSelect(i, key, v, ro, allowEmpty = false) {
  const lbl = key.endsWith("likelihood") ? "Sandsynlighed" : "Konsekvens";
  return html`<label class="lv"><span>${lbl}</span><select data-dpia-risk="${i}" data-k="${key}" ${ro ? raw("disabled") : ""}>
    ${allowEmpty ? html`<option value="" ${v == null ? raw("selected") : ""}>–</option>` : ""}
    ${[1, 2, 3, 4].map((x) => html`<option value="${x}" ${v === x ? raw("selected") : ""}>${x} · ${LEVEL[x]}</option>`)}</select></label>`;
}

function renderDpia() {
  const st = S.state, D = S.dpia, d = D.dpia, sc = D.screening;
  const ro = !d || d.status === "approved" || D.archived;
  const tpl = D.template;
  const steps = ["draft", "dpo_review", "approved"];
  const label = (t) => t === "dpo_review" ? "Send til DPO-vurdering" : t === "approved" ? "Godkend DPIA" : d.status === "approved" ? "Genåbn DPIA" : "Tilbage til udkast";
  const forward = d ? Object.keys(D.next).filter((t) => t !== "draft") : [];
  const blockers = forward.flatMap((t) => D.next[t]);
  const section = (s) => html`
    <section class="card card-pad dpia-sec">
      <div class="row"><h3>${s.title}${s.required ? html`<span class="req" title="Påkrævet"> *</span>` : ""}</h3><span class="spacer"></span><span class="ref">${s.reference}</span></div>
      <p class="small muted" style="margin:4px 0 10px">${s.guidance}</p>
      <textarea class="text" rows="7" data-dpia-section="${s.id}" ${ro ? raw("disabled") : ""} aria-label="${s.title}">${d.sections[s.id] || ""}</textarea>
    </section>`;

  main().innerHTML = systemShell("dpia", html`
    <div class="row" style="margin-bottom:12px"><a class="linkbtn small" href="#/system/${st.system.id}/vurdering">← Tilbage til vurdering</a></div>
    ${d?.needs_review ? html`<div class="banner banner-warn">Svarene eller screeningen er ændret, siden DPIA'en blev godkendt (${d.approved_at?.slice(0, 10)}). Genåbn, gennemgå og godkend den igen (GDPR art. 35(11)).</div>` : ""}
    <div class="card card-pad dpia-head">
      <div class="row">
        <div><h2>Konsekvensanalyse (DPIA)</h2><div class="tiny muted">GDPR art. 35 ${d ? html`· <span class="mono">${d.id}</span>` : ""}</div></div>
        <span class="spacer"></span>
        ${d ? html`<button class="btn" data-action="dpia-download">⬇ Download (Markdown)</button>` : ""}
        ${d && !D.archived ? Object.keys(D.next).map((t) => html`<button class="btn ${t === "draft" ? "" : "btn-primary"}" data-action="dpia-status" data-v="${t}" ${D.next[t].length ? raw("disabled") : ""}>${label(t)}</button>`) : ""}
      </div>
      ${d ? html`<div class="row" style="margin-top:12px"><span class="tiny muted">Arbejdsgang</span>${gq("dpia/status-og-godkendelse", "DPIA'ens status og godkendelse")}</div><ol class="dpia-steps">${steps.map((s, i) => html`<li class="${s === d.status ? "cur" : steps.indexOf(d.status) > i ? "done" : ""}"><span>${i + 1}</span>${DPIA_STATUS[s]}</li>`)}</ol>` : ""}
      ${d?.approved_at ? html`<p class="small">Godkendt ${fmtTime(d.approved_at)} af <b>${d.approved_by}</b> · revurderes senest <b>${d.review_due}</b> (art. 35(11)). GDPR-ART35 er sat til implementeret.</p>` : ""}
      ${blockers.length && !D.archived ? html`<div class="banner banner-warn" style="margin:12px 0 0;display:block"><b>Mangler før næste trin:</b>
        <ul class="rules" style="margin-top:6px">${blockers.map((b) => html`<li>${b}</li>`)}</ul></div>` : ""}
      ${D.prior_consultation_required ? html`<div class="banner banner-bad" style="margin:12px 0 0">Høj restrisiko: Datatilsynet skal høres, før behandlingen påbegyndes (art. 36).</div>` : ""}
      ${D.fria_required ? html`<p class="small muted" style="margin-top:10px">Systemet kræver også en FRIA (AI Act art. 27) – den kan udarbejdes sammen med denne DPIA (art. 27(4)).</p>` : ""}
    </div>

    <section class="card card-pad" style="margin-top:12px">
      <div class="row"><h3>Screening – er en DPIA påkrævet? ${gq("dpia/screeningen", "Kriterierne i screeningen")}</h3><span class="spacer"></span><span class="ref">Art. 35(1) og (3); EDPB WP248 rev.01</span></div>
      ${!sc.personal_data ? html`<p class="muted" style="margin-top:8px">Systemet behandler ikke personoplysninger – en DPIA er ikke relevant.</p>` : html`
      <div class="dpia-verdict ${sc.required ? "req" : "ok"}">
        <b>${ASSESSMENT[sc.assessment] || (sc.required ? "DPIA er påkrævet" : "DPIA er ikke påkrævet")}</b>
        <span>${sc.met.length} af 9 kriterier opfyldt (tærskel ${sc.threshold})${sc.mandatory_basis.length ? " · art. 35(3): " + sc.mandatory.filter((m) => m.met).map((m) => `${m.title} (${m.reference})`).join("; ") : ""}${sc.national_basis.length ? " · Datatilsynets liste: " + sc.national_list.filter((x) => x.met).map((x) => `pkt. ${x.item}`).join(", ") : ""}${sc.policy_basis.length ? " · intern politik: " + sc.policy.filter((x) => x.met).map((x) => x.title).join("; ") : ""}${sc.assessment === "required" ? "" : ". Den dataansvarlige træffer og dokumenterer beslutningen efter DPO'ens rådgivning (GDPR-DPIA-SCREEN)."}</span>
        ${sc.decisive_unknown.length ? html`<span class="small">Ubesvarede afgørende spørgsmål: ${sc.decisive_unknown.join(", ")}</span>` : ""}
      </div>
      ${D.screening_changed ? html`<div class="banner banner-warn" style="margin:10px 0 0">Screeningen er ændret, siden DPIA'en blev oprettet – gennemgå beskrivelse og risici.</div>` : ""}
      <ul class="dpia-crit">${sc.criteria.map((c) => html`<li class="${c.met ? "met" : ""}"><span class="ck" aria-label="${c.met ? "Opfyldt" : "Ikke opfyldt"}">${c.met ? "✓" : "–"}</span>
        <div><b>${c.title}</b><div class="tiny muted">${c.description}</div><div class="ref">${c.reference}</div></div></li>`)}</ul>`}
    </section>

    ${!d ? (sc.personal_data && !D.archived ? html`
      <div class="card card-pad dpia-cta">
        <div><h3>${sc.required ? "Opret DPIA" : "Opret frivillig DPIA"}</h3>
          <p class="small muted">Udkastet udfyldes med beskrivelse, formål, datastrømme, tilsyn og overvågning fra registreringen, og der foreslås risici ud fra screeningen. Indholdet følger art. 35(7): beskrivelse, nødvendighed og proportionalitet, risikovurdering og foranstaltninger – plus DPO'ens rådgivning (35(2)).</p></div>
        <button class="btn btn-primary" data-action="dpia-create">Opret DPIA</button>
      </div>` : "") : html`
      ${tpl.slice(0, 3).map(section)}
      <section class="card card-pad dpia-sec">
        <div class="row"><h3>4. Risikovurdering<span class="req"> *</span></h3><span class="spacer"></span><span class="ref">Art. 35(7)(c)</span></div>
        <p class="small muted" style="margin:4px 0 10px">Risici for de registreredes rettigheder og frihedsrettigheder. Foreslåede risici er ikke vurderet – angiv sandsynlighed og konsekvens for hver. Score = sandsynlighed × konsekvens (1-16); en score på ${D.high_threshold} eller derover efter foranstaltninger giver en advarsel. Om restrisikoen er høj (art. 36), afgør den dataansvarlige nedenfor.</p>
        ${d.risks.map((r, i) => html`
          <div class="risk">
            <div class="row"><input class="text rtitle" value="${r.title}" data-dpia-risk="${i}" data-k="title" ${ro ? raw("disabled") : ""} aria-label="Risiko">
              ${ro ? "" : html`<button class="linkbtn tiny" data-action="dpia-risk-del" data-i="${i}">Fjern</button>`}</div>
            <textarea class="text" rows="2" data-dpia-risk="${i}" data-k="description" ${ro ? raw("disabled") : ""} aria-label="Beskrivelse">${r.description}</textarea>
            <div class="rgrid">
              <div><div class="tiny muted"><b>Før</b> foranstaltninger${r.proposed && r.typical_likelihood ? html` · typisk ${r.typical_likelihood} × ${r.typical_severity}` : ""}</div><div class="row lvrow">${levelSelect(i, "likelihood", r.likelihood, ro, true)}${levelSelect(i, "severity", r.severity, ro, true)}${scoreChip(r.likelihood, r.severity, D.high_threshold)}</div></div>
              <div><div class="tiny muted"><b>Efter</b> foranstaltninger (restrisiko)</div><div class="row lvrow">${levelSelect(i, "residual_likelihood", r.residual_likelihood, ro, true)}${levelSelect(i, "residual_severity", r.residual_severity, ro, true)}${scoreChip(r.residual_likelihood, r.residual_severity, D.high_threshold)}</div></div>
            </div>
            <div class="tiny muted" style="margin-top:8px">Foranstaltninger</div>
            <textarea class="text" rows="2" data-dpia-risk="${i}" data-k="measures" ${ro ? raw("disabled") : ""} aria-label="Foranstaltninger">${r.measures}</textarea>
          </div>`)}
        ${ro ? "" : html`<button class="btn btn-sm" data-action="dpia-risk-add">+ Tilføj risiko</button>`}
      </section>
      ${tpl.slice(3).map(section)}
      <section class="card card-pad dpia-sec">
        <div class="row"><h3>7. DPO'ens rådgivning<span class="req"> *</span></h3><span class="spacer"></span><span class="ref">Art. 35(2)</span></div>
        <p class="small muted" style="margin:4px 0 10px">Databeskyttelsesrådgiveren skal rådføres. Notér rådgivningen og om den er fulgt.</p>
        ${dpoInput(d.dpo_name, `data-dpia-field="dpo_name" aria-label="DPO" ${ro ? "disabled" : ""}`)}
        <textarea class="text" rows="4" style="margin-top:8px" data-dpia-field="dpo_advice" ${ro ? raw("disabled") : ""} aria-label="DPO-rådgivning">${d.dpo_advice}</textarea>
        <label class="m-label" for="rhr">Den dataansvarliges vurdering af restrisikoen (art. 36(1))</label>
        <select id="rhr" class="text" data-dpia-field="residual_high_risk" ${ro ? raw("disabled") : ""}>
          <option value="" ${d.residual_high_risk == null ? raw("selected") : ""}>– ikke vurderet</option>
          <option value="false" ${d.residual_high_risk === false ? raw("selected") : ""}>Restrisikoen er ikke høj</option>
          <option value="true" ${d.residual_high_risk === true ? raw("selected") : ""}>Restrisikoen er høj – Datatilsynet skal høres</option></select>
        <textarea class="text" rows="2" style="margin-top:8px" placeholder="Begrundelse" data-dpia-field="residual_rationale" ${ro ? raw("disabled") : ""} aria-label="Begrundelse for vurderingen af restrisikoen">${d.residual_rationale || ""}</textarea>
        ${D.score_warnings?.length ? html`<div class="banner banner-warn" style="margin:8px 0 0;display:block">${D.score_warnings.map((w) => html`<div>${w}</div>`)}</div>` : ""}
        ${D.prior_consultation_required || d.prior_consultation ? html`
          <label class="m-label" for="pc">Forudgående høring af Datatilsynet (art. 36) – reference/j.nr.</label>
          <input id="pc" class="text" value="${d.prior_consultation}" data-dpia-field="prior_consultation" ${ro ? raw("disabled") : ""}>` : ""}
      </section>`}
  `).s;
}

let dpiaQueue = Promise.resolve();
function patchDpia(body) {
  dpiaQueue = dpiaQueue.then(async () => {
    const a = document.activeElement;
    const key = a && ["dpiaSection", "dpiaField", "dpiaRisk"].find((k) => a.dataset?.[k] !== undefined);
    const sel = key ? `[data-${key.replace(/[A-Z]/g, (m) => "-" + m.toLowerCase())}="${a.dataset[key]}"]${a.dataset.k ? `[data-k="${a.dataset.k}"]` : ""}` : null;
    try { S.dpia = await api(`/api/systems/${S.sid}/dpia`, { method: "PATCH", body }); }
    catch (e) { toast(e.message, true); }
    renderDpia();
    if (sel) $(sel)?.focus();
  });
  return dpiaQueue;
}

async function dpiaStatus(target) {
  const d = S.dpia.dpia;
  let note = "";
  if (target === "approved") {
    const ok = await confirmModal({ title: "Godkend DPIA?", ok: "Godkend",
      body: html`<p>DPIA'en låses, GDPR-ART35 sættes til implementeret, og der fastsættes en revurderingsdato (art. 35(11)).
        ${S.dpia.prior_consultation_required ? html`<br><b>Restrisikoen er høj – behandlingen må først påbegyndes efter høring af Datatilsynet.</b>` : ""}</p>` });
    if (!ok) return;
  } else if (target === "draft" && d.status === "approved") {
    note = await confirmModal({ title: "Genåbn DPIA?", ok: "Genåbn", body: html`<p>Godkendelsen bortfalder, og DPIA'en skal godkendes igen.</p>`,
      input: { label: "Hvorfor genåbnes DPIA'en?", placeholder: "Fx væsentlig ændring af modellen eller datagrundlaget", required: "Angiv en begrundelse" } });
    if (!note) return;
  }
  try {
    S.dpia = await api(`/api/systems/${S.sid}/dpia/status`, { method: "POST", body: { status: target, note } });
    S.state = await api(`/api/systems/${S.sid}`);
    toast(`DPIA: ${DPIA_STATUS[target]}`);
  } catch (e) { toast(e.message, true); }
  renderDpia();
}

// ------------------------------------------------------------------ dokumenter (specs/007-dokumenter)
const DOC_STATUS = { draft: "Udkast", review: "Til gennemgang", approved: "Godkendt" };

function docsCard(st) {
  const docs = (st.documents || []).filter((d) => d.type !== "dpia");
  if (!docs.length) return "";
  const prelim = st.next_step === "registrering";   // udløst af antagelser, til registreringen er færdig
  const todo = docs.filter((d) => d.triggered && !d.covered && d.artefact?.status !== "approved").length;
  return html`
    <section class="card card-pad docs-card">
      <div class="row"><h3>Dokumenter, der skal udarbejdes ${gq("dokumenter/dokumenttyper", "Hvilke dokumenter udløses hvornår")}</h3><span class="spacer"></span>
        <span class="small muted">${prelim ? "Foreløbig liste" : todo ? `${todo} af ${docs.length} mangler` : "Intet mangler"}</span></div>
      <p class="small muted" style="margin:4px 0 10px">${prelim ? html`Listen er foreløbig: nogle dokumenter er udløst af antagelser, fordi svar mangler. Den bliver endelig, når <a href="#/system/${st.system.id}/registrering">registreringen</a> er færdig.`
        : html`Udløst af klassifikationen og forudfyldt fra registreringen${st.system.dpia ? " og DPIA'en" : ""}.`}</p>
      <ul class="docs">${docs.map((d) => {
        const a = d.artefact;
        return html`<li class="${d.triggered ? "" : "stale"}">
          <div class="dm"><div class="row"><b>${d.short}</b><span class="ref">${d.reference}</span>
            ${d.format === "register" ? html`<span class="chip">Registerlinje</span>` : ""}</div>
            <div class="tiny muted">${!a && d.covered ? coveredText(d.covered) : d.triggered ? d.trigger_text : "Udløses ikke længere af klassifikationen"}${a?.review_due ? ` · revurderes senest ${a.review_due}` : ""}</div></div>
          ${a ? html`<span class="pill doc-${a.status}">${a.label}</span>${a.needs_review ? html`<span class="pill pill-warn">Skal genbekræftes</span>` : ""}` : d.covered ? coveredPill(d.covered) : prelim ? html`<span class="pill pill-assumed">Foreløbig</span>` : html`<span class="pill pill-bad">Ikke oprettet</span>`}
          ${!a && d.covered ? "" : html`<a class="btn btn-sm ${!a && !prelim ? "btn-primary" : ""}" href="#/system/${st.system.id}/dok/${d.type}">${a ? "Åbn" : "Opret"}</a>`}
        </li>`;
      })}</ul>
    </section>`;
}

async function viewDoc(type) {
  S.docType = type;
  S.doc = await api(`/api/systems/${S.sid}/documents/${type}`);
  renderDoc();
}

function renderDoc() {
  const st = S.state, D = S.doc, a = D.artefact, T = D.type;
  const ro = !a || a.status === "approved" || D.archived;
  const reg = T.format === "register";
  const forward = a ? Object.keys(D.next).filter((t) => t !== "draft") : [];
  const blockers = forward.flatMap((t) => D.next[t]);
  const label = (t) => t === "review" ? `Send til gennemgang (${D.review_role})` : t === "approved" ? (reg ? `Markér: ${D.statuses.approved.toLowerCase()}` : `Godkend ${T.short}`)
    : a.status === "approved" ? "Genåbn" : "Tilbage til udkast";
  const reqMark = (s) => s.required === "approve" ? html`<span class="req" title="Påkrævet ved godkendelse"> * (ved godkendelse)</span>` : s.required ? html`<span class="req" title="Påkrævet"> *</span>` : "";
  const field = (s) => {
    const cur = a ? (a.sections[s.id] || "") : "";
    const sug = s.suggestion || "";
    const offer = a && !ro && sug && sug.trim() !== cur.trim();
    const input = s.kind === "line"
      ? html`<input class="text" value="${cur}" data-doc-section="${s.id}" ${ro ? raw("disabled") : ""} aria-label="${s.title}">`
      : html`<textarea class="text" rows="${Math.min(14, Math.max(4, cur.split("\n").length + 1))}" data-doc-section="${s.id}" ${ro ? raw("disabled") : ""} aria-label="${s.title}">${cur}</textarea>`;
    return html`
      <div class="doc-field">
        <div class="row"><b>${s.title}</b>${reqMark(s)}${DOC_GUIDE[T.id]?.[s.id] ? gq(DOC_GUIDE[T.id][s.id], s.title) : ""}<span class="spacer"></span><span class="ref">${s.reference || ""}</span></div>
        ${s.guidance ? html`<p class="tiny muted" style="margin:2px 0 6px">${s.guidance}</p>` : ""}
        ${input}
        ${offer ? html`<details class="sug"><summary>Forslag fra registreringen${st.system.dpia ? "/DPIA" : ""} afviger – vis</summary>
          <pre>${sug}</pre><button class="btn btn-sm" data-action="doc-use" data-s="${s.id}">Brug forslag</button></details>` : ""}
      </div>`;
  };

  main().innerHTML = systemShell("dok", html`
    <div class="row" style="margin-bottom:12px"><a class="linkbtn small" href="#/system/${st.system.id}/vurdering">← Tilbage til vurdering</a></div>
    ${a?.needs_review ? html`<div class="banner banner-warn">Svarene eller vurderingen er ændret, siden ${T.short} blev godkendt (${a.approved_at?.slice(0, 10)}). Genåbn, gennemgå og godkend dokumentet igen.</div>` : ""}
    <div class="card card-pad dpia-head">
      <div class="row">
        <div><h2>${T.title}</h2><div class="tiny muted">${T.reference} ${a ? html`· <span class="mono">${a.id}</span>` : ""}</div></div>
        <span class="spacer"></span>
        ${a && reg ? html`<button class="btn" data-action="doc-copy" title="Tabulatorsepareret – indsæt direkte i Excel">⧉ Kopiér linje</button>
          <button class="btn" data-action="doc-copy" data-h="1">⧉ Kopiér med overskrifter</button>
          <button class="btn" data-action="doc-csv">⬇ CSV</button>` : ""}
        ${a ? html`<button class="btn" data-action="doc-md">⬇ Markdown</button>` : ""}
        ${a && !D.archived ? Object.keys(D.next).map((t) => html`<button class="btn ${t === "draft" ? "" : "btn-primary"}" data-action="doc-status" data-v="${t}" ${D.next[t].length ? raw("disabled") : ""}>${label(t)}</button>`) : ""}
      </div>
      ${a ? html`<div class="row" style="margin-top:12px"><span class="tiny muted">Arbejdsgang</span>${gq("dokumenter/arbejdsgang", "Udkast, gennemgang og godkendelse")}</div><ol class="dpia-steps">${D.steps.map((s, i) => html`<li class="${s === a.status ? "cur" : D.steps.indexOf(a.status) > i ? "done" : ""}"><span>${i + 1}</span>${D.statuses[s]}</li>`)}</ol>` : ""}
      ${a?.approved_at ? html`<p class="small">${D.statuses.approved} ${fmtTime(a.approved_at)} af <b>${a.approved_by}</b> · revurderes senest <b>${a.review_due}</b>${T.satisfies?.length ? ` · opfylder ${T.satisfies.join(", ")}` : ""}.</p>` : ""}
      ${!D.triggered ? html`<div class="banner banner-warn" style="margin:12px 0 0">Dokumentet udløses ikke længere af systemets klassifikation. Det bevares som dokumentation.</div>` : ""}
      ${blockers.length && !D.archived ? html`<div class="banner banner-warn" style="margin:12px 0 0;display:block"><b>Mangler før næste trin:</b>
        <ul class="rules" style="margin-top:6px">${blockers.map((b) => html`<li>${b}</li>`)}</ul></div>` : ""}
      <p class="small muted" style="margin-top:10px">${T.description}</p>
      ${reg && a ? html`<p class="small" style="margin-top:6px">Hele inventaret: <button class="linkbtn" data-action="doc-csv-all">⬇ alle ${T.short}-linjer som CSV</button>
        ${gq(T.id === "dora_roi" ? "dokumenter/dora-informationsregistret" : "dokumenter/fortegnelsen-over-behandlinger-art-30", "Sådan overføres linjen til registret")}</p>` : ""}
    </div>
    ${!a ? (D.archived ? "" : html`
      <div class="card card-pad dpia-cta">
        <div><h3>Opret ${T.short}</h3>
          <p class="small muted">${D.triggered ? `Udløses: ${T.trigger_text}.` : "Udløses ikke for dette system."} Udkastet forudfyldes fra registreringen${st.system.dpia ? " og DPIA'en" : ""} – ${D.sections.filter((s) => s.suggestion).length} af ${D.sections.length} felter.</p></div>
        <button class="btn btn-primary" data-action="doc-create" ${D.triggered ? "" : raw("disabled")}>Opret ${T.short}</button>
      </div>`) : html`
      <section class="card card-pad dpia-sec ${reg ? "reg-grid" : ""}">${D.sections.map(field)}</section>
      ${T.outcome ? html`<section class="card card-pad dpia-sec">
        <div class="row"><h3>${T.outcome.label}</h3><span class="req" title="Påkrævet ved godkendelse"> * (ved godkendelse)</span></div>
        <select class="text" data-doc-field="outcome" ${ro ? raw("disabled") : ""} aria-label="${T.outcome.label}">
          <option value="">Vælg …</option>
          ${Object.entries(T.outcome.options).map(([k, o]) => html`<option value="${k}" ${a.outcome === k ? raw("selected") : ""}>${o.label}</option>`)}
        </select>
        ${a.outcome && T.outcome.options[a.outcome] && !T.outcome.options[a.outcome].satisfies
          ? html`<div class="banner banner-warn" style="margin:10px 0 0">${T.outcome.options[a.outcome].issue}</div>` : ""}
      </section>` : ""}
      ${D.review_role ? html`<section class="card card-pad dpia-sec">
        <div class="row"><h3>Gennemgang</h3><span class="spacer"></span><span class="ref">${D.review_role}</span></div>
        <input class="text" placeholder="Gennemgået af (navn)" value="${a.reviewer}" data-doc-field="reviewer" ${ro ? raw("disabled") : ""} aria-label="Gennemgået af">
        <textarea class="text" rows="3" style="margin-top:8px" placeholder="Bemærkninger og konklusion" data-doc-field="review_note" ${ro ? raw("disabled") : ""} aria-label="Bemærkninger">${a.review_note}</textarea>
      </section>` : ""}`}
  `).s;
}

let docQueue = Promise.resolve();
function patchDoc(body) {
  docQueue = docQueue.then(async () => {
    const el = document.activeElement;
    const sel = el?.dataset?.docSection ? `[data-doc-section="${el.dataset.docSection}"]` : el?.dataset?.docField ? `[data-doc-field="${el.dataset.docField}"]` : null;
    try { S.doc = await api(`/api/systems/${S.sid}/documents/${S.docType}`, { method: "PATCH", body }); }
    catch (e) { toast(e.message, true); }
    renderDoc();
    if (sel) $(sel)?.focus();
  });
  return docQueue;
}

async function docStatus(target) {
  const D = S.doc, a = D.artefact, T = D.type;
  let note = "";
  if (target === "approved") {
    const ok = await confirmModal({ title: `${D.statuses.approved}?`, ok: "Bekræft",
      body: html`<p>${T.short} låses, og der fastsættes en revurderingsdato.${T.satisfies?.length ? ` ${T.satisfies.join(", ")} sættes til implementeret, når alle dokumenter for kravet er godkendt.` : ""}</p>` });
    if (!ok) return;
  } else if (target === "draft" && a.status === "approved") {
    note = await confirmModal({ title: `Genåbn ${T.short}?`, ok: "Genåbn", body: html`<p>Godkendelsen bortfalder, og dokumentet skal godkendes igen.</p>`,
      input: { label: "Hvorfor genåbnes dokumentet?", placeholder: "Fx ændret leverandør eller anvendelse", required: "Angiv en begrundelse" } });
    if (!note) return;
  }
  try {
    S.doc = await api(`/api/systems/${S.sid}/documents/${S.docType}/status`, { method: "POST", body: { status: target, note } });
    S.state = await api(`/api/systems/${S.sid}`);
    toast(`${T.short}: ${D.statuses[target]}`);
  } catch (e) { toast(e.message, true); }
  renderDoc();
}

function saveFile(content, name, type) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const link = Object.assign(document.createElement("a"), { href: url, download: name });
  document.body.append(link); link.click(); link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function copyText(text) {
  try { await navigator.clipboard.writeText(text); return true; }
  catch {
    const ta = Object.assign(document.createElement("textarea"), { value: text });
    document.body.append(ta); ta.select();
    const ok = document.execCommand("copy"); ta.remove();
    return ok;
  }
}

async function archiveSystem() {
  const st = S.state;
  const refs = Object.entries(st.system.external_refs || {});
  const reason = await confirmModal({
    title: `Slet/arkivér „${st.system.name}“?`,
    danger: true,
    ok: "Arkivér",
    body: html`<p>Systemet fjernes fra inventaret, nøgletal og krav og bliver skrivebeskyttet.
        Svar, klassifikation og revisionsspor <b>bevares</b> (revisionssporet må aldrig slettes), og systemet kan gendannes.</p>
      ${refs.length ? html`<div class="banner banner-warn" style="margin:12px 0 0">
        <span>Systemet er synkroniseret til ${refs.map(([t]) => S.meta.targets[t]?.label || t).join(", ")}.
          Posterne dér lukkes ikke automatisk – luk eller markér dem som udfaset i hvert system.</span></div>` : ""}`,
    input: { label: "Begrundelse (registreres i revisionssporet)", placeholder: "Fx oprettet ved en fejl, dublet, projekt stoppet…", required: "Angiv en begrundelse" },
  });
  if (!reason) return;
  try {
    await api(`/api/systems/${S.sid}/archive`, { method: "POST", body: { confirm: true, reason } });
    toast(`${st.system.name} er arkiveret`);
    S.state = null;
    location.hash = "#/";
  } catch (e) { toast(e.message, true); }
}

async function doSync(target) {
  const d = S.integ.targets[target];
  const n = d.fields.length + (d.assessments?.length || 0);
  const ok = await confirmModal({
    title: `Synkronisér til ${d.label}?`,
    body: html`<p>Der skrives <b>${n} felter${d.assessments ? " og vurderinger" : ""}</b> til ${d.label}${d.table ? html` (tabel <span class="mono">${d.table}</span>)` : ""}.</p>
      <p class="small muted" style="margin-top:8px">Handlingen registreres i revisionssporet. Fejl påvirker ikke de øvrige systemer.</p>`,
    ok: `Synkronisér`,
  });
  if (!ok) return;
  S.syncErr = { ...(S.syncErr || {}), [target]: null };
  try {
    const r = await api(`/api/systems/${S.sid}/sync/${target}`, { method: "POST", body: { confirm: true } });
    S.integ = r.integration;
    if (r.action === "failed") { S.syncErr[target] = r.message; toast(`${d.label}: synkronisering fejlede`, true); }
    else toast(`${d.label}: ${r.action === "skipped_unchanged" ? "allerede ajour" : window.AIGOV_TRANSPORT ? "synkronisering simuleret (demo – intet sendt)" : "synkroniseret"}`);
    S.state = await api(`/api/systems/${S.sid}`);
  } catch (e) { S.syncErr[target] = e.message; toast(e.message, true); }
  renderIntegration();
}

// ------------------------------------------------------------------ 5. dossier
const ACTION = {
  "system.created": "Oprettet", "answers.recorded": "Svar registreret", "answers.confirmed": "Svar bekræftet",
  "classification.recomputed": "Genklassificeret", "obligation.status": "Kravstatus ændret", "agent.session.ended": "Assistent-session afsluttet",
  "system.archived": "Arkiveret", "system.restored": "Gendannet",
  "dpia.created": "DPIA oprettet", "dpia.updated": "DPIA opdateret", "dpia.status": "DPIA-status ændret",
  "artefact.created": "Dokument oprettet", "artefact.updated": "Dokument opdateret", "artefact.status": "Dokumentstatus ændret",
  "decision.recorded": "Beslutning registreret", "approval.needs_review": "Godkendelse skal genbekræftes",
  "classification.reassessed": "Vurdering genberegnet",
};
const DECISION = { art6_3: "Art. 6(3)-undtagelse", dpia_screening: "DPIA-beslutning", art111_2: "Overgangsregel (art. 111(2))",
  approved: "godkendt", rejected: "afvist", confirmed: "bekræftet",
  dpia_required: "DPIA skal udføres", no_high_risk: "ikke sandsynligvis høj risiko" };
function actionLabel(a) {
  if (ACTION[a]) return ACTION[a];
  const m = a.match(/^sync\.(\w+?)(\.failed)?$/);
  if (m) return `${m[2] ? "Synkronisering fejlede" : "Synkroniseret"}: ${S.meta.targets[m[1]]?.label || m[1]}`;
  if (a.startsWith("agent.tool.")) return `Assistent: ${a.slice(11).replaceAll("_", " ")}`;
  return a;
}
function eventDetail(e) {
  const p = e.payload;
  if (e.action === "decision.recorded") return `${DECISION[p.kind] || p.kind}: ${DECISION[p.outcome] || p.outcome} · ${p.rationale}${p.dpo_advice ? ` · DPO${p.dpo_name ? ` (${p.dpo_name})` : ""}: ${p.dpo_advice}` : ""}${p.criteria_rationale ? ` · begrundet for ${Object.keys(p.criteria_rationale).length} kriterier` : ""}`;
  if (e.action === "approval.needs_review") return `Grundlaget er ændret siden godkendelsen: ${p.documents.map((d) => d === "dpia" ? "DPIA" : d.toUpperCase()).join(", ")}`;
  if (e.action === "classification.reassessed") return `${(p.reasons || []).join(" ")} (regelversion ${p.rule_version?.old} → ${p.rule_version?.new})`;
  if (p.artefact_id) return p.new ? `${p.artefact_id}: ${DOC_STATUS[p.old] || p.old} → ${DOC_STATUS[p.new] || p.new}${p.note ? ` · ${p.note}` : ""}${p.obligations ? ` · ${p.obligations.map((o) => o.requirement).join(", ")} implementeret` : ""}`
    : p.fields ? `${p.artefact_id}: ${p.fields.length} felt(er) ændret` : `${p.artefact_id}${p.triggered_by?.length ? ` – udløst af ${p.triggered_by.join(", ")}` : ""}`;
  if (p.dpia_id) return p.new ? `${DPIA_STATUS[p.old]} → ${DPIA_STATUS[p.new]}${p.note ? ` · ${p.note}` : ""}`
    : p.fields ? `${p.dpia_id}: ${p.fields.map((x) => DPIA_FIELD[x] || x).join(", ")}` : `${p.dpia_id} – ${p.proposed_risks?.length || 0} risici foreslået`;
  if (p.changes) return Object.entries(p.changes).map(([k, ch]) => `${qById(k)?.text || k}: ${ch.cleared ? "ryddet" : Array.isArray(ch.new) ? ch.new.join(", ") : ch.new}`).join(" · ");
  if (p.questions) return p.questions.map((q) => qById(q)?.text || q).join(", ");
  if (p.requirement) return `${p.requirement}: ${STATUS[p.old] || p.old} → ${STATUS[p.new] || p.new}`;
  if (p.reason) return p.reason;
  if (p.archived_reason !== undefined) return `Tidligere begrundelse: ${p.archived_reason}${p.note ? ` · ${p.note}` : ""}`;
  if (p.external_id) return `Ekstern id ${p.external_id}`;
  if (p.error) return p.error;
  return "";
}
async function viewDossier() {
  const audit = await api(`/api/systems/${S.sid}/audit`);
  const st = S.state;
  const rows = S.meta.sections.map((sec) => [sec, S.meta.questions.filter((q) => q.section === sec.id && st.system.answers[q.id])]);
  const show = (q, v) => q.options ? (Array.isArray(v) ? v : [v]).map((x) => q.options[x] || x).join(", ") : v === true ? "Ja" : v === false ? "Nej" : v;
  main().innerHTML = systemShell("dossier", html`
    <div class="row" style="margin-bottom:14px">
      <button class="btn" data-action="download-report">⬇ Download dossier (Markdown)</button>
      <button class="btn" data-action="print">Udskriv</button>
      <span class="spacer"></span>
      <button class="btn" data-action="verify">Verificér revisionsspor</button>
      <span id="verify-res"></span>
    </div>
    ${st.classification ? html`<p class="small muted" style="margin:-4px 0 14px"><span class="pill ${CSTATUS[st.classification.status]?.cls}">${CSTATUS[st.classification.status]?.label}</span>
      Vurderet pr. ${st.classification.as_of} · regelversion <span class="mono">${st.classification.rule_version}</span>. Dossieret dokumenterer selskabets egen vurdering – det er ikke en juridisk godkendelse.</p>` : ""}
    <div class="two">
      <div class="card">
        <div class="card-head"><h3>Svar</h3><span class="spacer"></span><span class="small muted">Version ${st.system.version} · opdateret ${fmtTime(st.system.updated_at)}</span></div>
        <table class="grid ans"><thead><tr><th>Spørgsmål</th><th>Svar</th><th>Kilde</th></tr></thead><tbody>
        ${rows.filter(([, qs]) => qs.length).map(([sec, qs]) => html`
          <tr><td colspan="3" style="background:var(--surface-2);font-weight:650">${sec.title}</td></tr>
          ${qs.map((q) => { const a = st.system.answers[q.id]; return html`<tr><td>${q.text}${st.applicable.includes(q.id) ? "" : html` <span class="pill">ikke relevant</span>`}</td>
            <td>${show(q, a.value)}</td><td class="small">${SOURCE[a.source] || a.source} ${a.confirmed ? html`<span class="pill pill-ok">✓</span>` : html`<span class="pill pill-warn">ubekræftet</span>`}</td></tr>`; })}`)}
        </tbody></table>
      </div>
      <div class="card">
        <div class="card-head"><h3>Revisionsspor</h3><span class="spacer"></span><span class="small muted">${audit.events.length} hændelser</span></div>
        <ul class="events">${audit.events.slice().reverse().map((e) => html`<li>
          <div class="row"><b>${actionLabel(e.action)}</b><span class="spacer"></span><span class="when">${fmtTime(e.ts)}</span></div>
          <div class="tiny muted">${e.actor} · version ${e.payload.version ?? "–"}</div>
          ${eventDetail(e) ? html`<div class="small" style="margin-top:3px">${eventDetail(e)}</div>` : ""}</li>`)}</ul>
      </div>
    </div>`).s;
}

// ------------------------------------------------------------------ kravbibliotek
async function viewLibrary() {
  S.sid = null;
  const data = await api("/api/requirements");
  S.lib = data;
  S.libQ = S.libQ || "";
  renderLibrary();
}
function renderLibrary() {
  const q = S.libQ.toLowerCase();
  const items = S.lib.items.filter((r) => !q || `${r.id} ${r.title} ${r.reference} ${r.summary}`.toLowerCase().includes(q));
  main().innerHTML = html`
    <div class="page-head"><div><h1>Kravbibliotek</h1>
      <p class="muted">${S.lib.items.length} krav i vidensbasen. Vedligeholdes af Compliance i <span class="mono">knowledge/regulations/</span>.
        Under hjemmel linker ↗ til den fulde retsakt på EUR-Lex.</p></div>
      <span class="spacer"></span>${guideLink("krav")}<input class="search" type="search" placeholder="Søg krav…" value="${S.libQ}" data-input="lib-q" aria-label="Søg krav"></div>
    ${AREA_ORDER.map((a) => { const list = items.filter((r) => r.area === a); return list.length ? html`
      <div class="section-title">${areaChip(a, false)}<span class="muted small">${list.length} krav</span></div>
      <div class="card" style="overflow-x:auto"><table class="grid lib stack-sm">
        <colgroup><col class="c-id"><col><col class="c-ref"><col class="c-owner"><col class="c-applies"></colgroup>
        <thead><tr><th>Id</th><th>Krav</th><th>Hjemmel</th><th>Ejes i</th><th>Gælder for</th></tr></thead><tbody>
        ${list.map((r) => html`<tr><td class="mono">${r.id}</td><td><b>${r.title}</b><div class="small muted">${r.summary}</div></td>
          <td data-label="Hjemmel"><span class="ref">${r.reference}</span>
            ${r.sources.length ? html`<div class="src-links">${r.sources.map((s) => html`<a href="${s.url}" target="_blank" rel="noopener" title="Åbn retsakten på EUR-Lex (dansk)">${s.label}<span aria-hidden="true"> ↗</span></a>`)}</div>` : ""}</td>
          <td data-label="Ejes i">${destChip(r.system_of_record)}</td>
          <td data-label="Gælder for" title="${r.applies_to} af ${S.lib.systems} aktive AI-systemer i inventaret">
            <div class="row" style="flex-wrap:nowrap">${bar(S.lib.systems ? r.applies_to / S.lib.systems : 0, false)}<span class="small ${r.applies_to ? "" : "muted"}" style="white-space:nowrap">${r.applies_to} af ${S.lib.systems}</span></div></td></tr>`)}
      </tbody></table></div>` : ""; })}`.s;
}

// ------------------------------------------------------------------ handlinger
async function newSystem() {
  const choice = await chooseRegistration();
  if (!choice) return;
  if (choice !== "full") { location.hash = `#/fasttrack/${choice}`; return; }
  const st = await api("/api/systems", { method: "POST" });
  S.sid = st.system.id;
  S.state = st;
  S.prev = null; S.errors = {}; S.chat = []; S.lookupHits = null; S.lookupErr = null;
  location.hash = `#/system/${st.system.id}/registrering/basis`;
}

// ------------------------------------------------------------------ fasttrack (specs/010-fasttrack)
const CHECK_LABEL = { yes: "Ja", no: "Nej", unknown: "Ved ikke" };
async function ftProfiles() {
  if (!S.ftProfiles) S.ftProfiles = (await api("/api/fasttrack")).profiles;
  return S.ftProfiles;
}

async function chooseRegistration() {
  const profiles = await ftProfiles();
  return new Promise((resolve) => {
    const root = $("#modal-root");
    root.innerHTML = html`<div class="modal-bg"><div class="modal modal-wide" role="dialog" aria-modal="true" aria-labelledby="m-t">
      <div class="mb"><h2 id="m-t">Registrér AI-system</h2>
        <div class="choices">
          ${profiles.map((p) => html`<button class="choice" data-m="${p.id}"><span class="pill pill-ft">Fasttrack · 3-5 min.</span>
            <b>${p.title}</b><span class="small muted">${p.summary}</span></button>`)}
          <button class="choice" data-m="full"><span class="pill">Fuld registrering · 10-20 min.</span>
            <b>Andet AI-system</b><span class="small muted">Købte systemer, egne modeller, kundevendte løsninger og alt, der indgår i beslutninger om personer.</span></button>
        </div>
        <p class="tiny muted" style="margin-top:12px">I tvivl? Start med fasttracket – passer agenten ikke, bliver du sendt videre til den fulde registrering, og dine svar gemmes.</p></div>
      <div class="mf"><button class="btn" data-m="">Annullér</button></div></div></div>`.s;
    const done = (v) => { root.innerHTML = ""; document.removeEventListener("keydown", onKey); resolve(v); };
    const onKey = (e) => { if (e.key === "Escape") done(null); };
    document.addEventListener("keydown", onKey);
    $$("[data-m]", root).forEach((b) => { b.onclick = () => done(b.dataset.m || null); });
    root.querySelector(".modal-bg").onclick = (e) => { if (e.target.classList.contains("modal-bg")) done(null); };
    root.querySelector(".choice").focus();
  });
}

function fmtAnswer(qid, v) {
  const q = qById(qid);
  if (typeof v === "boolean") return v ? "Ja" : "Nej";
  if (Array.isArray(v)) return v.map((x) => q?.options?.[x] ?? x).join(", ");
  return q?.options?.[v] ?? v;
}

async function viewFastTrack(profileId, recheckState = null) {
  S.sid = recheckState ? S.sid : null;
  const p = (await ftProfiles()).find((x) => x.id === profileId);
  if (!p) { location.hash = "#/"; return; }
  S.ft = { profile: p, recheck: recheckState, error: null, values: {} };
  renderFastTrack();
  window.scrollTo(0, 0);
}

function renderFastTrack() {
  const { profile: p, recheck, error, values } = S.ft;
  const prev = { ...(recheck?.system.fasttrack?.checks || {}), ...(values.checks || {}) };
  const val = (qid) => values[qid] ?? "";
  const field = (qid) => {
    const q = qById(qid);
    const id = `ft-${qid}`;
    const label = html`<label class="ft-label" for="${id}">${q.text}${q.required ? "" : html` <span class="muted small">(valgfrit)</span>`}</label>`;
    const hint = q.help ? html`<div class="small muted ft-hint">${q.help}</div>` : "";
    if (q.type === "choice") return html`<div class="ft-field">${label}<select class="text" id="${id}" name="${qid}"><option value="">Vælg…</option>
      ${Object.entries(q.options).map(([k, l]) => html`<option value="${k}" ${val(qid) === k ? raw("selected") : ""}>${l}</option>`)}</select>${hint}</div>`;
    if (q.type === "longtext") return html`<div class="ft-field">${label}<textarea class="text" id="${id}" name="${qid}" rows="3">${val(qid)}</textarea>${hint}</div>`;
    return html`<div class="ft-field">${label}<input class="text" id="${id}" name="${qid}" autocomplete="off" value="${val(qid)}">${hint}</div>`;
  };
  const body = html`
    <form data-form="fasttrack" class="stack" novalidate>
      ${recheck ? "" : html`<section class="card card-pad"><h3>1. Om agenten</h3>${p.ask.map(field)}</section>`}
      <section class="card card-pad">
        <h3>${recheck ? "Gentjek" : "2. Stopspørgsmål"}</h3>
        <p class="small muted" style="margin:4px 0 6px">Svar ja eller ved ikke, hvis du er i tvivl – så sendes agenten til den fulde registrering. Det er ikke en fejl, bare en grundigere vurdering.</p>
        ${p.checks.map((c, i) => html`<fieldset class="ft-check">
          <legend>${i + 1}. ${c.text}</legend>${c.help ? html`<div class="small muted ft-hint">${c.help}</div>` : ""}
          <div class="seg">${["no", "yes", "unknown"].map((v) => html`<label><input type="radio" name="check-${c.id}" value="${v}" ${prev[c.id] === v ? raw("checked") : ""}><span>${CHECK_LABEL[v]}</span></label>`)}</div>
        </fieldset>`)}
      </section>
      ${recheck ? "" : html`<section class="card card-pad">
        <h3>3. Udfyldt for platformen</h3>
        <p class="small muted" style="margin:4px 0 8px">Ens for alle agenter på platformen og fastlagt af IT og Compliance. Passer det ikke på din agent, så vælg den fulde registrering.</p>
        <table class="fields">${Object.entries(p.platform_answers).map(([k, v]) => html`<tr><td>${qById(k)?.text ?? k}</td><td>${fmtAnswer(k, v)}</td></tr>`)}</table>
        <details class="ft-pass"><summary class="small"><b>Svarer du nej til alle stopspørgsmål, registreres desuden ${Object.keys(p.pass_answers).length} svar</b> – fx at agenten behandler medarbejdernes personoplysninger. Se hvorfor</summary>
          <table class="fields">${Object.entries(p.pass_answers).map(([k, v]) => html`<tr><td>${qById(k)?.text ?? k}</td><td>${fmtAnswer(k, v)}${p.answer_notes[k] ? html`<div class="tiny muted" style="font-weight:400">${p.answer_notes[k]}</div>` : ""}</td></tr>`)}</table>
        </details>
        ${p.coverage.length ? html`<p class="small" style="margin-top:10px"><b>Dækket én gang for hele platformen</b> – du skal ikke lave dem for din agent:</p>
          <ul class="small ft-cov">${p.coverage.map((c) => html`<li>${coveredText(c)}</li>`)}</ul>` : ""}
      </section>`}
      ${error ? html`<div class="banner banner-warn" role="alert">${error}</div>` : ""}
      <div class="row"><button class="btn btn-primary" type="submit">${recheck ? "Gem gentjek" : "Registrér agent"}</button>
        <a class="btn btn-ghost" href="${recheck ? `#/system/${recheck.system.id}/vurdering` : "#/"}">Annullér</a></div>
    </form>`;
  main().innerHTML = html`
    <div class="crumbs"><a href="#/">AI-inventar</a> / ${recheck ? html`<a href="#/system/${recheck.system.id}/vurdering">${recheck.system.name}</a> / Gentjek` : "Fasttrack"}</div>
    <div class="page-head"><div><h1>${recheck ? `Gentjek: ${recheck.system.name}` : `Fasttrack: ${p.title}`}</h1>
      <p class="muted">${recheck ? "Gælder forudsætningerne for fasttracket stadig? Besvar stopspørgsmålene igen." : p.summary}</p></div>
      <span class="spacer"></span>${guideLink("fasttrack")}</div>
    <div class="ft-wrap">${body}</div>`.s;
}

async function submitFastTrack(f) {
  const { profile: p, recheck } = S.ft;
  const fd = new FormData(f);
  const checks = Object.fromEntries(p.checks.map((c) => [c.id, fd.get(`check-${c.id}`)]).filter(([, v]) => v));
  S.ft.values = { ...Object.fromEntries(p.ask.map((q) => [q, fd.get(q) ?? ""])), checks };
  try {
    let st;
    if (recheck) st = await api(`/api/systems/${recheck.system.id}/fasttrack/recheck`, { method: "POST", body: { checks } });
    else st = await api(`/api/fasttrack/${p.id}`, { method: "POST", body: { answers: Object.fromEntries(p.ask.map((q) => [q, (fd.get(q) || "").trim()])), checks } });
    S.sid = st.system.id; S.state = st; S.prev = null; S.errors = {}; S.chat = []; S.ftProfiles = null;
    const ft = st.system.fasttrack;
    toast(ft.state === "active" ? (recheck ? "Gentjek gemt" : "Agenten er registreret via fasttrack") : "Henvist til den fulde registrering");
    location.hash = `#/system/${st.system.id}/${st.next_step}`;
    window.scrollTo(0, 0);
  } catch (e) {
    S.ft.error = e.message;
    renderFastTrack();
    $(".banner-warn")?.scrollIntoView({ block: "center" });
  }
}

function fastTrackBanner(st, page) {
  const ft = st.system.fasttrack;
  if (!ft || st.system.archived || page === "gentjek") return "";
  if (ft.state === "referred") return html`<div class="banner banner-warn ft-banner" role="status"><div>
    <b>Henvist fra fasttracket til den fulde registrering</b> (${ft.title}, ${fmtTime(ft.at)}). Begrundelse:
    <ul>${ft.reasons.map((r) => html`<li>${r}</li>`)}</ul>
    De faste platformsvar er gemt – besvar resten i registreringen.</div></div>`;
  if (ft.state === "lapsed") return html`<div class="banner banner-warn ft-banner" role="status"><div>
    <b>Fasttracket er bortfaldet</b>, fordi svar, det byggede på, er ændret (${ft.broken.map((q) => qById(q)?.text ?? q).join("; ")}).
    Systemet følger nu det normale forløb.</div></div>`;
  return html`<div class="banner ${ft.recheck_overdue ? "banner-warn" : "banner-ok"} ft-banner" role="status">
    <span><b>Registreret via fasttrack</b> (${ft.title}). ${ft.recheck_overdue ? html`<b>Gentjek overskredet</b> – fristen var ${ft.recheck_due}.` : `Gentjek senest ${ft.recheck_due}.`}
      Klassifikation og krav er de samme som i den fulde registrering.</span>
    <a class="btn btn-sm" href="#/system/${st.system.id}/gentjek">Gentjek nu</a></div>`;
}

// ------------------------------------------------------------------ brugervejledning (specs/008)
const slugify = (t) => t.toLowerCase().replace(/æ/g, "ae").replace(/ø/g, "oe").replace(/å/g, "aa")
  .normalize("NFKD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
// Skærm → afsnit i vejledningen
const GUIDE_FOR = { inventar: "inventar", krav: "inventar", registrering: "registrering", vurdering: "vurdering", dpia: "dpia",
  dok: "dokumenter", integration: "integration", dossier: "dossier", fasttrack: "registrering/fasttrack-for-copilot-studio-agenter", gentjek: "registrering/fasttrack-for-copilot-studio-agenter" };
const guideLink = (page, label = "Vejledning") => GUIDE_FOR[page]
  ? html`<a class="btn btn-ghost btn-sm guide-link" href="#/guide/${GUIDE_FOR[page]}" title="Åbn brugervejledningen om denne skærm"><span class="gq" aria-hidden="true">?</span>${label}</a>` : "";
// Lille "?" ved et kort/felt → underafsnit i vejledningen ("afsnit/underafsnit"; testes mod docs/guide)
const gq = (target, what) => html`<a class="gq" href="#/guide/${target}" title="${what} – læs mere i vejledningen" aria-label="Vejledning: ${what}">?</a>`;
// Dokumentfelter med et uddybende afsnit i vejledningen
const DOC_GUIDE = { fria: { notification: "dokumenter/fria-underretning" } };
const GUIDE_EXAMPLES = ["Hvornår skal jeg lave en FRIA?", "Hvordan får jeg art. 30-linjen over i Excel?",
  "Hvorfor giver \"ved ikke\" strengere krav?", "Hvad sendes til Decision Focus?"];

// Dokumentsæt, der vises med samme læser: brugervejledningen (specs/008) og den tekniske dokumentation (specs/017)
const BOOKS = {
  guide: { api: "/api/guide", search: "/api/guide/ask", title: "Brugervejledning",
    intro: "Alt om AI Control Tower – fra registrering til dossier. Søg, bladr eller spørg.",
    placeholder: "Søg i vejledningen…", ask: true },
  teknisk: { api: "/api/tech-docs", search: "/api/tech-docs/search", title: "Teknisk dokumentation",
    intro: "Til IT-sikkerhed, udviklingsorganisationen og drift: løsning, sikkerhed, Claude, udviklingsforløb, proces, test, GitHub, drift, vedligehold og kendte begrænsninger.",
    placeholder: "Søg i den tekniske dokumentation…", ask: false },
};
S.books = {};
const book = () => S.books[S.book || "guide"];
// Link til et kapitel (NN-id.md#anker) i det viste dokumentsæt – ellers i brugervejledningen
function bookLink(id, anchor) {
  for (const key of [S.book, "guide"]) {
    const sec = key && S.books[key]?.data?.sections.find((x) => x.id === id);
    const sub = anchor && slugify(decodeURIComponent(anchor));
    if (sec) return `#/${key}/${id}${sub && sec.subsections.some((x) => x.id === sub) ? "/" + sub : ""}`;
  }
  return null;
}

// Sikker, minimal markdown: teksten escapes først; kun overskrifter, lister, tabeller, fed/kursiv/kode og links.
function mdInline(s) {
  let t = esc(s);
  t = t.replace(/`([^`]+)`/g, "<code>$1</code>");
  t = t.replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>");
  t = t.replace(/(^|[\s(])\*([^*\s][^*]*)\*/g, "$1<i>$2</i>");
  t = t.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (m, label, url) => {
    const g = url.match(/^(?:\d+-)?([a-z0-9-]+)\.md(?:#([^)\s]+))?$/);
    const href = g && bookLink(g[1], g[2]);
    if (href) return `<a href="${href}">${label}</a>`;
    if (/^https:\/\//.test(url)) return `<a href="${url}" target="_blank" rel="noopener">${label}</a>`;
    return label;
  });
  return t;
}
function md(src) {
  const lines = String(src).split("\n");
  let out = "", i = 0;
  const para = [];
  const flush = () => { if (para.length) { out += `<p>${mdInline(para.join(" "))}</p>`; para.length = 0; } };
  while (i < lines.length) {
    const l = lines[i];
    let m;
    if (!l.trim()) { flush(); i++; continue; }
    if ((m = l.match(/^```(\w*)/))) {
      flush(); const code = []; i++;
      while (i < lines.length && !/^```/.test(lines[i])) code.push(lines[i++]);
      i++;
      const pre = `<pre class="md-code"><code>${esc(code.join("\n"))}</code></pre>`;
      out += m[1] === "mermaid" ? `<details class="md-diagram"><summary>Diagram (Mermaid-kilde – vises grafisk på GitHub)</summary>${pre}</details>` : pre;
      continue;
    }
    if (/^>\s?/.test(l)) {
      flush(); const q = [];
      while (i < lines.length && /^>\s?/.test(lines[i])) q.push(lines[i++].replace(/^>\s?/, ""));
      out += `<blockquote class="md-quote">${mdInline(q.join(" "))}</blockquote>`;
      continue;
    }
    if ((m = l.match(/^(#{2,4})\s+(.*)$/))) {
      flush(); const n = m[1].length;
      out += `<h${n} id="g-${slugify(m[2])}">${mdInline(m[2])}</h${n}>`; i++; continue;
    }
    if (/^\s*\|/.test(l)) {
      flush();
      const rows = [];
      while (i < lines.length && /^\s*\|/.test(lines[i])) rows.push(lines[i++]);
      const cells = (r) => r.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
      const body = rows.filter((r) => !/^\s*\|[\s:|-]+\|\s*$/.test(r));
      const [head, ...rest] = body;
      out += `<div class="tablewrap"><table class="grid md-table"><thead><tr>${cells(head).map((c) => `<th>${mdInline(c)}</th>`).join("")}</tr></thead><tbody>${
        rest.map((r) => `<tr>${cells(r).map((c) => `<td>${mdInline(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
      continue;
    }
    if (/^\s*(-|\d+\.)\s+/.test(l)) {
      flush();
      const ordered = /^\s*\d+\./.test(l);
      const items = [];
      while (i < lines.length && lines[i].trim()) {
        const li = lines[i].match(/^\s*(?:-|\d+\.)\s+(.*)$/);
        if (li) items.push(li[1]); else if (items.length) items[items.length - 1] += " " + lines[i].trim();
        i++;
      }
      out += `<${ordered ? "ol" : "ul"}>${items.map((x) => `<li>${mdInline(x)}</li>`).join("")}</${ordered ? "ol" : "ul"}>`;
      continue;
    }
    para.push(l.trim()); i++;
  }
  flush();
  return raw(out);
}

async function viewGuide(id, sub, key = "guide") {
  S.sid = null;
  S.book = key;
  const b = S.books[key] = S.books[key] || { data: null, gq: { search: "", hits: null, ask: null, busy: false }, sec: null };
  if (!b.data) b.data = await api(BOOKS[key].api);
  if (key === "guide") S.guide = b.data;
  if (key !== "guide" && !S.books.guide?.data) {   // links fra den tekniske dokumentation til vejledningen
    try { S.books.guide = { data: S.guide = await api("/api/guide"), gq: { search: "", hits: null, ask: null, busy: false }, sec: null }; } catch { /* kun links */ }
  }
  b.sec = id || null;
  renderGuide();
  const target = sub ? document.getElementById(`g-${sub}`) : null;
  if (target) target.scrollIntoView({ block: "start" }); else window.scrollTo(0, 0);
}
function guideHits(hits) {
  if (!hits.length) return html`<p class="muted small">Ingen afsnit matcher. Prøv andre ord${BOOKS[S.book || "guide"].ask ? " – eller stil spørgsmålet til vejledningen" : ""}.</p>`;
  return html`<ul class="g-hits">${hits.map((h) => html`<li><a href="#/${S.book || "guide"}/${h.section}${h.sub ? "/" + h.sub : ""}">
    <b>${h.title}</b>${h.sub ? html` <span class="tiny muted">· ${h.section_title}</span>` : ""}</a><div class="small muted">${h.snippet}</div></li>`)}</ul>`;
}
function renderGuide() {
  const key = S.book || "guide", cfg = BOOKS[key], b = book();
  const G = b.data, Q = b.gq, base = `#/${key}`;
  const secs = G.sections;
  const cur = secs.find((s) => s.id === b.sec);
  const idx = cur ? secs.indexOf(cur) : -1;
  const titleOf = (id) => secs.find((s) => s.id === id)?.title || id;
  const ask = Q.ask;
  const askCard = !cfg.ask ? "" : html`
    <div class="card card-pad g-ask">
      <h3>✦ Spørg vejledningen</h3>
      <p class="small muted">Skriv et spørgsmål med egne ord. Du får de relevante afsnit – og i serverinstallationen et kort AI-svar med kilder.</p>
      <form data-form="guide-ask" class="row" style="margin-top:10px;flex-wrap:nowrap">
        <input class="text" name="q" placeholder="Fx: Skal vores kundechat have en DPIA?" aria-label="Spørgsmål til vejledningen" value="${ask?.question || ""}" ${Q.busy ? raw("disabled") : ""}>
        <button class="btn btn-primary" type="submit" ${Q.busy ? raw("disabled") : ""}>${Q.busy ? "Tænker…" : "Spørg"}</button>
      </form>
      ${!ask && !Q.busy ? html`<div class="g-examples">${GUIDE_EXAMPLES.map((e) => html`<button class="togglechip" data-action="guide-example" data-v="${e}">${e}</button>`)}</div>` : ""}
      ${ask ? html`
        <div class="g-answer" aria-live="polite">
          ${ask.ai?.available ? html`
            <div class="g-ai">${md(ask.ai.answer)}
              ${ask.ai.sources.length ? html`<p class="small">Kilder: ${ask.ai.sources.map((s, i) => html`${i ? ", " : ""}<a href="#/guide/${s}">${titleOf(s)}</a>`)}</p>` : ""}
              <p class="tiny muted">AI-genereret ud fra vejledningen – tjek kilden. Den regulatoriske vurdering af et system laves altid af reglerne under Vurdering.</p></div>`
            : ask.ai ? html`<p class="small muted">${ask.ai.reason}</p>` : ""}
          <h4 style="margin-top:12px">Relevante afsnit</h4>${guideHits(ask.hits)}
          <p style="margin-top:8px"><button class="linkbtn small" data-action="guide-clear">Ryd svar</button></p>
        </div>` : ""}
    </div>`;
  const body = Q.search ? html`
      <div class="card card-pad"><h2>Søgeresultater for „${Q.search}“</h2>${Q.hits ? guideHits(Q.hits) : html`<p class="muted">Søger…</p>`}</div>`
    : cur ? html`
      <article class="card card-pad guide-doc">
        <div class="tiny muted">${cfg.title} · ${idx + 1} af ${secs.length}</div>
        <h1>${cur.title}</h1>
        ${cur.subsections.length > 1 ? html`<nav class="g-intoc" aria-label="På denne side">${cur.subsections.map((s) => html`<a href="${base}/${cur.id}/${s.id}">${s.title}</a>`)}</nav>` : ""}
        ${md(cur.markdown)}
        <div class="row g-pager">
          ${idx > 0 ? html`<a class="btn btn-ghost" href="${base}/${secs[idx - 1].id}">← ${secs[idx - 1].title}</a>` : ""}
          <span class="spacer"></span>
          ${idx < secs.length - 1 ? html`<a class="btn" href="${base}/${secs[idx + 1].id}">${secs[idx + 1].title} →</a>` : ""}
        </div>
      </article>
      ${askCard}`
    : html`
      ${askCard}
      <div class="g-cards">${secs.map((s, i) => html`<a class="card card-pad g-card" href="${base}/${s.id}">
        <span class="tiny muted">${i + 1}</span><b>${s.title}</b>
        <span class="small muted">${s.subsections.slice(0, 4).map((x) => x.title).join(" · ")}</span></a>`)}</div>`;
  main().innerHTML = html`
    <div class="page-head"><div><h1>${cfg.title}</h1><p class="muted">${cfg.intro}</p></div></div>
    <div class="guide">
      <aside class="card g-toc" aria-label="Indhold">
        <input class="search" type="search" placeholder="${cfg.placeholder}" value="${Q.search}" data-input="guide-q" aria-label="${cfg.placeholder.replace("…", "")}">
        <nav>
          <a href="${base}" class="${!cur && !Q.search ? "active" : ""}">Oversigt</a>
          ${secs.map((s, i) => html`<a href="${base}/${s.id}" class="${cur === s && !Q.search ? "active" : ""}" ${cur === s ? raw('aria-current="page"') : ""}><span class="n">${i + 1}</span>${s.title}</a>
            ${cur === s && !Q.search ? html`<div class="g-sub">${s.subsections.map((x) => html`<a href="${base}/${s.id}/${x.id}">${x.title}</a>`)}</div>` : ""}`)}
        </nav>
      </aside>
      <div class="g-main">${body}</div>
    </div>`.s;
}
async function guideSearch(q) {
  const Q = book().gq, url = BOOKS[S.book || "guide"].search;
  Q.search = q;
  Q.hits = null;
  clearTimeout(guideSearch._t);
  if (!q.trim()) { Q.search = ""; return rerenderKeepFocus(); }
  rerenderKeepFocus();
  guideSearch._t = setTimeout(async () => {
    try { const r = await api(url, { method: "POST", body: { question: q, ai: false } }); if (Q.search === q) { Q.hits = r.hits; rerenderKeepFocus(); } }
    catch (e) { toast(e.message, true); }
  }, 180);
}
function rerenderKeepFocus() {
  renderGuide();
  const s = $('[data-input="guide-q"]');
  if (s) { s.focus(); s.setSelectionRange(s.value.length, s.value.length); }
}
async function guideAsk(question) {
  const Q = book().gq;
  if (!question.trim() || Q.busy) return;
  Q.busy = true; Q.ask = { question, hits: [] };
  renderGuide();
  try { Q.ask = await api("/api/guide/ask", { method: "POST", body: { question } }); }
  catch (e) { Q.ask = null; toast(e.message, true); }
  Q.busy = false;
  renderGuide();
}

document.addEventListener("click", async (ev) => {
  const el = ev.target.closest("[data-action]");
  if (!el) return;
  const a = el.dataset.action;
  if (a === "new-system") return newSystem();
  if (a === "guide-example") return guideAsk(el.dataset.v);
  if (a === "guide-clear") { book().gq.ask = null; return renderGuide(); }
  if (a === "open-system") {
    const item = S.portfolio.items.find((i) => i.id === el.dataset.id);
    location.hash = `#/system/${el.dataset.id}/${item?.next_step || "vurdering"}`;
    return;
  }
  if (a === "pf-risk") { S.pf.risk = el.dataset.v || null; return renderPortfolio(); }
  if (a === "set-bool") return saveAnswers({ [el.dataset.q]: el.dataset.v === "true" });
  if (a === "set-choice") return saveAnswers({ [el.dataset.q]: el.dataset.v });
  if (a === "clear") return saveAnswers({ [el.dataset.q]: null });
  if (a === "toggle-help") { S.help = { ...(S.help || {}), [el.dataset.q]: !S.help?.[el.dataset.q] }; return rerenderKeepingFocus(); }
  if (a === "confirm") {
    S.prev = S.state;
    S.state = await api(`/api/systems/${S.sid}/confirm`, { method: "POST", body: { question_ids: [el.dataset.q] } });
    S.justSaved = el.dataset.q;
    return rerenderKeepingFocus();
  }
  if (a === "prefill") {
    try {
      const r = await api(`/api/systems/${S.sid}/prefill`, { method: "POST", body: { system: el.dataset.system, ref: el.dataset.ref } });
      S.prev = S.state; S.state = r; S.lookupHits = null;
      toast(`${r.prefilled.length} felter hentet – kontrollér og bekræft dem`);
    } catch (e) { toast(e.message, true); }
    return renderRegistration();
  }
  if (a === "open-assistant") return openDrawer();
  if (a === "close-assistant") return closeDrawer();
  if (a === "area") { S.area = el.dataset.v; return viewAssessment(); }
  if (a === "owner") { S.ownerFilter = el.dataset.v || null; return viewAssessment(); }
  if (a === "sync") return doSync(el.dataset.target);
  if (a === "print") return window.print();
  if (a === "archive") return archiveSystem();
  if (a === "dpia-create") {
    try { S.dpia = await api(`/api/systems/${S.sid}/dpia`, { method: "POST" }); S.state = await api(`/api/systems/${S.sid}`); toast("DPIA-udkast oprettet"); }
    catch (e) { toast(e.message, true); }
    return renderDpia();
  }
  if (a === "dpia-status") return dpiaStatus(el.dataset.v);
  if (a === "doc-create") {
    try { S.doc = await api(`/api/systems/${S.sid}/documents/${S.docType}`, { method: "POST" }); S.state = await api(`/api/systems/${S.sid}`); toast(`${S.doc.type.short}: udkast oprettet`); }
    catch (e) { toast(e.message, true); }
    return renderDoc();
  }
  if (a === "doc-status") return docStatus(el.dataset.v);
  if (a === "doc-use") {
    const s = S.doc.sections.find((x) => x.id === el.dataset.s);
    return patchDoc({ sections: { [s.id]: s.suggestion } });
  }
  if (a === "doc-copy") {
    const ok = await copyText(el.dataset.h ? S.doc.row.tsv_with_header : S.doc.row.tsv);
    return toast(ok ? "Kopieret – indsæt i regnearket" : "Kunne ikke kopiere", !ok);
  }
  if (a === "doc-md") return saveFile(await api(`/api/systems/${S.sid}/documents/${S.docType}/export.md`), `${S.doc.artefact.id}.md`, "text/markdown;charset=utf-8");
  if (a === "doc-csv") return saveFile(await api(`/api/systems/${S.sid}/documents/${S.docType}/export.csv`), `${S.doc.artefact.id}.csv`, "text/csv;charset=utf-8");
  if (a === "doc-csv-all") return saveFile(await api(`/api/documents/${S.docType}/export.csv`), `${S.docType}-alle.csv`, "text/csv;charset=utf-8");
  if (a === "dpia-risk-add" || a === "dpia-risk-del") {
    const risks = S.dpia.dpia.risks.map((r) => ({ ...r }));
    if (a === "dpia-risk-add") risks.push({ id: `custom-${Date.now().toString(36)}`, title: "Ny risiko", description: "", likelihood: null, severity: null, measures: "" });
    else risks.splice(Number(el.dataset.i), 1);
    return patchDpia({ risks });
  }
  if (a === "decide") return decide(el.dataset.kind);
  if (a === "reassess") {
    await api("/api/reassess", { method: "POST", body: { system_ids: [S.sid] } });
    S.state = await api(`/api/systems/${S.sid}`);
    toast("Vurderingen er genberegnet"); return route();
  }
  if (a === "dpia-download") {
    const md = await api(`/api/systems/${S.sid}/dpia.md`);
    const url = URL.createObjectURL(new Blob([md], { type: "text/markdown;charset=utf-8" }));
    const link = Object.assign(document.createElement("a"), { href: url, download: `${S.dpia.dpia.id}.md` });
    document.body.append(link); link.click(); link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    return;
  }
  if (a === "restore") {
    ev.stopPropagation();
    const id = el.dataset.id || S.sid;
    try {
      const st = await api(`/api/systems/${id}/restore`, { method: "POST", body: {} });
      toast(`${st.system.name} er gendannet`);
      if (S.sid === id) { S.state = st; route(); } else viewPortfolio();
    } catch (e) { toast(e.message, true); }
    return;
  }
  if (a === "download-report") {
    const md = await api(`/api/systems/${S.sid}/report.md`);
    const url = URL.createObjectURL(new Blob([md], { type: "text/markdown;charset=utf-8" }));
    const link = Object.assign(document.createElement("a"), { href: url, download: `${S.sid}-dossier.md` });
    document.body.append(link); link.click(); link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    return;
  }
  if (a === "toggle-store") { S.showAllStore = !S.showAllStore; return renderIntegration(); }
  if (a === "verify") {
    const r = await api("/api/audit/verify");
    $("#verify-res").innerHTML = html`<span class="pill ${r.ok ? "pill-ok" : "pill-bad"}">${r.ok ? "✓" : "✗"} ${r.message}</span>`.s;
  }
});

document.addEventListener("keydown", (ev) => {
  const row = ev.target.closest?.("tr[data-action='open-system']");
  if (row && (ev.key === "Enter" || ev.key === " ")) { ev.preventDefault(); row.click(); }
  if (ev.target.id === "chat-input" && ev.key === "Enter" && !ev.shiftKey) { ev.preventDefault(); ev.target.form.requestSubmit(); }
});

document.addEventListener("change", async (ev) => {
  const el = ev.target;
  if (el.dataset.q && (el.classList.contains("text"))) return saveAnswers({ [el.dataset.q]: el.value.trim() || null });
  if (el.dataset.q && el.dataset.opt) {
    const q = qById(el.dataset.q);
    if (q.type === "choice") return saveAnswers({ [q.id]: el.dataset.opt }, { focusId: null });
    let vals = $$(`input[data-q="${q.id}"]`).filter((i) => i.checked).map((i) => i.dataset.opt);
    if (el.checked && el.dataset.opt === "none") vals = ["none"];
    else if (el.checked) vals = vals.filter((v) => v !== "none");
    return saveAnswers({ [q.id]: vals.length ? vals : null });
  }
  if (el.dataset.docSection) return patchDoc({ sections: { [el.dataset.docSection]: el.value } });
  if (el.dataset.docField) return patchDoc({ [el.dataset.docField]: el.value });
  if (el.dataset.dpiaSection) return patchDpia({ sections: { [el.dataset.dpiaSection]: el.value } });
  if (el.dataset.dpiaField === "residual_high_risk") return patchDpia({ residual_high_risk: el.value === "" ? null : el.value === "true" });
  if (el.dataset.dpiaField) return patchDpia({ [el.dataset.dpiaField]: el.value });
  if (el.dataset.dpiaRisk !== undefined) {
    const risks = S.dpia.dpia.risks.map((r) => ({ ...r }));
    const k = el.dataset.k;
    risks[Number(el.dataset.dpiaRisk)][k] = ["likelihood", "severity", "residual_likelihood", "residual_severity"].includes(k)
      ? (el.value === "" ? null : Number(el.value)) : el.value;
    return patchDpia({ risks });
  }
  if (el.dataset.actionChange === "status") {
    try {
      S.state = await api(`/api/systems/${S.sid}/obligations/${el.dataset.req}`, { method: "PATCH", body: { status: el.value } });
      toast(`${el.dataset.req}: ${STATUS[el.value]}`);
    } catch (e) { toast(e.message, true); }
    return viewAssessment();
  }
  if (el.dataset.input === "pf-incomplete") { S.pf.incomplete = el.checked; renderPortfolio(); }
  if (el.dataset.input === "pf-archived") { S.pf.archived = el.checked; renderPortfolio(); }
});

document.addEventListener("input", (ev) => {
  const el = ev.target;
  if (el.dataset.input === "pf-q") { S.pf.q = el.value; renderPortfolio(); const s = $('[data-input="pf-q"]'); s.focus(); s.setSelectionRange(s.value.length, s.value.length); }
  if (el.dataset.input === "guide-q") guideSearch(el.value);
  if (el.dataset.input === "lib-q") { S.libQ = el.value; renderLibrary(); const s = $('[data-input="lib-q"]'); s.focus(); s.setSelectionRange(s.value.length, s.value.length); }
});

document.addEventListener("submit", async (ev) => {
  const f = ev.target;
  if (f.dataset.form === "lookup") {
    ev.preventDefault();
    S.lookupQ = f.q.value.trim();
    S.lookupErr = null; S.lookupHits = null;
    if (!S.lookupQ) return;
    try { S.lookupHits = (await api(`/api/lookup/servicenow?q=${encodeURIComponent(S.lookupQ)}`)).candidates; }
    catch (e) { S.lookupErr = e.status === 503 ? `ServiceNow er ikke forbundet i dette miljø (${e.message}). Udfyld manuelt.` : e.message; }
    renderRegistration();
  }
  if (f.dataset.form === "fasttrack") {
    ev.preventDefault();
    return submitFastTrack(f);
  }
  if (f.dataset.form === "guide-ask") {
    ev.preventDefault();
    guideAsk(f.q.value);
  }
  if (f.dataset.form === "chat") {
    ev.preventDefault();
    const text = f.m.value.trim();
    if (text && !S.chatBusy) sendChat(text);
  }
});

window.addEventListener("hashchange", route);
(async () => {
  S.meta = await api("/api/meta");
  const title = document.querySelector("[data-app-title]");
  const sub = document.querySelector("[data-app-subtitle]");
  if (title) title.textContent = S.meta.title;
  if (sub) sub.textContent = S.meta.subtitle;
  document.title = [S.meta.title, S.meta.subtitle].filter(Boolean).join(" · ");
  route();
})();

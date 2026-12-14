// Fasttrack (specs/010): profiler med stopspørgsmål og faste svar, gentjek.

import { $, $$, S, api, html, main, qById, raw, toast } from "../core.js";
import { fmtTime } from "../labels.js";
import { coveredText } from "./dpia.js";
import { guideLink } from "./guide.js";

// ------------------------------------------------------------------ fasttrack (specs/010-fasttrack)
const CHECK_LABEL = { yes: "Ja", no: "Nej", unknown: "Ved ikke" };
async function ftProfiles() {
  if (!S.ftProfiles) S.ftProfiles = (await api("/api/fasttrack")).profiles;
  return S.ftProfiles;
}

export async function chooseRegistration() {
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

export async function viewFastTrack(profileId, recheckState = null) {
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

export async function submitFastTrack(f) {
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

export function fastTrackBanner(st, page) {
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

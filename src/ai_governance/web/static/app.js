// AI Governance – webbrugerflade. Vanilla JS i ES-moduler, ingen build (specs/019 FR-4).
// Indgang: router, hændelser (event delegation via data-action) og opstart. Skærmene ligger i js/views/,
// fælles hjælpere i js/core.js og etiketter i js/labels.js. Al tekst escapes via html`` (js/core.js).

import { $, $$, S, api, copyText, html, main, qById, saveFile, toast } from "./js/core.js";
import { archiveSystem, newSystem } from "./js/views/actions.js";
import { decide, setObligationStatus, viewAssessment } from "./js/views/assessment.js";
import { closeDrawer, openDrawer, sendChat } from "./js/views/assistant.js";
import { docStatus, patchDoc, renderDoc, viewDoc } from "./js/views/documents.js";
import { viewDossier } from "./js/views/dossier.js";
import { dpiaStatus, patchDpia, renderDpia, viewDpia } from "./js/views/dpia.js";
import { submitFastTrack, viewFastTrack } from "./js/views/fasttrack.js";
import { book, guideAsk, guideSearch, renderGuide, viewGuide } from "./js/views/guide.js";
import { doSync, renderIntegration, viewIntegration } from "./js/views/integration.js";
import { renderLibrary, viewLibrary } from "./js/views/library.js";
import { renderPortfolio, viewPortfolio } from "./js/views/portfolio.js";
import { renderRegistration, rerenderKeepingFocus, saveAnswers, viewRegistration } from "./js/views/registration.js";

// ------------------------------------------------------------------ router
// Hver navigation får et løbenummer. Skifter brugeren skærm, mens en tidligere skærm stadig henter data, må den
// tidligere hverken vise en fejl eller skrive over den nye; bliver den færdig sidst, vises den nyeste igen (specs/026).
let routeGen = 0, routeDone = 0;
async function route() {
  const gen = ++routeGen;
  try {
    await show(gen);
  } catch (e) {
    if (gen === routeGen) main().innerHTML = html`<div class="card empty"><h2>Noget gik galt</h2><p class="muted">${e.message}</p><p style="margin-top:14px"><a class="btn" href="#/">Til inventaret</a></p></div>`.s;
  }
  if (gen === routeGen) routeDone = gen;
  else if (routeDone === routeGen) route();
}

async function show(gen) {
  const parts = location.hash.replace(/^#\/?/, "").split("/").filter(Boolean);
  S.book = parts[0] === "guide" || parts[0] === "teknisk" ? parts[0] : null;
  $$(".mainnav a").forEach((a) => a.classList.toggle("active",
    (parts[0] === "krav" && a.dataset.nav === "krav") || (parts[0] === "guide" && a.dataset.nav === "guide") ||
    (parts[0] === "teknisk" && a.dataset.nav === "teknisk") ||
    ((!parts[0] || parts[0] === "system") && a.dataset.nav === "inventar")));
  if (!parts.length) return await viewPortfolio();
  if (parts[0] === "krav") return await viewLibrary();
  if (parts[0] === "guide" || parts[0] === "teknisk") return await viewGuide(parts[1], parts[2], parts[0]);
  if (parts[0] === "fasttrack" && parts[1]) return await viewFastTrack(decodeURIComponent(parts[1]));
  if (parts[0] === "system" && parts[1]) {
    const sid = decodeURIComponent(parts[1]);
    if (S.sid !== sid) { S.sid = sid; S.state = null; S.prev = null; S.chat = []; S.errors = {}; closeDrawer(); }
    if (!S.state) {
      const st = await api(`/api/systems/${sid}`);
      if (gen !== routeGen) return;   // en nyere navigation har overtaget
      S.state = st;
    }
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
  if (a === "obligations-csv") return saveFile(await api("/api/obligations/export.csv?aabne=1"), "krav-aabne.csv", "text/csv;charset=utf-8");
  if (a === "doc-csv-all") return saveFile(await api(`/api/documents/${S.docType}/export.csv`), `${S.docType}-alle.csv`, "text/csv;charset=utf-8");
  if (a === "dpia-risk-catalogue") return patchDpia({ risks: [...S.dpia.dpia.risks, ...S.dpia.missing_risks] });  // specs/021 F7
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
  if (el.dataset.actionChange === "status") return setObligationStatus(el.dataset.req, el.value);   // specs/024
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

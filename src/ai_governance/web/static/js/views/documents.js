// Udløste dokumenter (specs/007): oversigt, redigering, status og eksport.

import { $, S, api, confirmModal, html, main, raw, toast } from "../core.js";
import { fmtTime } from "../labels.js";
import { coveredPill, coveredText } from "./dpia.js";
import { DOC_GUIDE, gq } from "./guide.js";
import { systemShell } from "./shell.js";

// ------------------------------------------------------------------ dokumenter (specs/007-dokumenter)
export const DOC_STATUS = { draft: "Udkast", review: "Til gennemgang", approved: "Godkendt" };

export function docsCard(st) {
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

export async function viewDoc(type) {
  S.docType = type;
  S.doc = await api(`/api/systems/${S.sid}/documents/${type}`);
  renderDoc();
}

export function renderDoc() {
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
export function patchDoc(body) {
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

export async function docStatus(target) {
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

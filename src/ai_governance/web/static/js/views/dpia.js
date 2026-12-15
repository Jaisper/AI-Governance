// DPIA (specs/006): kortet på vurderingen og selve DPIA-dokumentet med status-flow.

import { $, S, api, confirmModal, dpoInput, html, main, qById, raw, toast } from "../core.js";
import { ASSESSMENT, DPIA_ST, factMissing, fmtTime } from "../labels.js";
import { gq } from "./guide.js";
import { systemShell } from "./shell.js";

// ------------------------------------------------------------------ DPIA (specs/006-dpia)
export const DPIA_STATUS = { draft: "Udkast", dpo_review: "Til DPO-vurdering", approved: "Godkendt" };
export const DPIA_FIELD = { risks: "risikovurdering", dpo_name: "DPO", dpo_advice: "DPO-rådgivning", prior_consultation: "forudgående høring", residual_high_risk: "vurdering af restrisiko", residual_rationale: "begrundelse for restrisiko",
  "sections.description": "beskrivelse", "sections.purpose": "formål og grundlag", "sections.necessity": "nødvendighed",
  "sections.measures": "foranstaltninger", "sections.data_subjects_views": "de registreredes synspunkter" };
const LEVEL = { 1: "Lav", 2: "Middel", 3: "Høj", 4: "Meget høj" };

// Platformsdækning for fasttrack-agenter (specs/010): dokumentet laves én gang for platformen, ikke pr. agent
export const coveredPill = (cv) => cv.reference ? html`<span class="pill pill-ft" title="${cv.basis}">Dækket af platformen</span>`
  : html`<span class="pill pill-warn" title="${cv.basis}">Afventer platformen</span>`;
export const coveredText = (cv) => cv.reference ? html`${cv.label}: <b>${cv.reference}</b>` : html`${cv.label} – angives af Compliance (gælder alle agenter)`;

export function dpiaCard(st, f) {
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
export async function viewDpia() {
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

export function renderDpia() {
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
        <b>${sc.provisional ? "Påkrævet, indtil spørgsmål er besvaret – grundlaget hviler på antagelser" : ASSESSMENT[sc.assessment] || (sc.required ? "DPIA er påkrævet" : "DPIA er ikke påkrævet")}</b>
        <span>${sc.met.length} af 9 kriterier opfyldt (tærskel ${sc.threshold})${sc.mandatory_basis.length ? " · art. 35(3): " + sc.mandatory.filter((m) => m.met).map((m) => `${m.title} (${m.reference})${sc.assumed_basis.includes(m.id) ? " – antaget" : ""}`).join("; ") : ""}${sc.national_basis.length ? " · Datatilsynets liste: " + sc.national_list.filter((x) => x.met).map((x) => `pkt. ${x.item}${sc.assumed_basis.includes(x.id) ? " (antaget)" : ""}`).join(", ") : ""}${sc.policy_basis.length ? " · intern politik: " + sc.policy.filter((x) => x.met).map((x) => x.title).join("; ") : ""}${sc.assessment === "required" ? "" : ". Den dataansvarlige træffer og dokumenterer beslutningen efter DPO'ens rådgivning (GDPR-DPIA-SCREEN)."}</span>
        ${sc.assumed_answers.length ? html`<span class="small">Antagne grundlag afhænger af: ${sc.assumed_answers.map((q) => qById(q)?.text || q).join(" · ")}</span>` : ""}
        ${sc.decisive_unknown.length ? html`<span class="small">Ubesvarede afgørende spørgsmål: ${sc.decisive_unknown.map((q) => qById(q)?.text || q).join(" · ")}</span>` : ""}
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
        ${!ro && D.missing_risks?.length ? html`<div class="banner banner-warn small" style="margin:0 0 10px"><div>Registreringen foreslår nu også ${D.missing_risks.length === 1 ? "denne risiko" : "disse risici"}: <b>${D.missing_risks.map((r) => r.title).join(", ")}</b>. ${D.missing_risks.length === 1 ? "Tilføj og vurdér den, eller begrund i afsnittet om foranstaltninger, hvorfor den ikke er relevant." : "Tilføj og vurdér dem, eller begrund i afsnittet om foranstaltninger, hvorfor de ikke er relevante."}
          <div style="margin-top:6px"><button class="btn btn-sm" data-action="dpia-risk-catalogue">Tilføj foreslåede risici</button></div></div></div>` : ""}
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
export function patchDpia(body) {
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

export async function dpiaStatus(target) {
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

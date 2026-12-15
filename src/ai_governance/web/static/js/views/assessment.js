// Skærm 3: vurdering – klassifikation, krav, hændelsespligter og styrede beslutninger (art. 6(3), art. 111(2), DPIA, art. 49).

import { $, S, api, dpoInput, html, main, qById, raw, toast } from "../core.js";
import { AREA_DESC, AREA_ORDER, ASSESSMENT, CSTATUS, DPIA_ST, FACT_LABEL, RISK, ROLE, ROLES, SECTOR_FLAGS, SOURCE_TYPE, STATUS, areaChip, bar, destChip, factMissing, factShown, tierBadge } from "../labels.js";
import { docsCard } from "./documents.js";
import { coveredPill, coveredText, dpiaCard } from "./dpia.js";
import { gq } from "./guide.js";
import { systemShell } from "./shell.js";

// ------------------------------------------------------------------ 3. vurdering
export function viewAssessment() {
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

    <div class="section-title"><h2>Krav ${gq("vurdering/saadan-implementeres-krav", "Sådan implementeres krav")}</h2><span class="muted small">${list.length} krav</span><span class="spacer"></span>
      <button class="linkbtn small" data-action="obligations-csv">⬇ Åbne krav i hele inventaret (CSV)</button>
    </div>
    ${taskCards(st, owners)}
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

// Opgaver pr. system (specs/024): åbne og igangværende krav, der gælder nu – klik for at filtrere
function taskCards(st, owners) {
  const tasks = Object.fromEntries((st.tasks || []).map((t) => [t.system, t]));
  return html`<div class="tasks" role="group" aria-label="Krav pr. system">
    <button class="card taskcard ${!S.ownerFilter ? "sel" : ""}" data-action="owner" data-v="" aria-pressed="${!S.ownerFilter}">
      <div class="l">Alle systemer</div><div class="tiny muted">${(st.tasks || []).reduce((n, t) => n + t.open + t.in_progress, 0)} åbne eller i gang</div></button>
    ${owners.map((k) => { const t = tasks[k]; if (!t) return "";
      return html`<button class="card taskcard ${S.ownerFilter === k ? "sel" : ""}" data-action="owner" data-v="${k}" aria-pressed="${S.ownerFilter === k}">
        <div class="row"><span class="l">${t.title}</span><span class="spacer"></span><span class="n">${t.open + t.in_progress}</span></div>
        <div class="tiny muted">${t.open} åbne · ${t.in_progress} i gang · ${t.total} i alt</div>
        <div class="tiny" style="margin-top:4px">${t.who}</div></button>`; })}
  </div>`;
}

// Sådan implementeres kravet (specs/024): hvor, hvem, trin og evidens – fra knowledge/mappings/implementation.yaml
function obHowTo(o) {
  const i = o.implementation;
  if (!i) return "";
  return html`<details class="howto"><summary>Sådan implementeres kravet i ${i.system_title}</summary>
    <p class="small">${i.where}</p>
    <p class="tiny muted"><b>Hvem:</b> ${i.who}</p>
    ${i.documents.length ? html`<p class="tiny"><b>Opfyldes automatisk, når dette er godkendt her:</b> ${i.documents.join(", ")}</p>` : ""}
    <ol class="small">${i.steps.map((s) => html`<li>${s}</li>`)}</ol>
    <p class="tiny muted"><b>Evidens ved Implementeret:</b> ${i.evidence_label}</p></details>`;
}

function obStatusInfo(o) {
  if (!o.evidence_ref && !o.status_note) return "";
  return html`<div class="ev">${o.evidence_ref ? html`<span class="muted">Henvisning:</span><span class="mono small">${o.evidence_ref}</span>` : ""}
    ${o.status_note ? html`<span class="muted">Note:</span><span class="small">${o.status_note}</span>` : ""}</div>`;
}

// Statusskift (specs/024): Implementeret kræver en henvisning til evidensen, Ikke relevant en begrundelse
export async function setObligationStatus(req, status) {
  const o = S.state.obligations.find((x) => x.requirement_id === req);
  const needsRef = status === "implemented", needsNote = status === "not_applicable";
  const send = async (body) => {
    S.state = await api(`/api/systems/${S.sid}/obligations/${req}`, { method: "PATCH", body: { status, ...body } });
    toast(`${req}: ${STATUS[status]}`);
  };
  if (!needsRef && !needsNote) {
    try { await send({ evidence_ref: o.evidence_ref || "" }); } catch (e) { toast(e.message, true); }
    return viewAssessment();
  }
  const i = o.implementation;
  const root = $("#modal-root");
  root.innerHTML = html`<div class="modal-bg"><div class="modal" role="dialog" aria-modal="true" aria-labelledby="m-t">
    <div class="mb"><h2 id="m-t">${req}: ${STATUS[status]}</h2>
      <p class="small muted">${o.title}</p>
      ${needsRef ? html`<p class="small">${i.where}</p>
        <label class="m-label" for="m-ref">Hvor ligger evidensen? – ${i.evidence_label}</label>
        <input id="m-ref" class="text" value="${o.evidence_ref || ""}">
        <p class="tiny muted">Forventet evidens: ${o.evidence.join(", ")}</p>` : ""}
      <label class="m-label" for="m-note">${needsNote ? "Hvorfor er kravet ikke relevant for systemet?" : "Bemærkning (valgfri)"}</label>
      <textarea id="m-note" rows="3">${o.status_note || ""}</textarea>
      <div class="m-err" role="alert"></div></div>
    <div class="mf"><button class="btn" data-m="no">Annullér</button><button class="btn btn-primary" data-m="yes">Gem status</button></div></div></div>`.s;
  const close = () => { root.innerHTML = ""; viewAssessment(); };
  root.querySelector('[data-m="no"]').onclick = close;
  root.querySelector('[data-m="yes"]').onclick = async () => {
    const ref = $("#m-ref")?.value.trim() || "", note = $("#m-note").value.trim();
    const err = root.querySelector(".m-err");
    if (needsRef && !ref) { err.textContent = `Angiv, hvor evidensen ligger (${i.evidence_label}).`; return $("#m-ref").focus(); }
    if (needsNote && !note) { err.textContent = "Skriv en begrundelse."; return $("#m-note").focus(); }
    try { await send({ evidence_ref: ref, note }); root.innerHTML = ""; viewAssessment(); }
    catch (e) { err.textContent = e.message; }
  };
  ($("#m-ref") || $("#m-note")).focus();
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
            ${obStatusInfo(o)}
            ${obHowTo(o)}
          </div>
          <div class="side">
            <select class="status s-${o.status}" data-action-change="status" data-req="${o.requirement_id}" aria-label="Status for ${o.requirement_id}">
              ${Object.entries(STATUS).map(([k, l]) => html`<option value="${k}" ${o.status === k ? raw("selected") : ""}>${l}</option>`)}
            </select>
            <div class="row" style="justify-content:flex-end"><span class="tiny muted">Ejes i</span>${destChip(o.system_of_record)}</div>
            ${o.operational_system ? html`<div class="row" style="justify-content:flex-end"><span class="tiny muted">Drift i</span>${destChip(o.operational_system)}</div>` : ""}
          </div>
        </div>`;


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

export async function decide(kind) {
  const f = S.state.classification.facts;
  const a63 = kind === "art6_3", t111 = kind === "art111_2", g49 = kind === "gdpr_art49";
  const opts = a63 ? [["approved", "Godkend undtagelsen (art. 6(4)-vurderingen er dokumenteret)"], ["rejected", "Afvis – systemet er højrisiko"]]
    : g49 ? [["approved", "Godkend – lejlighedsvis overførsel efter art. 49"], ["rejected", "Afvis – overførslen må ikke ske"]]
    : t111 ? [["confirmed", "Bekræft – systemet er taget i brug før 2.12.2027, og designet ændres ikke væsentligt"], ["rejected", "Afvis – højrisikokravene gælder"]]
    : [["dpia_required", "Der skal udføres en DPIA"], ["no_high_risk", "Behandlingen indebærer sandsynligvis ikke høj risiko"]];
  // Formodning om DPIA (WP248: to eller flere kriterier): fravalg kræver begrundelse pr. kriterium (specs/013 FR-5)
  const presumed = kind === "dpia_screening" && f["gdpr.dpia_assessment"] === "presumed_required";
  // Ukendte afgørende svar: "ingen høj risiko" kan ikke vælges (specs/021 F8)
  const unknown = kind === "dpia_screening" ? (f["gdpr.dpia_basis"]?.unknown || []) : [];
  const crit = presumed ? (await api(`/api/systems/${S.sid}/dpia`)).screening.criteria.filter((c) => c.met) : [];
  const root = $("#modal-root");
  root.innerHTML = html`<div class="modal-bg"><div class="modal" role="dialog" aria-modal="true" aria-labelledby="m-t">
    <div class="mb"><h2 id="m-t">${a63 ? "Beslutning om art. 6(3)-undtagelsen" : g49 ? "Beslutning om overførsel efter art. 49" : t111 ? "Beslutning om overgangsreglen (art. 111(2))" : "Den dataansvarliges DPIA-beslutning"}</h2>
      <p class="small muted">${a63 ? "Beslutningen bindes til de svar, den bygger på. Ændres de, bortfalder den, og systemet behandles igen som højrisiko."
        : g49 ? "Beslutningen bindes til placering, leverandør, formål og følsomme oplysninger. Ændres de, bortfalder den. Undtagelserne i art. 49 kan kun bruges lejlighedsvis (EDPB-retningslinjer 2/2018)."
        : t111 ? html`Ibrugtagning: <b>${f["ai_act.art111_2_basis"]?.placed_on_market_date}</b>. Beslutningen bindes til datoen og svaret om designændringer og bortfalder, hvis de ændres. Test under virkelige forhold er ikke ibrugtagning (art. 3(57)).`
        : html`Screeningen: <b>${ASSESSMENT[f["gdpr.dpia_assessment"]]}</b>. Beslutningen bindes til screeningen og bortfalder, hvis den ændres. DPO'ens rådgivning skal registreres (art. 35(2)).`}</p>
      ${opts.map(([v, l], i) => html`<label class="row small" style="margin-top:6px"><input type="radio" name="m-out" value="${v}" ${i === 0 ? raw("checked") : ""} ${v === "no_high_risk" && unknown.length ? raw("disabled") : ""}> ${l}</label>`)}
      ${unknown.length ? html`<div class="banner banner-warn small" style="margin-top:10px"><div>Besvar disse afgørende spørgsmål i registreringen, før det kan besluttes, at behandlingen ikke sandsynligvis indebærer høj risiko:<ul style="margin:6px 0 0 18px">${unknown.map((q) => html`<li>${qById(q)?.text || q}</li>`)}</ul></div></div>` : ""}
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

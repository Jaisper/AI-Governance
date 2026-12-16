// Skærm 4: integration – hvad der sendes til målsystemerne, og synkronisering.

import { S, api, confirmModal, html, main, raw, toast } from "../core.js";
import { SYNC, fmtTime } from "../labels.js";
import { gq } from "./guide.js";
import { systemShell } from "./shell.js";

// ------------------------------------------------------------------ 4. integration
export async function viewIntegration() {
  S.integ = await api(`/api/systems/${S.sid}/integration`);
  renderIntegration();
}
export function renderIntegration() {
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
      <span class="chip t-governance_store">AI Governance</span> (denne løsning) er system of record. Hvert målsystem får <b>kun</b> de felter, det skal bruge – styret af datamappingen.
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


export async function doSync(target) {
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

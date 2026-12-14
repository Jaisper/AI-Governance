// Skærm 5: dossier – revisionsspor og rapport.

import { S, api, html, main, qById } from "../core.js";
import { CSTATUS, SOURCE, STATUS, fmtTime } from "../labels.js";
import { DOC_STATUS } from "./documents.js";
import { DPIA_FIELD, DPIA_STATUS } from "./dpia.js";
import { systemShell } from "./shell.js";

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
export async function viewDossier() {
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

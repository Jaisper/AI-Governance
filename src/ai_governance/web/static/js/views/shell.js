// Rammen om et AI-system: sidehoved og faneblade (registrering, vurdering, integration, dossier).

import { S, assessedRisk, html, raw } from "../core.js";
import { fmtTime, riskBadge, tierBadge } from "../labels.js";
import { fastTrackBanner } from "./fasttrack.js";
import { guideLink } from "./guide.js";

// ------------------------------------------------------------------ systemramme
export function systemShell(active, body) {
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

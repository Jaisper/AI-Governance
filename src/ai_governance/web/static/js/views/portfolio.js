// Skærm 1: porteføljen (inventaret) med nøgletal og filtre.

import { S, api, html, main, raw } from "../core.js";
import { LIFECYCLE, RISK, SYNC, bar, fmtTime, riskBadge, tierBadge } from "../labels.js";
import { guideLink } from "./guide.js";

// ------------------------------------------------------------------ 1. portefølje
export async function viewPortfolio() {
  S.sid = null;
  const data = await api("/api/systems");
  S.portfolio = data;
  S.pf = S.pf || { q: "", risk: null, incomplete: false };
  renderPortfolio();
}

export function renderPortfolio() {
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

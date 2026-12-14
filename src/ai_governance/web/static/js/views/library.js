// Kravbiblioteket: alle krav i vidensbasen og hvor mange systemer de gælder.

import { S, api, html, main } from "../core.js";
import { AREA_ORDER, areaChip, bar, destChip } from "../labels.js";
import { guideLink } from "./guide.js";

// ------------------------------------------------------------------ kravbibliotek
export async function viewLibrary() {
  S.sid = null;
  const data = await api("/api/requirements");
  S.lib = data;
  S.libQ = S.libQ || "";
  renderLibrary();
}
export function renderLibrary() {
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

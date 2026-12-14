// Brugervejledning og teknisk dokumentation (specs/008, specs/017): markdown-visning, søgning og spørgsmål.

import { $, S, api, esc, html, main, raw, toast } from "../core.js";

// ------------------------------------------------------------------ brugervejledning (specs/008)
const slugify = (t) => t.toLowerCase().replace(/æ/g, "ae").replace(/ø/g, "oe").replace(/å/g, "aa")
  .normalize("NFKD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
// Skærm → afsnit i vejledningen
const GUIDE_FOR = { inventar: "inventar", krav: "inventar", registrering: "registrering", vurdering: "vurdering", dpia: "dpia",
  dok: "dokumenter", integration: "integration", dossier: "dossier", fasttrack: "registrering/fasttrack-for-copilot-studio-agenter", gentjek: "registrering/fasttrack-for-copilot-studio-agenter" };
export const guideLink = (page, label = "Vejledning") => GUIDE_FOR[page]
  ? html`<a class="btn btn-ghost btn-sm guide-link" href="#/guide/${GUIDE_FOR[page]}" title="Åbn brugervejledningen om denne skærm"><span class="gq" aria-hidden="true">?</span>${label}</a>` : "";
// Lille "?" ved et kort/felt → underafsnit i vejledningen ("afsnit/underafsnit"; testes mod docs/guide)
export const gq = (target, what) => html`<a class="gq" href="#/guide/${target}" title="${what} – læs mere i vejledningen" aria-label="Vejledning: ${what}">?</a>`;
// Dokumentfelter med et uddybende afsnit i vejledningen
export const DOC_GUIDE = { fria: { notification: "dokumenter/fria-underretning" } };
const GUIDE_EXAMPLES = ["Hvornår skal jeg lave en FRIA?", "Hvordan får jeg art. 30-linjen over i Excel?",
  "Hvorfor giver \"ved ikke\" strengere krav?", "Hvad sendes til Decision Focus?"];

// Dokumentsæt, der vises med samme læser: brugervejledningen (specs/008) og den tekniske dokumentation (specs/017)
const BOOKS = {
  guide: { api: "/api/guide", search: "/api/guide/ask", title: "Brugervejledning",
    intro: "Alt om AI Control Tower – fra registrering til dossier. Søg, bladr eller spørg.",
    placeholder: "Søg i vejledningen…", ask: true },
  teknisk: { api: "/api/tech-docs", search: "/api/tech-docs/search", title: "Teknisk dokumentation",
    intro: "Til IT-sikkerhed, udviklingsorganisationen og drift: løsning, sikkerhed, Claude, udviklingsforløb, proces, test, GitHub, drift, vedligehold og kendte begrænsninger.",
    placeholder: "Søg i den tekniske dokumentation…", ask: false },
};
S.books = {};
export const book = () => S.books[S.book || "guide"];
// Link til et kapitel (NN-id.md#anker) i det viste dokumentsæt – ellers i brugervejledningen
function bookLink(id, anchor) {
  for (const key of [S.book, "guide"]) {
    const sec = key && S.books[key]?.data?.sections.find((x) => x.id === id);
    const sub = anchor && slugify(decodeURIComponent(anchor));
    if (sec) return `#/${key}/${id}${sub && sec.subsections.some((x) => x.id === sub) ? "/" + sub : ""}`;
  }
  return null;
}

// Sikker, minimal markdown: teksten escapes først; kun overskrifter, lister, tabeller, fed/kursiv/kode og links.
function mdInline(s) {
  let t = esc(s);
  t = t.replace(/`([^`]+)`/g, "<code>$1</code>");
  t = t.replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>");
  t = t.replace(/(^|[\s(])\*([^*\s][^*]*)\*/g, "$1<i>$2</i>");
  t = t.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (m, label, url) => {
    const g = url.match(/^(?:\d+-)?([a-z0-9-]+)\.md(?:#([^)\s]+))?$/);
    const href = g && bookLink(g[1], g[2]);
    if (href) return `<a href="${href}">${label}</a>`;
    if (/^https:\/\//.test(url)) return `<a href="${url}" target="_blank" rel="noopener">${label}</a>`;
    return label;
  });
  return t;
}
export function md(src) {
  const lines = String(src).split("\n");
  let out = "", i = 0;
  const para = [];
  const flush = () => { if (para.length) { out += `<p>${mdInline(para.join(" "))}</p>`; para.length = 0; } };
  while (i < lines.length) {
    const l = lines[i];
    let m;
    if (!l.trim()) { flush(); i++; continue; }
    if ((m = l.match(/^```(\w*)/))) {
      flush(); const code = []; i++;
      while (i < lines.length && !/^```/.test(lines[i])) code.push(lines[i++]);
      i++;
      const pre = `<pre class="md-code"><code>${esc(code.join("\n"))}</code></pre>`;
      out += m[1] === "mermaid" ? `<details class="md-diagram"><summary>Diagram (Mermaid-kilde – vises grafisk på GitHub)</summary>${pre}</details>` : pre;
      continue;
    }
    if (/^>\s?/.test(l)) {
      flush(); const q = [];
      while (i < lines.length && /^>\s?/.test(lines[i])) q.push(lines[i++].replace(/^>\s?/, ""));
      out += `<blockquote class="md-quote">${mdInline(q.join(" "))}</blockquote>`;
      continue;
    }
    if ((m = l.match(/^(#{2,4})\s+(.*)$/))) {
      flush(); const n = m[1].length;
      out += `<h${n} id="g-${slugify(m[2])}">${mdInline(m[2])}</h${n}>`; i++; continue;
    }
    if (/^\s*\|/.test(l)) {
      flush();
      const rows = [];
      while (i < lines.length && /^\s*\|/.test(lines[i])) rows.push(lines[i++]);
      const cells = (r) => r.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
      const body = rows.filter((r) => !/^\s*\|[\s:|-]+\|\s*$/.test(r));
      const [head, ...rest] = body;
      out += `<div class="tablewrap"><table class="grid md-table"><thead><tr>${cells(head).map((c) => `<th>${mdInline(c)}</th>`).join("")}</tr></thead><tbody>${
        rest.map((r) => `<tr>${cells(r).map((c) => `<td>${mdInline(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
      continue;
    }
    if (/^\s*(-|\d+\.)\s+/.test(l)) {
      flush();
      const ordered = /^\s*\d+\./.test(l);
      const items = [];
      while (i < lines.length && lines[i].trim()) {
        const li = lines[i].match(/^\s*(?:-|\d+\.)\s+(.*)$/);
        if (li) items.push(li[1]); else if (items.length) items[items.length - 1] += " " + lines[i].trim();
        i++;
      }
      out += `<${ordered ? "ol" : "ul"}>${items.map((x) => `<li>${mdInline(x)}</li>`).join("")}</${ordered ? "ol" : "ul"}>`;
      continue;
    }
    para.push(l.trim()); i++;
  }
  flush();
  return raw(out);
}

export async function viewGuide(id, sub, key = "guide") {
  S.sid = null;
  S.book = key;
  const b = S.books[key] = S.books[key] || { data: null, gq: { search: "", hits: null, ask: null, busy: false }, sec: null };
  if (!b.data) b.data = await api(BOOKS[key].api);
  if (key === "guide") S.guide = b.data;
  if (key !== "guide" && !S.books.guide?.data) {   // links fra den tekniske dokumentation til vejledningen
    try { S.books.guide = { data: S.guide = await api("/api/guide"), gq: { search: "", hits: null, ask: null, busy: false }, sec: null }; } catch { /* kun links */ }
  }
  b.sec = id || null;
  renderGuide();
  const target = sub ? document.getElementById(`g-${sub}`) : null;
  if (target) target.scrollIntoView({ block: "start" }); else window.scrollTo(0, 0);
}
function guideHits(hits) {
  if (!hits.length) return html`<p class="muted small">Ingen afsnit matcher. Prøv andre ord${BOOKS[S.book || "guide"].ask ? " – eller stil spørgsmålet til vejledningen" : ""}.</p>`;
  return html`<ul class="g-hits">${hits.map((h) => html`<li><a href="#/${S.book || "guide"}/${h.section}${h.sub ? "/" + h.sub : ""}">
    <b>${h.title}</b>${h.sub ? html` <span class="tiny muted">· ${h.section_title}</span>` : ""}</a><div class="small muted">${h.snippet}</div></li>`)}</ul>`;
}
export function renderGuide() {
  const key = S.book || "guide", cfg = BOOKS[key], b = book();
  const G = b.data, Q = b.gq, base = `#/${key}`;
  const secs = G.sections;
  const cur = secs.find((s) => s.id === b.sec);
  const idx = cur ? secs.indexOf(cur) : -1;
  const titleOf = (id) => secs.find((s) => s.id === id)?.title || id;
  const ask = Q.ask;
  const askCard = !cfg.ask ? "" : html`
    <div class="card card-pad g-ask">
      <h3>✦ Spørg vejledningen</h3>
      <p class="small muted">Skriv et spørgsmål med egne ord. Du får de relevante afsnit – og i serverinstallationen et kort AI-svar med kilder.</p>
      <form data-form="guide-ask" class="row" style="margin-top:10px;flex-wrap:nowrap">
        <input class="text" name="q" placeholder="Fx: Skal vores kundechat have en DPIA?" aria-label="Spørgsmål til vejledningen" value="${ask?.question || ""}" ${Q.busy ? raw("disabled") : ""}>
        <button class="btn btn-primary" type="submit" ${Q.busy ? raw("disabled") : ""}>${Q.busy ? "Tænker…" : "Spørg"}</button>
      </form>
      ${!ask && !Q.busy ? html`<div class="g-examples">${GUIDE_EXAMPLES.map((e) => html`<button class="togglechip" data-action="guide-example" data-v="${e}">${e}</button>`)}</div>` : ""}
      ${ask ? html`
        <div class="g-answer" aria-live="polite">
          ${ask.ai?.available ? html`
            <div class="g-ai">${md(ask.ai.answer)}
              ${ask.ai.sources.length ? html`<p class="small">Kilder: ${ask.ai.sources.map((s, i) => html`${i ? ", " : ""}<a href="#/guide/${s}">${titleOf(s)}</a>`)}</p>` : ""}
              <p class="tiny muted">AI-genereret ud fra vejledningen – tjek kilden. Den regulatoriske vurdering af et system laves altid af reglerne under Vurdering.</p></div>`
            : ask.ai ? html`<p class="small muted">${ask.ai.reason}</p>` : ""}
          <h4 style="margin-top:12px">Relevante afsnit</h4>${guideHits(ask.hits)}
          <p style="margin-top:8px"><button class="linkbtn small" data-action="guide-clear">Ryd svar</button></p>
        </div>` : ""}
    </div>`;
  const body = Q.search ? html`
      <div class="card card-pad"><h2>Søgeresultater for „${Q.search}“</h2>${Q.hits ? guideHits(Q.hits) : html`<p class="muted">Søger…</p>`}</div>`
    : cur ? html`
      <article class="card card-pad guide-doc">
        <div class="tiny muted">${cfg.title} · ${idx + 1} af ${secs.length}</div>
        <h1>${cur.title}</h1>
        ${cur.subsections.length > 1 ? html`<nav class="g-intoc" aria-label="På denne side">${cur.subsections.map((s) => html`<a href="${base}/${cur.id}/${s.id}">${s.title}</a>`)}</nav>` : ""}
        ${md(cur.markdown)}
        <div class="row g-pager">
          ${idx > 0 ? html`<a class="btn btn-ghost" href="${base}/${secs[idx - 1].id}">← ${secs[idx - 1].title}</a>` : ""}
          <span class="spacer"></span>
          ${idx < secs.length - 1 ? html`<a class="btn" href="${base}/${secs[idx + 1].id}">${secs[idx + 1].title} →</a>` : ""}
        </div>
      </article>
      ${askCard}`
    : html`
      ${askCard}
      <div class="g-cards">${secs.map((s, i) => html`<a class="card card-pad g-card" href="${base}/${s.id}">
        <span class="tiny muted">${i + 1}</span><b>${s.title}</b>
        <span class="small muted">${s.subsections.slice(0, 4).map((x) => x.title).join(" · ")}</span></a>`)}</div>`;
  main().innerHTML = html`
    <div class="page-head"><div><h1>${cfg.title}</h1><p class="muted">${cfg.intro}</p></div></div>
    <div class="guide">
      <aside class="card g-toc" aria-label="Indhold">
        <input class="search" type="search" placeholder="${cfg.placeholder}" value="${Q.search}" data-input="guide-q" aria-label="${cfg.placeholder.replace("…", "")}">
        <nav>
          <a href="${base}" class="${!cur && !Q.search ? "active" : ""}">Oversigt</a>
          ${secs.map((s, i) => html`<a href="${base}/${s.id}" class="${cur === s && !Q.search ? "active" : ""}" ${cur === s ? raw('aria-current="page"') : ""}><span class="n">${i + 1}</span>${s.title}</a>
            ${cur === s && !Q.search ? html`<div class="g-sub">${s.subsections.map((x) => html`<a href="${base}/${s.id}/${x.id}">${x.title}</a>`)}</div>` : ""}`)}
        </nav>
      </aside>
      <div class="g-main">${body}</div>
    </div>`.s;
}
export async function guideSearch(q) {
  const Q = book().gq, url = BOOKS[S.book || "guide"].search;
  Q.search = q;
  Q.hits = null;
  clearTimeout(guideSearch._t);
  if (!q.trim()) { Q.search = ""; return rerenderKeepFocus(); }
  rerenderKeepFocus();
  guideSearch._t = setTimeout(async () => {
    try { const r = await api(url, { method: "POST", body: { question: q, ai: false } }); if (Q.search === q) { Q.hits = r.hits; rerenderKeepFocus(); } }
    catch (e) { toast(e.message, true); }
  }, 180);
}
function rerenderKeepFocus() {
  renderGuide();
  const s = $('[data-input="guide-q"]');
  if (s) { s.focus(); s.setSelectionRange(s.value.length, s.value.length); }
}
export async function guideAsk(question) {
  const Q = book().gq;
  if (!question.trim() || Q.busy) return;
  Q.busy = true; Q.ask = { question, hits: [] };
  renderGuide();
  try { Q.ask = await api("/api/guide/ask", { method: "POST", body: { question } }); }
  catch (e) { Q.ask = null; toast(e.message, true); }
  Q.busy = false;
  renderGuide();
}

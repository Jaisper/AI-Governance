// Fælles grundlag: sikker HTML-skabelon (html``), DOM-hjælpere, API-kald, toast, modal, fil/udklipsholder og appens tilstand (S).


// AI Governance – webbrugerflade. Vanilla JS, ingen build. Al tekst escapes via html``.

// ------------------------------------------------------------------ hjælpere
class Raw { constructor(s) { this.s = s; } }
export const raw = (s) => new Raw(s);
export const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmt = (v) => (v == null ? "" : v instanceof Raw ? v.s : Array.isArray(v) ? v.map(fmt).join("") : esc(v));
export function html(strings, ...vals) {
  let out = "";
  strings.forEach((s, i) => { out += s; if (i < vals.length) out += fmt(vals[i]); });
  return raw(out);
}
export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
export const main = () => $("#main");

export async function api(path, { method = "GET", body } = {}) {
  // Browser-demoen (GitHub Pages) sætter en transport, der kalder Python-API'et i Pyodide i stedet for HTTP.
  if (window.AIGOV_TRANSPORT) {
    const r = await window.AIGOV_TRANSPORT(method, path, body);
    if (r.status >= 400) {
      const err = new Error((r.data && r.data.detail) || `HTTP ${r.status}`);
      err.status = r.status;
      throw err;
    }
    return r.data;
  }
  const res = await fetch(path.replace(/^\//, ""), {
    method,
    // X-Requested-With: CSRF-værn – serveren afviser ændrende kald uden den (specs/018 FR-3)
    headers: { "X-Requested-With": "aigov", ...(body ? { "Content-Type": "application/json" } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = res.headers.get("content-type")?.includes("json") ? await res.json() : await res.text();
  if (!res.ok) {
    const err = new Error((data && data.detail) || `HTTP ${res.status}`);
    err.status = res.status;
    throw err;
  }
  return data;
}

export function toast(msg, bad = false) {
  const t = $("#toast");
  t.textContent = msg;
  t.className = "toast show" + (bad ? " bad" : "");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => (t.className = "toast"), 2600);
}

// ------------------------------------------------------------------ tilstand
export const S = { meta: null, sid: null, state: null, prev: null, errors: {}, justSaved: null, appeared: new Set(), integ: null, area: "all", ownerFilter: null, chat: [], chatBusy: false };
export const qById = (id) => S.meta.questions.find((q) => q.id === id);
// DPO'en vælges fra de konfigurerede roller, når de findes – ellers fritekst (specs/014 FR-4)
export function dpoInput(value, attrs) {
  const dpos = S.meta.dpos || [];
  if (!dpos.length) return html`<input class="text" placeholder="DPO (navn)" value="${value || ""}" ${raw(attrs)}>`;
  return html`<select class="text" ${raw(attrs)}><option value="">Vælg DPO …</option>
    ${dpos.map((d) => html`<option value="${d.user}" ${d.name === value || d.user === value ? raw("selected") : ""}>${d.name}</option>`)}</select>`;
}
// Mangler de afgørende svar, giver klassifikationen "undetermined" (Ikke fastlagt) – specs/009
export const assessedRisk = (st) => st.classification?.facts["ai_act.risk_class"] ?? null;

export function confirmModal({ title, body, ok, danger = false, input = null }) {
  // input: { label, placeholder, required } – så resolves modalen med den indtastede tekst
  return new Promise((resolve) => {
    const root = $("#modal-root");
    root.innerHTML = html`<div class="modal-bg"><div class="modal" role="dialog" aria-modal="true" aria-labelledby="m-t">
      <div class="mb"><h2 id="m-t">${title}</h2>${body}
        ${input ? html`<label class="m-label" for="m-in">${input.label}</label>
          <textarea id="m-in" rows="3" placeholder="${input.placeholder || ""}"></textarea><div class="m-err" role="alert"></div>` : ""}</div>
      <div class="mf"><button class="btn" data-m="no">Annullér</button><button class="btn ${danger ? "btn-danger" : "btn-primary"}" data-m="yes">${ok}</button></div></div></div>`.s;
    const done = (v) => { root.innerHTML = ""; document.removeEventListener("keydown", onKey); resolve(v); };
    const onKey = (e) => { if (e.key === "Escape") done(false); };
    document.addEventListener("keydown", onKey);
    root.querySelector('[data-m="yes"]').onclick = () => {
      if (!input) return done(true);
      const v = root.querySelector("#m-in").value.trim();
      if (input.required && !v) { root.querySelector(".m-err").textContent = input.required; root.querySelector("#m-in").focus(); return; }
      done(v);
    };
    root.querySelector('[data-m="no"]').onclick = () => done(false);
    root.querySelector(".modal-bg").onclick = (e) => { if (e.target.classList.contains("modal-bg")) done(false); };
    const inp = root.querySelector("#m-in");
    if (inp) inp.oninput = () => { root.querySelector(".m-err").textContent = ""; };
    (inp || root.querySelector('[data-m="yes"]')).focus();
  });
}

export function saveFile(content, name, type) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const link = Object.assign(document.createElement("a"), { href: url, download: name });
  document.body.append(link); link.click(); link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export async function copyText(text) {
  try { await navigator.clipboard.writeText(text); return true; }
  catch {
    const ta = Object.assign(document.createElement("textarea"), { value: text });
    document.body.append(ta); ta.select();
    const ok = document.execCommand("copy"); ta.remove();
    return ok;
  }
}

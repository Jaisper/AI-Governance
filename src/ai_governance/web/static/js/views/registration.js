// Skærm 2: registrering – spørgeskemaet pr. område, svar, bekræftelse og gemmekø.

import { S, api, esc, html, main, raw, toast } from "../core.js";
import { AREA_ORDER, FACTS, RISK, SECTOR_FLAGS, SOURCE, areaChip, bar, destChip, factShown, tierBadge } from "../labels.js";
import { gq } from "./guide.js";
import { systemShell } from "./shell.js";

// ------------------------------------------------------------------ 2. registrering
export function viewRegistration(sectionId) {
  const st = S.state;
  const sections = S.meta.sections;
  const sec = sections.find((s) => s.id === sectionId) || sections.find((s) => !st.sections.find((x) => x.id === s.id).complete) || sections[0];
  const changed = S.section !== sec.id;
  S.section = sec.id;
  renderRegistration();
  if (changed) window.scrollTo(0, 0);   // nyt trin: start fra toppen af siden
}

export function renderRegistration() {
  const st = S.state;
  const sections = S.meta.sections;
  const sec = sections.find((s) => s.id === S.section);
  const idx = sections.indexOf(sec);
  const secState = Object.fromEntries(st.sections.map((s) => [s.id, s]));
  const qs = S.meta.questions.filter((q) => q.section === sec.id && st.applicable.includes(q.id));
  const next = sections[idx + 1];
  const prev = sections[idx - 1];
  const missing = st.missing_required.length + st.sections.reduce((n, s) => n + s.unconfirmed.length, 0);

  const stepsNav = html`
    <nav class="card steps" aria-label="Trin i registreringen">
      ${sections.map((s, i) => {
        const ss = secState[s.id];
        const cls = [s.id === sec.id ? "active" : "", ss.complete ? "complete" : ss.unconfirmed.length ? "attention" : ""].join(" ");
        return html`<a href="#/system/${st.system.id}/registrering/${s.id}" class="${cls}">
          <span class="ic">${ss.complete ? "✓" : ss.unconfirmed.length ? "!" : i + 1}</span>
          <span><div class="st">${s.title}</div>
            <div class="sm">${s.informs.map((a) => html`<span class="areadot area-${a}" title="${S.meta.areas[a].label}"></span>`)}
              <span>${ss.answered}/${ss.required} påkrævede</span></div></span></a>`;
      })}
      <div class="steps-foot">
        <div class="row small" style="justify-content:space-between"><span class="muted">Samlet</span><b>${Math.round(st.completeness * 100)}%</b></div>
        ${bar(st.completeness, st.completeness >= 1)}
      </div>
    </nav>`;

  const lookup = sec.id === "basis" ? html`
    <div class="lookup">
      <div class="row"><span class="chip t-servicenow">ServiceNow</span><b class="small">Findes systemet allerede i CMDB? Hent oplysningerne i stedet for at taste dem.</b>${gq("registrering/hent-data-fra-servicenow", "Hentede svar skal bekræftes")}</div>
      <form class="row" style="margin-top:10px" data-form="lookup">
        <input name="q" placeholder="Søg på navn eller sys_id" aria-label="Søg i ServiceNow" value="${S.lookupQ || ""}">
        <button class="btn btn-sm" type="submit">Søg</button>
      </form>
      ${S.lookupErr ? html`<div class="errbox">${S.lookupErr}</div>` : ""}
      ${S.lookupHits ? html`<ul>${S.lookupHits.length ? S.lookupHits.map((h) => html`<li><div><b>${h.name}</b><div class="tiny muted">${h.owner || ""} ${h.ref}</div></div><span class="spacer"></span>
        <button class="btn btn-sm" data-action="prefill" data-system="servicenow" data-ref="${h.ref}">Brug</button></li>`) : html`<li class="muted small">Ingen match – udfyld manuelt nedenfor.</li>`}</ul>` : ""}
    </div>` : "";

  main().innerHTML = systemShell("registrering", html`
    <div class="reg">
      ${stepsNav}
      <section class="card" aria-labelledby="sec-title">
        <div class="sec-head">
          <div class="tiny muted" style="font-weight:650;text-transform:uppercase;letter-spacing:.05em">Trin ${idx + 1} af ${sections.length}</div>
          <h2 id="sec-title">${sec.title}</h2>
          <p>${sec.description}</p>
          <div class="q-meta" style="margin:10px 0 0">${sec.informs.map((a) => areaChip(a, false))}</div>
        </div>
        ${lookup}
        ${qs.map(renderQuestion)}
        <div class="sec-foot">
          ${prev ? html`<a class="btn btn-ghost" href="#/system/${st.system.id}/registrering/${prev.id}">← ${prev.title}</a>` : ""}
          <span class="spacer"></span>
          ${next ? html`<a class="btn btn-primary" href="#/system/${st.system.id}/registrering/${next.id}">Næste: ${next.title} →</a>`
            : missing ? html`<span class="small muted">${missing} svar mangler eller skal bekræftes</span><a class="btn" href="#/system/${st.system.id}/vurdering">Se foreløbig vurdering</a>`
            : html`<a class="btn btn-primary" href="#/system/${st.system.id}/vurdering">Se vurdering →</a>`}
        </div>
      </section>
      ${renderPanel()}
    </div>`).s;
  S.appeared.clear();
  S.justSaved = null;
}

function renderQuestion(q) {
  const a = S.state.system.answers[q.id];
  const v = a?.value;
  const err = S.errors[q.id];
  const unconfirmed = a && !a.confirmed;
  const name = `q-${q.id}`;
  let input;
  if (q.type === "text") {
    input = html`<input class="text" id="${name}" ${q.help ? raw(`aria-describedby="${name}-hint"`) : ""} data-q="${q.id}" value="${v ?? ""}" autocomplete="off">`;
  } else if (q.type === "longtext") {
    input = html`<textarea class="text" id="${name}" ${q.help ? raw(`aria-describedby="${name}-hint"`) : ""} data-q="${q.id}">${v ?? ""}</textarea>`;
  } else if (q.type === "bool") {
    input = html`<div class="seg" role="group" aria-labelledby="${name}-l">
      <button type="button" data-action="set-bool" data-q="${q.id}" data-v="true" aria-pressed="${v === true}">Ja</button>
      <button type="button" data-action="set-bool" data-q="${q.id}" data-v="false" aria-pressed="${v === false}">Nej</button></div>`;
  } else {
    const multi = q.type === "multichoice";
    const opts = Object.entries(q.options);
    const sel = multi ? new Set(v || []) : new Set(v != null ? [v] : []);
    if (!multi && opts.length <= 3) {
      input = html`<div class="seg" role="group" aria-labelledby="${name}-l">${opts.map(([k, l]) =>
        html`<button type="button" data-action="set-choice" data-q="${q.id}" data-v="${k}" aria-pressed="${sel.has(k)}" ${q.option_help?.[k] ? raw(`title="${esc(q.option_help[k])}"`) : ""}>${l}</button>`)}</div>
        ${opts.some(([k]) => q.option_help?.[k]) ? html`<div class="tiny muted" style="margin-top:4px">${opts.filter(([k]) => q.option_help?.[k]).map(([k, l]) => `${l}: ${q.option_help[k]}`).join(" · ")}</div>` : ""}`;
    } else {
      input = html`<div class="opts" role="group" aria-labelledby="${name}-l">${opts.map(([k, l]) => html`
        <label class="opt ${sel.has(k) ? "on" : ""} ${q.id === "prohibited_practices" && k !== "none" ? "danger" : ""}">
          <input type="${multi ? "checkbox" : "radio"}" name="${name}" data-q="${q.id}" data-opt="${k}" ${sel.has(k) ? raw("checked") : ""}>
          <span>${l}${q.option_help?.[k] ? html`<small class="opt-help">${q.option_help[k]}</small>` : ""}</span></label>`)}</div>`;
    }
  }
  const open = !!S.help?.[q.id];
  const dests = q.destinations.map((d) => S.meta.targets[d]?.label || d);
  return html`
    <div class="q ${unconfirmed ? "unconfirmed" : ""} ${err ? "error" : ""} ${S.appeared.has(q.id) ? "appear" : ""}" data-qwrap="${q.id}">
      <div class="q-tools">
        ${S.justSaved === q.id ? html`<span class="saved">✓ Gemt</span>` : ""}
        ${a && !q.required ? html`<button class="linkbtn tiny" data-action="clear" data-q="${q.id}">Ryd</button>` : ""}
      </div>
      <label class="q-label" id="${name}-l" for="${name}">${q.text}${q.required ? html`<span class="req" title="Påkrævet">*</span>` : ""}</label>
      <div class="q-meta">
        ${q.informs.map((x) => areaChip(x))}
        ${q.destinations.length ? q.destinations.map(destChip) : html`<span class="chip chip-dest t-governance_store" title="Opbevares kun i governance-store">Kun governance-store</span>`}
        <button class="linkbtn tiny" data-action="toggle-help" data-q="${q.id}" aria-expanded="${open}" aria-controls="${name}-why">${open ? "Skjul" : "Hvorfor spørger vi?"}</button>
      </div>
      ${q.help ? html`<div class="q-hint" id="${name}-hint">${q.help}</div>` : ""}
      ${open ? html`<div class="q-help" id="${name}-why">
        ${q.why ? html`<p>${q.why}</p>` : ""}
        <p class="tiny">${q.reference ? html`<span class="ref">${q.reference}</span> ` : ""}Indgår i ${q.informs.map((x) => S.meta.areas[x].label).join(", ")}${dests.length ? ` · sendes til ${dests.join(", ")}` : " · opbevares kun i governance-store"}.</p>
        ${q.guide ? html`<p class="tiny"><a href="#/guide/${q.guide}">Læs mere i vejledningen →</a></p>` : ""}
      </div>` : ""}
      ${input}
      ${err ? html`<div class="q-err" role="alert">${err}</div>` : ""}
      ${a?.source === "fasttrack" && !unconfirmed ? html`<div class="q-ft"><span class="pill pill-ft">Fasttrack</span> ${a.note || "Udfyldt af fasttracket."}</div>` : ""}
      ${unconfirmed ? html`<div class="q-src">⚠ ${a.source === "agent_inferred" ? "Foreslået af assistenten" : `Hentet fra ${SOURCE[a.source] || a.source}`} – kontrollér og bekræft.
        <button class="btn btn-sm" data-action="confirm" data-q="${q.id}">Bekræft</button></div>` : ""}
    </div>`;
}

function areaPending(area) {
  const st = S.state;
  return S.meta.questions.filter((q) => q.required && q.informs.includes(area) && st.applicable.includes(q.id) &&
    (!st.system.answers[q.id] || !st.system.answers[q.id].confirmed)).length;
}

function renderPanel() {
  const c = S.state.classification;
  const facts = c?.facts || {};
  const pf = S.prev?.classification?.facts || {};
  const changed = (k) => S.prev && JSON.stringify(pf[k]) !== JSON.stringify(facts[k]);
  const risk = facts["ai_act.risk_class"];
  const aiPending = areaPending("ai_act");
  const riskReason = c?.rationale.find((r) => r.fact === "ai_act.risk_class");
  const hasRiskInputs = S.state.system.answers.use_cases && S.state.system.answers.prohibited_practices;
  const counts = Object.fromEntries(AREA_ORDER.map((a) => [a, S.state.obligations.filter((o) => o.area === a).length]));

  return html`
    <aside class="panel" aria-label="Regulatorisk billede" aria-live="polite">
      ${hasRiskInputs && risk ? html`
        <div class="riskcard risk-${risk} ${changed("ai_act.risk_class") ? "flash" : ""}">
          <div class="k">EU AI Act ${aiPending ? "· foreløbig" : ""}</div>
          <div class="v">${RISK[risk].long}</div>
          <p>${riskReason?.reason || RISK[risk].text}</p>
        </div>` : html`
        <div class="riskcard pending">
          <div class="k muted">EU AI Act</div>
          <div class="v" style="font-size:17px">Risikoklasse afventer</div>
          <p class="muted">Udfyld <b>Anvendelse og påvirkning</b> for at se klassifikationen.</p>
        </div>`}
      <div class="card" style="margin-top:12px">
        <div class="card-head"><h3>Regulatorisk billede</h3><span class="spacer"></span>
          ${c ? html`<span class="row small muted">Niveau ${tierBadge(c.governance_tier)}</span>` : ""}</div>
        ${["ai_act", "dora", "gdpr"].map((a) => {
          const pending = areaPending(a);
          return html`<div class="area-block">
            <h4>${areaChip(a, false)}<span class="spacer"></span>${pending ? html`<span class="pill pill-warn">${pending} svar mangler</span>` : html`<span class="pill pill-ok">Afklaret</span>`}</h4>
            <dl class="kv">${FACTS[a].filter(([k]) => k !== "ai_act.risk_class").map(([k, l]) =>
              html`<dt>${l}</dt><dd class="${changed(k) ? "flash" : ""}">${factShown(k, facts, S.state)}</dd>`)}</dl></div>`;
        })}
        <div class="area-block">
          <h4>${areaChip("sector", false)}</h4>
          ${(() => { const on = SECTOR_FLAGS.filter(([k]) => facts[k]); return on.length
            ? html`<div class="row">${on.map(([k, l]) => html`<span class="pill ${changed(k) ? "flash" : ""}">${l}</span>`)}</div>`
            : html`<p class="small muted">Ingen sektorspecifikke regler aktiveret endnu.</p>`; })()}
        </div>
        <div class="area-block">
          <h4>Gældende krav <span class="spacer"></span><b>${S.state.obligations.length}</b></h4>
          <div class="row">${AREA_ORDER.filter((a) => counts[a]).map((a) => html`<span class="chip area-${a}">${S.meta.areas[a].short} ${counts[a]}</span>`)}</div>
        </div>
      </div>
      ${c?.open_points.length ? html`<div class="card card-pad" style="margin-top:12px"><h3>Åbne punkter ${gq("faq/hvorfor-giver-ved-ikke-strengere-krav", "Hvorfor giver \"ved ikke\" strengere krav?")}</h3>
        <ul class="open-points">${c.open_points.map((p) => html`<li class="${p.startsWith("FORBUDT") ? "bad" : ""}">${p}</li>`)}</ul></div>` : ""}
    </aside>`;
}

// Gem-kald serialiseres, så et hurtigt klik efter en tekstændring ikke giver forældet tilstand
let saveQueue = Promise.resolve();
export function saveAnswers(answers, opts = {}) {
  saveQueue = saveQueue.then(() => doSave(answers, opts));
  return saveQueue;
}
async function doSave(answers, { focusId } = {}) {
  const before = new Set(S.state.applicable);
  const qid = Object.keys(answers)[0];
  try {
    const res = await api(`/api/systems/${S.sid}/answers`, { method: "PATCH", body: { answers } });
    S.prev = S.state;
    S.state = res;
    for (const k of Object.keys(answers)) delete S.errors[k];
    for (const e of res.errors) { const [k, ...rest] = e.split(": "); S.errors[k] = rest.join(": ") || e; }
    res.applicable.filter((id) => !before.has(id)).forEach((id) => S.appeared.add(id));
    if (!res.errors.length) S.justSaved = qid;
  } catch (e) {
    toast(e.message, true);
  }
  rerenderKeepingFocus(focusId);
}

export function rerenderKeepingFocus(focusId) {
  const active = document.activeElement;
  const id = focusId || active?.id;
  const sel = active && "selectionStart" in active ? [active.selectionStart, active.selectionEnd] : null;
  const scroll = window.scrollY;
  renderRegistration();
  window.scrollTo(0, scroll);
  const el = id && document.getElementById(id);
  if (el) { el.focus({ preventScroll: true }); if (sel && el.setSelectionRange) try { el.setSelectionRange(...sel); } catch { } }
}

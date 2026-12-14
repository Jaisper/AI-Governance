// Assistenten (Claude) i sideskuffen under registreringen. Assistenten kan ikke bekræfte svar (specs/018).

import { $, S, api, html, raw } from "../core.js";
import { renderRegistration } from "./registration.js";

// ------------------------------------------------------------------ assistent
export function openDrawer() {
  const d = $("#drawer");
  d.hidden = false;
  renderDrawer();
  if (!S.chat.length) sendChat(null);
  setTimeout(() => $("#chat-input")?.focus(), 50);
}
export function closeDrawer() { const d = $("#drawer"); if (d) d.hidden = true; }
function renderDrawer() {
  const d = $("#drawer");
  if (d.hidden) return;
  d.innerHTML = html`
    <div class="dh"><b>✦ Assistent</b><span class="tiny" style="opacity:.75">Claude · registrerer svar i formularen</span><span class="spacer"></span>
      <button class="btn btn-ghost btn-sm" data-action="close-assistant" aria-label="Luk">✕</button></div>
    <div class="msgs" id="msgs">
      <div class="msg sys">Assistenten stiller spørgsmål, slår op i ServiceNow/ARIS og udfylder formularen. Klassifikationen beregnes altid af systemets regler.</div>
      ${S.chat.map((m) => html`<div class="msg ${m.who}">${m.text}</div>`)}
      ${S.chatBusy ? html`<div class="typing">Assistenten arbejder…</div>` : ""}
    </div>
    <form class="composer" data-form="chat">
      <textarea id="chat-input" name="m" placeholder="Skriv til assistenten…" aria-label="Besked" ${S.chatBusy ? raw("disabled") : ""}></textarea>
      <button class="btn btn-primary" type="submit" ${S.chatBusy ? raw("disabled") : ""}>Send</button>
    </form>`.s;
  const m = $("#msgs");
  m.scrollTop = m.scrollHeight;
}
export async function sendChat(text) {
  if (text) S.chat.push({ who: "u", text });
  S.chatBusy = true;
  renderDrawer();
  try {
    const res = await api(`/api/systems/${S.sid}/chat`, { method: "POST", body: text ? { message: text } : {} });
    res.replies.forEach((r) => S.chat.push({ who: "a", text: r }));
    S.prev = S.state;
    S.state = res.state;
    if (location.hash.includes("/registrering")) renderRegistration();
  } catch (e) {
    S.chat.push({ who: "sys", text: e.status === 503 ? `Assistenten er ikke tilgængelig i dette miljø: ${e.message}\nDu kan udfylde formularen direkte.` : e.message });
  }
  S.chatBusy = false;
  renderDrawer();
  $("#chat-input")?.focus();
}

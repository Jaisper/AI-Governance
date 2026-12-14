// Handlinger på tværs af skærme: nyt system og arkivering.

import { S, api, confirmModal, html, toast } from "../core.js";
import { chooseRegistration } from "./fasttrack.js";

export async function archiveSystem() {
  const st = S.state;
  const refs = Object.entries(st.system.external_refs || {});
  const reason = await confirmModal({
    title: `Slet/arkivér „${st.system.name}“?`,
    danger: true,
    ok: "Arkivér",
    body: html`<p>Systemet fjernes fra inventaret, nøgletal og krav og bliver skrivebeskyttet.
        Svar, klassifikation og revisionsspor <b>bevares</b> (revisionssporet må aldrig slettes), og systemet kan gendannes.</p>
      ${refs.length ? html`<div class="banner banner-warn" style="margin:12px 0 0">
        <span>Systemet er synkroniseret til ${refs.map(([t]) => S.meta.targets[t]?.label || t).join(", ")}.
          Posterne dér lukkes ikke automatisk – luk eller markér dem som udfaset i hvert system.</span></div>` : ""}`,
    input: { label: "Begrundelse (registreres i revisionssporet)", placeholder: "Fx oprettet ved en fejl, dublet, projekt stoppet…", required: "Angiv en begrundelse" },
  });
  if (!reason) return;
  try {
    await api(`/api/systems/${S.sid}/archive`, { method: "POST", body: { confirm: true, reason } });
    toast(`${st.system.name} er arkiveret`);
    S.state = null;
    location.hash = "#/";
  } catch (e) { toast(e.message, true); }
}
// ------------------------------------------------------------------ handlinger
export async function newSystem() {
  const choice = await chooseRegistration();
  if (!choice) return;
  if (choice !== "full") { location.hash = `#/fasttrack/${choice}`; return; }
  const st = await api("/api/systems", { method: "POST" });
  S.sid = st.system.id;
  S.state = st;
  S.prev = null; S.errors = {}; S.chat = []; S.lookupHits = null; S.lookupErr = null;
  location.hash = `#/system/${st.system.id}/registrering/basis`;
}

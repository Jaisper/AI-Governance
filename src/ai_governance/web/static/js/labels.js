// Ordbog: danske etiketter for koder fra API'et og visning af fakta (risikoklasse, roller, kilder, fakta-grupper).

import { S, html } from "./core.js";

// ------------------------------------------------------------------ ordbog
export const RISK = {
  prohibited: { label: "Forbudt", long: "Forbudt AI-praksis", phrase: "forbudt AI-praksis", text: "Systemet må ikke anvendes (AI Act art. 5)." },
  high: { label: "Højrisiko", long: "Højrisiko-AI", phrase: "højrisiko-AI", text: "Omfattet af bilag III – fulde krav til risikostyring, data, tilsyn og dokumentation." },
  limited: { label: "Begrænset risiko", long: "Begrænset risiko", phrase: "AI med begrænset risiko", text: "Gennemsigtighedsforpligtelser efter art. 50." },
  minimal: { label: "Minimal risiko", long: "Minimal risiko", phrase: "AI med minimal risiko", text: "Ingen særlige AI Act-krav ud over AI-færdigheder (art. 4)." },
  undetermined: { label: "Ikke fastlagt", long: "Risikoklasse ikke fastlagt", phrase: "ikke fastlagt – der mangler svar", text: "Forbudte praksisser og anvendelsesområder skal besvares, før risikoklassen kan fastlægges. Indtil da gælder governance-niveau 1." },
  out_of_scope: { label: "Ikke AI", long: "Ikke et AI-system", phrase: "ikke et AI-system", text: "Uden for AI Act – men stadig et IKT-aktiv efter DORA." },
};
export const ROLE = { provider_and_deployer: "Udbyder og idriftsætter", deployer: "Idriftsætter", "n/a": "–" };
export const ROLES = { provider: "Udbyder", deployer: "Idriftsætter", downstream_provider: "Downstream-udbyder", gpai_provider: "GPAI-udbyder" };
// specs/011: vurderingens status, kildetype og anvendelsestidspunkt
export const CSTATUS = {
  complete: { label: "Fuldstændig", cls: "pill-ok", text: "Alle afgørende svar er givet, og der er ingen åbne juridiske punkter." },
  pending_answers: { label: "Afventer svar", cls: "pill-warn", text: "Der mangler afgørende svar – vurderingen bygger på forsigtige antagelser." },
  pending_legal_review: { label: "Afventer juridisk vurdering", cls: "pill-warn", text: "Et eller flere punkter skal vurderes af Legal/Compliance eller DPO." },
  inconsistent: { label: "Modstridende svar", cls: "pill-bad", text: "Svarene modsiger hinanden. Godkendelser og synkronisering er blokeret, indtil de er rettet." },
};
export const SOURCE_TYPE = { binding_eu: "EU-ret", binding_dk: "Dansk ret", supervisory: "Tilsynspraksis", supervisory_by_analogy: "Tilsynspraksis (analogt)",
  internal_policy: "Intern politik", internal_interpretation: "Intern fortolkning" };
export const DPIA_ST = { not_relevant: "Ikke relevant", required: "Påkrævet", required_pending_answers: "Påkrævet, indtil spørgsmål er besvaret", decided_required: "Påkrævet (beslutning)",
  decided_not_required: "Ikke påkrævet (beslutning)", pending_controller_decision: "Afventer beslutning", required_by_policy: "Påkrævet (intern politik)" };
export const ASSESSMENT = { not_relevant: "Ikke relevant", required: "Påkrævet efter loven (art. 35(3) eller Datatilsynets liste)",
  presumed_required: "Formodes påkrævet (to eller flere EDPB-kriterier)", judgement_required: "Kræver vurdering", not_indicated: "Ikke indikeret" };
export const STATUS = { open: "Åben", in_progress: "I gang", implemented: "Implementeret", not_applicable: "Ikke relevant" };
export const SYNC = { never: "Ikke synkroniseret", current: "Ajour", changed: "Ændret siden sidste sync" };
export const SOURCE = { user: "Bruger", fasttrack: "Fasttrack", import: "Import", servicenow: "ServiceNow", aris: "ARIS", decision_focus: "Decision Focus", agent: "Assistent – brugerens svar", agent_inferred: "Assistent" };
export const LIFECYCLE = { idea: "Idé", development: "Udvikling", pilot: "Pilot", production: "Produktion", retired: "Udfaset" };
export const AREA_ORDER = ["ai_act", "dora", "gdpr", "sector"];
export const AREA_DESC = {
  ai_act: "Risikoklasse, rolle og AI-specifikke krav",
  dora: "IKT-risiko, kritiske funktioner og leverandører",
  gdpr: "Personoplysninger, DPIA og automatiske afgørelser",
  sector: "Solvens II, EIOPA, IDD, forsikringsaftaleloven, hvidvask",
};
export const FACTS = {
  ai_act: [["ai_act.risk_class", "Risikoklasse"], ["ai_act.role", "Rolle"], ["ai_act.uses_gpai", "Bygger på GPAI-model"], ["ai_act.transparency_obligation", "Gennemsigtighedspligt"]],
  dora: [["dora.supports_cif", "Kritisk/vigtig funktion"], ["dora.third_party", "IKT-tredjepart"]],
  gdpr: [["gdpr.personal_data", "Personoplysninger"], ["gdpr.art22", "Automatisk afgørelse (art. 22)"], ["gdpr.dpia_required", "DPIA påkrævet"]],
};
export const SECTOR_FLAGS = [
  ["use.underwriting", "Tegning/prisfastsættelse (fair pricing)"], ["pen.life_health_cover", "Liv-/sundhedsdækning (bilag III 5c)"],
  ["dk.fal3a_risk", "Arvelige egenskaber (FAL § 3 a)"], ["use.claims", "Skadesbehandling (TAE/sundhed)"],
  ["use.pension_advice", "Pensionsrådgivning (IDD)"], ["sii.provisions_impact", "Påvirker hensættelser (aktuarfunktion)"],
  ["use.investment", "Investering (prudent person)"], ["use.aml", "Hvidvask"], ["use.marketing", "Målretning (IDD POG)"],
  ["use.hr", "HR/medarbejdere"], ["fin.decision_model", "Beslutningsmodel (modelrisiko, ORSA)"],
];
export const FACT_LABEL = Object.fromEntries([...Object.values(FACTS).flat(), ...SECTOR_FLAGS,
  ["ai_act.in_scope", "AI-system (art. 3)"], ["ai_act.scope_review_needed", "Scope-afklaring nødvendig"], ["ai_act.is_provider", "Udbyder"],
  ["ai_act.is_deployer", "Idriftsætter"], ["ai_act.gpai_provider", "Udbyder af GPAI-model"], ["ai_act.art6_3_derogation", "Undtagelse art. 6(3)"],
  ["dora.in_scope", "Omfattet af DORA"]]);

function factValue(key, facts) {
  const v = facts?.[key];
  if (key === "ai_act.risk_class") return RISK[v]?.label ?? "–";
  if (key === "ai_act.role") return ROLE[v] ?? "–";
  if (key === "gdpr.dpia_required" && facts["gdpr.dpia_status"]) return DPIA_ST[facts["gdpr.dpia_status"]] ?? (v ? "Ja" : "Nej");
  if (key === "dora.supports_cif" && facts["dora.cif_unknown"]) return "Uafklaret";
  if (v === true) return "Ja";
  if (v === false) return "Nej";
  return v == null ? "–" : String(v);
}
// Fakta, der bygger på ubesvarede spørgsmål, er antagelser (specs/009) – de må ikke ligne svar.
// Strenge antagelser vises som "Ja · antaget"; øvrige standardværdier som "–" (afventer svar).
const FACT_DEPS = {
  "ai_act.role": ["sourcing", "modifies_purchased_system", "markets_under_own_name"],
  "ai_act.uses_gpai": ["uses_gpai"],
  "ai_act.transparency_obligation": ["interacts_with_persons", "generates_content"],
  "dora.supports_cif": ["supports_critical_function"],
  "dora.third_party": ["sourcing", "external_services"],
  "gdpr.personal_data": ["personal_data"],
  "gdpr.art22": ["affects_natural_persons", "decision_role", "legal_or_similar_effect"],
  "gdpr.dpia_required": ["personal_data", "special_categories", "special_data_types", "data_subjects", "data_subject_count", "technology_maturity",
    "share_of_customer_base", "processing_duration", "location_data", "breach_physical_harm", "minors_affected", "data_combination"],
};
export function factMissing(key, st) {
  const deps = FACT_DEPS[key] || [];
  return deps.filter((q) => (st.applicable || []).includes(q) && !st.system.answers[q]);
}
export function factShown(key, facts, st) {
  const v = factValue(key, facts);
  if (!st || !factMissing(key, st).length) return v;
  if (key === "dora.supports_cif" && facts["dora.cif_unknown"]) return v;   // "Uafklaret" siger det selv
  if (facts?.[key] === true)
    return html`${v} <span class="pill pill-assumed" title="Ikke besvaret endnu – den strengeste fortolkning antages, til spørgsmålet er besvaret">antaget</span>`;
  return html`<span class="muted" title="Afventer svar">–</span>`;
}
export const areaChip = (a, short = true) => html`<span class="chip area-${a}">${short ? S.meta.areas[a].short : S.meta.areas[a].label}</span>`;
export const destChip = (t) => html`<span class="chip chip-dest t-${t}">${S.meta.targets[t].label}</span>`;
export const riskBadge = (r) => r ? html`<span class="chip solid badge-risk risk-${r}">${RISK[r]?.label ?? r}</span>` : html`<span class="pill">Ikke vurderet</span>`;
export const tierBadge = (t) => t ? html`<span class="tier tier-${t}" title="Governance-niveau ${t}">${t}</span>` : html`<span class="muted">–</span>`;
export const bar = (frac, ok) => html`<div class="bar ${ok ? "ok" : ""}"><span style="width:${Math.round((frac || 0) * 100)}%"></span></div>`;
export const fmtTime = (iso) => iso ? new Date(iso).toLocaleString("da-DK", { dateStyle: "short", timeStyle: "short" }) : "";

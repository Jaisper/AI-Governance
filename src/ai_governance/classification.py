"""Deterministisk klassifikation af et AI-system.

Klassifikationen er bevidst regelbaseret (ikke LLM-baseret): samme svar giver altid samme resultat,
og hver konklusion har en begrundelse med henvisning til retsgrundlaget. Agenten forklarer og
indsamler – den beslutter ikke.

Ved manglende eller usikre svar vælges den konservative tolkning, og der oprettes et åbent punkt.
"""
from __future__ import annotations

from typing import Any

from . import knowledge
from .conditions import evaluate
from .dpia import context as answer_context
from .dpia import screen as dpia_screen
from .models import Classification, Rationale

ANNEX_III = {
    # anvendelsesområde -> (bilag III-punkt, beskrivelse)
    # "underwriting_life_health" (5c) afledes særskilt ud fra dækninger – se _annex_iii().
    "recruitment_hr": ("4a", "Rekruttering og udvælgelse"),
    "employee_monitoring": ("4b", "Beslutninger om arbejdsforhold, opgavefordeling og overvågning"),
    "remote_biometric_id": ("1a", "Biometrisk fjernidentifikation"),
    "emotion_recognition": ("1c", "Følelsesgenkendelse"),
}

AI_TECHNIQUES = {"machine_learning", "deep_learning", "generative_llm"}

# Dækninger, der er liv- eller sundhedsforsikring i bilag III pkt. 5(c)'s forstand (alt undtagen ren opsparing).
RISK_COVERS = {"death", "disability", "critical_illness", "health", "premium_waiver"}
CLAIMS_USES = {"claims_disability", "claims_health"}


def _as_list(v: Any) -> list:
    if v is None:
        return []
    return list(v) if isinstance(v, (list, tuple, set)) else [v]


def classify(answers: dict[str, Any]) -> Classification:
    facts: dict[str, Any] = {}
    why: list[Rationale] = []
    open_points: list[str] = []

    def setf(name: str, value: Any, reason: str, ref: str | None = None) -> None:
        facts[name] = value
        why.append(Rationale(fact=name, value=value, reason=reason, reference=ref))

    use_cases = set(_as_list(answers.get("use_cases")))
    techniques = set(_as_list(answers.get("techniques")))
    prohibited = set(_as_list(answers.get("prohibited_practices"))) - {"none"}
    rules = knowledge.classification_rules()
    gating_missing = [q for q in rules["risk_gating"] if not _as_list(answers.get(q))]

    # ---------------- AI Act: scope ----------------
    if not techniques:
        setf("ai_act.in_scope", True, "Teknik ikke oplyst – behandles konservativt som AI-system.", "Art. 3(1)")
        setf("ai_act.scope_review_needed", True, "Teknik skal afklares.", "Art. 3(1)")
        open_points.append("Teknik er ikke oplyst (techniques).")
    elif techniques & AI_TECHNIQUES:
        setf("ai_act.in_scope", True, "Systemet anvender maskinlæring/generativ AI, der udleder output fra input.", "Art. 3(1)")
        setf("ai_act.scope_review_needed", False, "Entydigt AI-system.", "Art. 3(1)")
    elif techniques <= {"rules_only"}:
        setf("ai_act.in_scope", False, "Udelukkende manuelt definerede regler – falder uden for AI-systemdefinitionen.", "Art. 3(1), betragtning 12")
        setf("ai_act.scope_review_needed", False, "Entydigt uden for scope.", "Art. 3(1)")
    else:
        setf("ai_act.in_scope", True, "Klassisk statistik/optimering – grænsetilfælde; behandles konservativt som AI-system indtil afklaring.", "Art. 3(1); Kommissionens retningslinjer om AI-systemdefinitionen")
        setf("ai_act.scope_review_needed", True, "Grænsetilfælde kræver juridisk afklaring.", "Art. 3(1)")

    in_scope = facts["ai_act.in_scope"]

    # ---------------- AI Act: rolle ----------------
    sourcing = answers.get("sourcing")
    is_provider = bool(
        sourcing in ("in_house", "open_source")
        or answers.get("modifies_purchased_system")
        or answers.get("markets_under_own_name")
    )
    setf("ai_act.is_provider", is_provider and in_scope,
         "Udviklet/væsentligt ændret internt eller udbudt under eget navn." if is_provider else "Anskaffet uden væsentlige ændringer.",
         "Art. 3(3), art. 25")
    setf("ai_act.is_deployer", in_scope, "Virksomheden anvender systemet under egen myndighed.", "Art. 3(4)")
    role = "provider_and_deployer" if facts["ai_act.is_provider"] else ("deployer" if in_scope else "n/a")
    facts["ai_act.role"] = role

    # ---------------- AI Act: GPAI ----------------
    setf("ai_act.uses_gpai", bool(answers.get("uses_gpai")) and in_scope, "Bygger på general-purpose AI-model." if answers.get("uses_gpai") else "Ingen GPAI-model.", "Art. 3(63)")
    setf("ai_act.gpai_provider", bool(answers.get("develops_gpai")), "Udvikler selv GPAI-model til andre." if answers.get("develops_gpai") else "Udvikler ikke GPAI-model.", "Art. 53")

    # ---------------- AI Act: risikoklasse ----------------
    annex = [ANNEX_III[u][0] for u in sorted(use_cases) if u in ANNEX_III]
    lines = answers.get("insurance_lines")
    if "underwriting_life_health" in use_cases:
        covers = set(_as_list(lines)) & RISK_COVERS
        if lines is None:
            annex.append("5c")
            setf("pen.life_health_cover", True, "Dækninger ikke oplyst – tegning behandles konservativt som liv-/sundhedsforsikring.", "AI Act bilag III pkt. 5(c)")
            open_points.append("Dækninger ved tegning er ikke oplyst (insurance_lines) – bilag III 5(c) antaget.")
        elif covers:
            annex.append("5c")
            setf("pen.life_health_cover", True, f"Risikovurdering/prisfastsættelse af dækninger: {', '.join(sorted(covers))}.", "AI Act bilag III pkt. 5(c)")
        else:
            setf("pen.life_health_cover", False, "Tegning omfatter kun ren opsparing uden risikodækning – ikke liv-/sundhedsforsikring i bilag III's forstand.", "AI Act bilag III pkt. 5(c)")
    else:
        facts["pen.life_health_cover"] = False
    annex = sorted(annex)
    facts["ai_act.annex_iii"] = annex
    derogation_opts = set(_as_list(answers.get("annex_iii_derogation"))) - {"none"}
    profiling = answers.get("profiling")
    ip = rules["inherent_profiling"]
    inherent = sorted(set(annex) & set(ip["annex"]))
    if inherent:
        setf("ai_act.inherent_profiling", True, f"Bilag III pkt. {', '.join(inherent)}: {ip['reason']}", ip["reference"])
        if profiling is False:
            open_points.append(f"Svaret 'ingen profilering' er tilsidesat: bilag III pkt. {', '.join(inherent)} er i sig selv "
                               "profilering, så art. 6(3)-undtagelsen kan ikke anvendes.")
        profiling = True
    elif profiling is None and annex:
        open_points.append("Profilering er ikke oplyst – undtagelse efter art. 6(3) kan ikke vurderes.")

    # Art. 6(3)-(4) er udbyderens vurdering: en idriftsætter kan kun støtte sig på leverandørens dokumentation.
    provider_doc = answers.get("provider_art6_4")
    derogation_possible = bool(annex and derogation_opts and profiling is False)
    if derogation_possible and not facts["ai_act.is_provider"] and provider_doc is not True:
        derogation_possible = False
        open_points.append("Art. 6(3)-undtagelsen er udbyderens vurdering: leverandørens dokumenterede vurdering (art. 6(4)) "
                           "og registrering i EU-databasen (art. 49(2)) foreligger ikke – systemet behandles som højrisiko.")

    # Krydstjek af anvendelsen mod forbuddene i art. 5 (knowledge/rules/classification.yaml)
    ctx = answer_context(facts, answers)
    crosscheck_hits = []
    for rule in rules.get("prohibition_crosschecks", []):
        if evaluate(rule["when"], ctx):
            if rule.get("exception") and evaluate(rule["exception"], ctx):
                open_points.append(rule["exception_open_point"])
            else:
                crosscheck_hits.append(rule)

    derogation = False
    if not in_scope:
        risk = "out_of_scope"
        reason, ref = "Ikke et AI-system.", "Art. 3(1)"
    elif prohibited:
        risk = "prohibited"
        reason, ref = f"Forbudt praksis angivet: {', '.join(sorted(prohibited))}.", "Art. 5"
    elif crosscheck_hits:
        risk = "prohibited"
        reason = " ".join(r["reason"] for r in crosscheck_hits)
        ref = "; ".join(r["reference"] for r in crosscheck_hits)
    elif gating_missing:
        risk = "undetermined"
        reason = "Risikoklassen kan ikke fastlægges, før forbudte praksisser og anvendelsesområder er besvaret."
        ref = "Art. 5, art. 6"
        open_points.append("Risikoklassen er ikke fastlagt – besvar forbudte praksisser og anvendelsesområder.")
    elif annex:
        if derogation_possible:
            derogation = True
            risk = "limited" if _transparency(answers) else "minimal"
            reason = f"Bilag III ({', '.join(annex)}), men art. 6(3)-betingelse opfyldt ({', '.join(sorted(derogation_opts))}) og ingen profilering. Skal dokumenteres."
            ref = "Art. 6(3)-(4)"
        else:
            risk = "high"
            reason = f"Anvendelse omfattet af bilag III pkt. {', '.join(annex)}."
            if "5c" in annex:
                reason += " Helbreds-/risikovurdering ved tegning af liv-, TAE-, kritisk sygdom- eller sundhedsdækning."
            if inherent:
                reason += " Anvendelsen er i sig selv profilering – art. 6(3)-undtagelsen kan ikke anvendes."
            elif profiling:
                reason += " Systemet profilerer – art. 6(3)-undtagelsen kan ikke anvendes."
            elif derogation_opts:
                reason += " Art. 6(3)-undtagelsen kan ikke anvendes uden udbyderens dokumentation."
            ref = "Art. 6(2), bilag III"
    elif _transparency(answers):
        risk = "limited"
        reason, ref = "Interagerer med personer eller genererer syntetisk indhold.", "Art. 50"
    else:
        risk = "minimal"
        reason, ref = "Ingen forbudt praksis, bilag III-anvendelse eller gennemsigtighedsforpligtelse identificeret.", "Art. 95 (frivillige adfærdskodekser)"
    if risk in ("minimal", "limited") and not annex and use_cases & CLAIMS_USES:
        reason += " Skadesbehandling (TAE/sundhed) er ikke opført i bilag III, men er omfattet af sektorkrav og GDPR."
    setf("ai_act.risk_class", risk, reason, ref)
    setf("ai_act.art6_3_derogation", derogation, "Undtagelse fra højrisiko anvendt." if derogation else "Ingen undtagelse anvendt.", "Art. 6(3)")
    facts["ai_act.transparency_obligation"] = bool(in_scope and _transparency(answers))
    if in_scope and None in (answers.get("interacts_with_persons"), answers.get("generates_content")):
        open_points.append("Det er ikke oplyst, om systemet interagerer med personer eller genererer indhold – "
                           "gennemsigtighedspligt (art. 50) antages.")
    facts["ai_act.serious_incident_reporting"] = risk == "high"

    # ---------------- DORA ----------------
    setf("dora.in_scope", True, "Forsikrings-/pensionsselskab er finansiel enhed – AI-systemet er et IKT-aktiv.", "DORA art. 2, art. 8")
    cif = answers.get("supports_critical_function")
    if cif in (None, "unknown"):
        setf("dora.supports_cif", True, "Ikke afklaret – behandles konservativt som kritisk/vigtig funktion.", "DORA art. 3(22)")
        facts["dora.cif_unknown"] = True
        open_points.append("Det er ikke afklaret, om systemet understøtter en kritisk eller vigtig funktion.")
    else:
        setf("dora.supports_cif", cif == "yes", "Oplyst af forretningen.", "DORA art. 3(22)")
        facts["dora.cif_unknown"] = False
    ext = answers.get("external_services")
    third = sourcing in ("purchased", "saas") or bool(answers.get("vendor")) or ext is True
    if third:
        third_reason = "Ekstern IKT-leverandør indgår."
    elif ext is None:
        third = True
        third_reason = "Ikke oplyst, om systemet kalder eksterne tjenester eller modeller – IKT-tredjepartsleverandør antages."
        open_points.append("Det er ikke oplyst, om systemet kalder eksterne tjenester eller AI-modeller (external_services) – "
                           "IKT-tredjepartsleverandør antages (DORA art. 28).")
    else:
        third_reason = "Ingen ekstern IKT-leverandør eller tjeneste."
    setf("dora.third_party", third, third_reason, "DORA art. 28")

    # ---------------- GDPR ----------------
    pd_answer = answers.get("personal_data")
    pd = pd_answer is not False
    if pd_answer is None:
        setf("gdpr.personal_data", True, "Ikke oplyst – personoplysninger antages.", "GDPR art. 4(1)")
        open_points.append("Det er ikke oplyst, om systemet behandler personoplysninger – det antages.")
    else:
        setf("gdpr.personal_data", pd, "Behandler personoplysninger." if pd else "Ingen personoplysninger.", "GDPR art. 4(1)")
    affects, d_role, effect = (answers.get("affects_natural_persons"), answers.get("decision_role"),
                               answers.get("legal_or_similar_effect"))
    art22 = affects is not False and d_role in ("fully_automated", None) and effect is not False
    if art22 and None in (affects, d_role, effect):
        art22_reason = "Ikke afklaret, om der træffes fuldt automatiserede afgørelser med betydelig virkning – antages."
        open_points.append("Afklar berørte personer, afgørelsesrolle og virkning – en automatisk afgørelse (GDPR art. 22) antages.")
    else:
        art22_reason = "Fuldt automatiseret afgørelse med betydelig virkning." if art22 else "Ikke en art. 22-afgørelse."
    setf("gdpr.art22", art22, art22_reason, "GDPR art. 22")
    special_answer = answers.get("special_categories")
    special = pd and special_answer is not False
    if special and special_answer is None:
        setf("gdpr.special_categories", True, "Ikke oplyst – følsomme oplysninger antages.", "GDPR art. 9")
        open_points.append("Det er ikke oplyst, om systemet behandler følsomme oplysninger (fx helbred) – det antages.")
    else:
        setf("gdpr.special_categories", special, "Behandler følsomme oplysninger (fx helbred)." if special else "Ingen følsomme oplysninger.", "GDPR art. 9")
    # DPIA-screening: regler i knowledge/gdpr/dpia.yaml (art. 35(3), EDPB WP248, AI Act art. 26(9))
    sc = dpia_screen(facts, answers)
    facts["gdpr.dpia_criteria"] = sc["met"]
    facts["gdpr.dpia_mandatory_basis"] = sc["mandatory_basis"]
    if not pd:
        reason = "Ingen personoplysninger – DPIA ikke relevant."
    elif sc["required"]:
        parts = [m["title"] for m in sc["mandatory"] if m["met"]]
        if len(sc["met"]) >= sc["threshold"]:
            parts.append(f"{len(sc['met'])} af EDPB's 9 kriterier opfyldt: " + ", ".join(c["title"].lower() for c in sc["criteria"] if c["met"]))
        reason = "DPIA påkrævet – " + "; ".join(parts) + "."
    else:
        reason = (f"DPIA ikke påkrævet ({len(sc['met'])} af 9 kriterier, tærskel {sc['threshold']}) – screeningen dokumenteres.")
    setf("gdpr.dpia_required", sc["required"], reason, "GDPR art. 35(1) og (3); EDPB WP248 rev.01")
    if pd and answers.get("data_subject_count") is None:
        open_points.append("Antal registrerede er ikke oplyst (data_subject_count) – stort omfang antaget i DPIA-screeningen.")

    # ---------------- Pension og forsikring ----------------
    underwriting = "underwriting_life_health" in use_cases
    setf("use.underwriting", underwriting, "Risikovurdering/prisfastsættelse ved tegning." if underwriting else "Ikke anvendt ved tegning.", "Solvens II; FAL; EIOPA differential pricing")
    claims = bool(use_cases & CLAIMS_USES)
    setf("use.claims", claims, "Anvendes i skadesbehandling (TAE/sundhed/kritisk sygdom)." if claims else "Ikke anvendt i skadesbehandling.", "FIL § 43 (god skik)")
    facts["use.pension_advice"] = "pension_advice" in use_cases
    facts["use.investment"] = "investment" in use_cases
    facts["use.actuarial"] = "actuarial" in use_cases
    facts["use.aml"] = "aml_monitoring" in use_cases
    facts["use.marketing"] = "marketing" in use_cases
    facts["use.hr"] = bool(use_cases & {"recruitment_hr", "employee_monitoring"})

    if underwriting:
        gen = answers.get("genetic_family_history")
        if gen is None:
            setf("dk.fal3a_risk", True, "Ikke afklaret om arvelige egenskaber/slægtninges sygdomme indgår – behandles konservativt.", "Forsikringsaftaleloven § 3 a")
            open_points.append("Afklar om oplysninger om arvelige egenskaber eller slægtninges sygdomme indgår (FAL § 3 a).")
        elif gen:
            setf("dk.fal3a_risk", True, "Oplysninger om arvelige egenskaber/slægtninges sygdomme indgår ved tegning.", "Forsikringsaftaleloven § 3 a")
            open_points.append("FAL § 3 a: arvelige egenskaber/slægtninges sygdomme må som udgangspunkt ikke anvendes ved tegning – juridisk vurdering påkrævet.")
        else:
            setf("dk.fal3a_risk", False, "Oplyst, at arvelige egenskaber/slægtninges sygdomme ikke indgår.", "Forsikringsaftaleloven § 3 a")
    else:
        facts["dk.fal3a_risk"] = False

    if use_cases & {"actuarial", "investment"}:
        prov = answers.get("affects_provisions")
        if prov is None and "actuarial" in use_cases:
            setf("sii.provisions_impact", True, "Aktuarmodel – påvirkning af hensættelser ikke afklaret; antages.", "Solvens II art. 48, 82")
            open_points.append("Afklar om modellen påvirker hensættelser eller solvenskapitalkrav (affects_provisions).")
        else:
            setf("sii.provisions_impact", bool(prov), "Påvirker hensættelser/solvensberegning." if prov else "Påvirker ikke hensættelser/solvensberegning.", "Solvens II art. 48, 82")
    else:
        facts["sii.provisions_impact"] = False

    facts["sii.key_function"] = answers.get("key_function")
    facts["fin.decision_model"] = bool(
        use_cases & {"underwriting_life_health", "claims_disability", "claims_health", "pension_advice", "actuarial",
                     "investment", "fraud_detection", "aml_monitoring"}
    )

    # ---------------- Governance-niveau ----------------
    if risk in ("prohibited", "high", "undetermined") or facts["dora.supports_cif"]:
        tier, months = 1, 12
    elif risk == "limited" or facts["gdpr.dpia_required"] or facts["fin.decision_model"] or (third and pd):
        tier, months = 2, 24
    else:
        tier, months = 3, 36
    if risk == "prohibited":
        open_points.insert(0, "FORBUDT PRAKSIS – systemet må ikke anvendes. Eskalér til AI-komité/direktion.")

    return Classification(facts=facts, rationale=why, governance_tier=tier, review_interval_months=months, open_points=open_points)


def _transparency(answers: dict[str, Any]) -> bool:
    uc = set(_as_list(answers.get("use_cases")))
    # Ubesvaret tæller som ja (konservativt, specs/009)
    return bool(answers.get("interacts_with_persons") is not False or answers.get("generates_content") is not False
                or "emotion_recognition" in uc)

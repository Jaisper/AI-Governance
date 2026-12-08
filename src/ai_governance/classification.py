"""Deterministisk klassifikation af et AI-system.

Klassifikationen er bevidst regelbaseret (ikke LLM-baseret): samme svar giver altid samme resultat,
og hver konklusion har en begrundelse med henvisning til retsgrundlaget. Agenten forklarer og
indsamler – den beslutter ikke.

Ved manglende eller usikre svar vælges den konservative tolkning, og der oprettes et åbent punkt.
"""
from __future__ import annotations

from typing import Any

from .models import Classification, Rationale

ANNEX_III = {
    # anvendelsesområde -> (bilag III-punkt, beskrivelse)
    "credit_scoring": ("5b", "Kreditværdighedsvurdering af fysiske personer"),
    "insurance_life_health": ("5c", "Risikovurdering og prisfastsættelse i liv- og sundhedsforsikring"),
    "recruitment_hr": ("4a", "Rekruttering og udvælgelse"),
    "employee_monitoring": ("4b", "Beslutninger om arbejdsforhold, opgavefordeling og overvågning"),
    "remote_biometric_id": ("1a", "Biometrisk fjernidentifikation"),
    "emotion_recognition": ("1c", "Følelsesgenkendelse"),
}

AI_TECHNIQUES = {"machine_learning", "deep_learning", "generative_llm"}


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
    facts["ai_act.annex_iii"] = annex
    derogation_opts = set(_as_list(answers.get("annex_iii_derogation"))) - {"none"}
    profiling = answers.get("profiling")
    if profiling is None and annex:
        open_points.append("Profilering er ikke oplyst – undtagelse efter art. 6(3) kan ikke vurderes.")

    derogation = False
    if not in_scope:
        risk = "out_of_scope"
        reason, ref = "Ikke et AI-system.", "Art. 3(1)"
    elif prohibited:
        risk = "prohibited"
        reason, ref = f"Forbudt praksis angivet: {', '.join(sorted(prohibited))}.", "Art. 5"
    elif annex:
        if derogation_opts and profiling is False:
            derogation = True
            risk = "limited" if _transparency(answers) else "minimal"
            reason = f"Bilag III ({', '.join(annex)}), men art. 6(3)-betingelse opfyldt ({', '.join(sorted(derogation_opts))}) og ingen profilering. Skal dokumenteres."
            ref = "Art. 6(3)-(4)"
        else:
            risk = "high"
            reason = f"Anvendelse omfattet af bilag III pkt. {', '.join(annex)}."
            if "credit_scoring" in use_cases:
                reason += " Bemærk: ren svindelopdagelse er undtaget fra pkt. 5(b), men systemet er angivet til kreditvurdering."
            if profiling:
                reason += " Systemet profilerer – art. 6(3)-undtagelsen kan ikke anvendes."
            ref = "Art. 6(2), bilag III"
    elif _transparency(answers):
        risk = "limited"
        reason, ref = "Interagerer med personer eller genererer syntetisk indhold.", "Art. 50"
    else:
        risk = "minimal"
        reason, ref = "Ingen forbudt praksis, bilag III-anvendelse eller gennemsigtighedsforpligtelse identificeret.", "Art. 95 (frivillige adfærdskodekser)"
    setf("ai_act.risk_class", risk, reason, ref)
    setf("ai_act.art6_3_derogation", derogation, "Undtagelse fra højrisiko anvendt." if derogation else "Ingen undtagelse anvendt.", "Art. 6(3)")
    facts["ai_act.transparency_obligation"] = bool(in_scope and _transparency(answers))
    facts["ai_act.serious_incident_reporting"] = risk == "high"

    # ---------------- DORA ----------------
    setf("dora.in_scope", True, "Finansiel enhed – AI-systemet er et IKT-aktiv.", "DORA art. 2, art. 8")
    cif = answers.get("supports_critical_function")
    if cif in (None, "unknown"):
        setf("dora.supports_cif", True, "Ikke afklaret – behandles konservativt som kritisk/vigtig funktion.", "DORA art. 3(22)")
        facts["dora.cif_unknown"] = True
        open_points.append("Det er ikke afklaret, om systemet understøtter en kritisk eller vigtig funktion.")
    else:
        setf("dora.supports_cif", cif == "yes", "Oplyst af forretningen.", "DORA art. 3(22)")
        facts["dora.cif_unknown"] = False
    third = sourcing in ("purchased", "saas") or bool(answers.get("uses_gpai") and sourcing != "in_house") or bool(answers.get("vendor"))
    if answers.get("uses_gpai") and sourcing == "in_house" and not answers.get("vendor"):
        open_points.append("GPAI-model anvendes – angiv leverandør, hvis modellen tilgås som ekstern tjeneste (DORA art. 28).")
    setf("dora.third_party", third, "Ekstern IKT-leverandør indgår." if third else "Ingen ekstern IKT-leverandør oplyst.", "DORA art. 28")

    # ---------------- GDPR ----------------
    pd = bool(answers.get("personal_data"))
    setf("gdpr.personal_data", pd, "Behandler personoplysninger." if pd else "Ingen personoplysninger oplyst.", "GDPR art. 4(1)")
    art22 = bool(
        answers.get("affects_natural_persons")
        and answers.get("decision_role") == "fully_automated"
        and answers.get("legal_or_similar_effect")
    )
    setf("gdpr.art22", art22, "Fuldt automatiseret afgørelse med betydelig virkning." if art22 else "Ikke en art. 22-afgørelse.", "GDPR art. 22")
    dpia_triggers = []
    if pd:
        if answers.get("special_categories"):
            dpia_triggers.append("følsomme oplysninger")
        if art22:
            dpia_triggers.append("automatiske afgørelser")
        if answers.get("profiling") and answers.get("legal_or_similar_effect"):
            dpia_triggers.append("profilering med betydelig virkning")
        if risk == "high":
            dpia_triggers.append("højrisiko-AI")
        if "employee_monitoring" in use_cases:
            dpia_triggers.append("systematisk overvågning af medarbejdere")
    setf("gdpr.dpia_required", bool(dpia_triggers),
         f"DPIA påkrævet pga.: {', '.join(dpia_triggers)}." if dpia_triggers else "Ingen DPIA-udløsende kriterier – screening dokumenteres.",
         "GDPR art. 35; Datatilsynets liste")

    # ---------------- Sektor ----------------
    facts["use.credit"] = "credit_scoring" in use_cases
    facts["use.consumer_credit"] = bool("credit_scoring" in use_cases and answers.get("consumer_credit"))
    facts["use.capital_model"] = "capital_model" in use_cases
    facts["use.investment"] = "investment" in use_cases
    facts["use.aml"] = "aml_monitoring" in use_cases
    facts["use.insurance"] = "insurance_life_health" in use_cases
    facts["use.hr"] = bool(use_cases & {"recruitment_hr", "employee_monitoring"})
    facts["fin.decision_model"] = bool(
        use_cases & {"credit_scoring", "insurance_life_health", "fraud_detection", "aml_monitoring", "capital_model", "investment", "pricing_other"}
    )

    # ---------------- Governance-niveau ----------------
    if risk in ("prohibited", "high") or facts["dora.supports_cif"]:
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
    return bool(answers.get("interacts_with_persons") or answers.get("generates_content") or "emotion_recognition" in uc)

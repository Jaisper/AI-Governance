"""Deterministisk klassifikation af et AI-system.

Klassifikationen er bevidst regelbaseret (ikke LLM-baseret): samme svar, registrerede beslutninger, vurderingsdato og
vidensbase giver altid samme resultat, og hver konklusion har en begrundelse med henvisning til retsgrundlaget.
Agenten forklarer og indsamler – den beslutter ikke.

Ved manglende eller usikre svar vælges den konservative tolkning, og der oprettes et åbent punkt. Modstridende svar
giver status "inconsistent"; forhold, der kræver juridisk vurdering, giver "pending_legal_review" (specs/011 FR-8).
Fortolkningsregler ligger i knowledge/rules/classification.yaml; nye fakta er dokumenteret i
specs/011-legal-remediation/data-model.md.
"""
from __future__ import annotations

from datetime import date
from typing import Any, Mapping

from . import knowledge
from .conditions import evaluate
from .dpia import context as answer_context
from .dpia import screen as dpia_screen
from .models import Classification, Decision, Issue, Rationale

ANNEX_III = {
    # anvendelsesområde -> (bilag III-punkt, beskrivelse)
    # "underwriting_life_health" (5c) afledes særskilt ud fra dækninger – se nedenfor.
    "recruitment_hr": ("4a", "Rekruttering og udvælgelse"),
    "employee_monitoring": ("4b", "Beslutninger om arbejdsforhold, opgavefordeling og overvågning"),
    "remote_biometric_id": ("1a", "Biometrisk fjernidentifikation"),
    "biometric_categorisation": ("1b", "Biometrisk kategorisering"),
    "emotion_recognition": ("1c", "Følelsesgenkendelse"),
    # biometric_verification (1:1) er udtrykkeligt undtaget fra bilag III pkt. 1(a)
}

AI_TECHNIQUES = {"machine_learning", "deep_learning", "generative_llm"}

# Dækninger, der er liv- eller sundhedsforsikring i bilag III pkt. 5(c)'s forstand (alt undtagen ren opsparing).
RISK_COVERS = {"death", "disability", "critical_illness", "health", "premium_waiver"}
CLAIMS_USES = {"claims_disability", "claims_health"}
# Anvendelser i forsikringsværdikæden (EIOPA-BoS-25-360, pkt. 2.1)
VALUE_CHAIN_USES = {"underwriting_life_health", "claims_disability", "claims_health", "pension_advice", "customer_chat",
                    "investment", "actuarial", "fraud_detection", "marketing"}
DEROGATION_OPTIONS = {"narrow_procedural", "improves_human_result", "detects_patterns", "preparatory"}
UNKNOWN = (None, "unknown")


def _as_list(v: Any) -> list:
    if v is None:
        return []
    return list(v) if isinstance(v, (list, tuple, set)) else [v]


def _as_date(v: Any) -> date | None:
    if v is None or v == "":
        return None
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


def derogation_basis(answers: Mapping[str, Any], annex: list[str]) -> dict[str, Any]:
    """Det, en art. 6(3)-beslutning bygger på. Ændres det, bortfalder beslutningen."""
    return {
        "annex_iii": list(annex),
        "conditions": sorted(set(_as_list(answers.get("annex_iii_derogation"))) & DEROGATION_OPTIONS),
        "material_influence": answers.get("art6_3_material_influence"),
        "justification": answers.get("art6_3_no_significant_risk"),
        "provider_art6_4_ref": answers.get("provider_art6_4_ref"),
        "provider_eu_db_ref": answers.get("provider_eu_db_ref"),
    }


_DECISION_LABEL = {"art6_3": "Beslutningen om art. 6(3)-undtagelsen",
                   "art111_2": "Legals beslutning om overgangsreglen (art. 111(2))",
                   "dpia_screening": "Den dataansvarliges DPIA-beslutning",
                   "gdpr_art49": "Legals beslutning om overførsel efter art. 49"}


def classify(answers: dict[str, Any], decisions: Mapping[str, Decision] | None = None,
             as_of: date | str | None = None, provisional: frozenset[str] = frozenset()) -> Classification:
    """`provisional`: beslutningstyper, der gælder foreløbigt, selv om grundlaget er ændret, fordi de stadig ville holde
    under et svar på et nyt, ubesvaret spørgsmål (specs/014 FR-1; afgøres af `lifecycle.recompute`)."""
    as_of_d = _as_date(as_of) or date.today()
    decisions = dict(decisions or {})
    rules = knowledge.classification_rules()
    facts: dict[str, Any] = {}
    why: list[Rationale] = []
    open_points: list[str] = []
    issues: list[Issue] = []

    def setf(name: str, value: Any, reason: str, ref: str | None = None) -> None:
        facts[name] = value
        why.append(Rationale(fact=name, value=value, reason=reason, reference=ref))

    def _holds(kind: str, dec: Decision | None, basis: Any) -> bool:
        """Beslutningen gælder for grundlaget – eller foreløbigt, indtil nye spørgsmål er besvaret (specs/014 FR-1)."""
        if dec is None:
            return False
        if dec.basis == basis:
            return True
        if kind in provisional:
            flag(f"{_DECISION_LABEL.get(kind, kind)} gælder foreløbigt: den er truffet, før nye spørgsmål kom til. Besvar dem i "
                 "registreringen – ændrer svarene grundlaget, bortfalder beslutningen.", "missing_answer",
                 f"{kind}_decision_provisional")
            return True
        return False

    def flag(message: str, kind: str = "missing_answer", id: str | None = None, ref: str | None = None) -> None:
        if message not in open_points:
            open_points.append(message)
        issues.append(Issue(kind=kind, id=id or f"{kind}.{len(issues) + 1}", message=message, reference=ref))

    # ---------------- Konsistenstjek (FR-8) – før klassifikationen ----------------
    answers = dict(answers)
    mod_raw = answers.get("modifies_purchased_system")
    if isinstance(mod_raw, bool):  # svar fra før specs/011 (ja/nej)
        answers["modifies_purchased_system"] = "substantial" if mod_raw else "none"
    for chk in rules.get("consistency_checks", []):
        if evaluate(chk["when"], _ctx(answers)):
            for k, v in (chk.get("assume") or {}).items():
                answers[k] = v
            flag(f"Modstridende svar: {chk['message']}", "inconsistency", chk["id"], chk.get("reference"))

    use_cases = set(_as_list(answers.get("use_cases")))
    techniques = set(_as_list(answers.get("techniques")))
    prohibited_raw = set(_as_list(answers.get("prohibited_practices"))) - {"none"}
    gating_missing = [g for g in _gating(rules, answers) if not _as_list(answers.get(g))]

    # ---------------- AI Act: scope ----------------
    if not techniques:
        setf("ai_act.in_scope", True, "Teknik ikke oplyst – behandles konservativt som AI-system.", "Art. 3(1)")
        setf("ai_act.scope_review_needed", True, "Teknik skal afklares.", "Art. 3(1)")
        flag("Teknik er ikke oplyst (techniques).")
    elif techniques & AI_TECHNIQUES:
        setf("ai_act.in_scope", True, "Systemet anvender maskinlæring/generativ AI, der udleder output fra input.", "Art. 3(1)")
        setf("ai_act.scope_review_needed", False, "Entydigt AI-system.", "Art. 3(1)")
    elif techniques <= {"rules_only"}:
        setf("ai_act.in_scope", False, "Udelukkende manuelt definerede regler – falder uden for AI-systemdefinitionen.", "Art. 3(1), betragtning 12")
        setf("ai_act.scope_review_needed", False, "Entydigt uden for scope.", "Art. 3(1)")
    else:
        setf("ai_act.in_scope", True, "Klassisk statistik/optimering – grænsetilfælde; behandles konservativt som AI-system indtil afklaring.", "Art. 3(1); Kommissionens retningslinjer om AI-systemdefinitionen")
        setf("ai_act.scope_review_needed", True, "Grænsetilfælde kræver juridisk afklaring.", "Art. 3(1)")
        flag("Det skal afklares juridisk, om systemet er et AI-system (art. 3(1)).", "legal_review", "scope_review", "Art. 3(1)")

    in_scope = facts["ai_act.in_scope"]

    # ---------------- AI Act: roller (FR-5) ----------------
    sourcing = answers.get("sourcing")
    mod = answers.get("modifies_purchased_system")
    purchased = sourcing in ("purchased", "saas")
    if sourcing in ("in_house", "open_source"):
        provider, p_reason, p_ref = True, "Udviklet internt eller bygget på en open source-model – virksomheden udvikler systemet.", "Art. 3(3)"
    elif answers.get("markets_under_own_name"):
        provider, p_reason, p_ref = True, "Stilles til rådighed under virksomhedens navn.", "Art. 3(3), art. 25(1)(a)"
    elif mod in ("substantial", "purpose_change"):
        provider = True
        p_reason = ("Væsentlig ændring af et købt system." if mod == "substantial"
                    else "Det købte system bruges til et andet formål end leverandørens.")
        p_reason += " Bliver systemet derved højrisiko, er virksomheden udbyder efter art. 25(1)(b)/(c)."
        p_ref = "Art. 25(1)(b)-(c)"
    elif sourcing is None:
        provider, p_reason, p_ref = True, "Anskaffelsesform ikke oplyst – udbyderrolle antages.", "Art. 3(3)"
        flag("Anskaffelsesform er ikke oplyst (sourcing) – udbyderrolle antaget.")
    elif purchased and mod in UNKNOWN:
        provider, p_reason, p_ref = True, "Det er ikke afklaret, om det købte system ændres væsentligt eller bruges til et nyt formål – udbyderrolle antages.", "Art. 25(1)"
        flag("Det er ikke afklaret, om det købte system ændres eller bruges til et nyt formål (modifies_purchased_system) – "
             "udbyderrolle antaget (art. 25(1)).")
    else:
        provider, p_reason, p_ref = False, "Anskaffet og anvendt inden for leverandørens formål (konfiguration er ikke en væsentlig ændring).", "Art. 3(4), art. 25(1)"
    setf("ai_act.is_provider", provider and in_scope, p_reason, p_ref)
    setf("ai_act.is_deployer", in_scope, "Virksomheden anvender systemet under egen myndighed.", "Art. 3(4)")
    facts["ai_act.role"] = "provider_and_deployer" if facts["ai_act.is_provider"] else ("deployer" if in_scope else "n/a")

    # ---------------- AI Act: GPAI ----------------
    setf("ai_act.uses_gpai", bool(answers.get("uses_gpai")) and in_scope, "Bygger på general-purpose AI-model." if answers.get("uses_gpai") else "Ingen GPAI-model.", "Art. 3(63)")
    setf("ai_act.gpai_provider", bool(answers.get("develops_gpai")), "Udvikler selv GPAI-model til andre." if answers.get("develops_gpai") else "Udvikler ikke GPAI-model.", "Art. 53")
    roles = []
    if facts["ai_act.is_provider"]:
        roles.append("provider")
    if in_scope:
        roles.append("deployer")
    if facts["ai_act.is_provider"] and facts["ai_act.uses_gpai"]:
        roles.append("downstream_provider")
    if facts["ai_act.gpai_provider"]:
        roles.append("gpai_provider")
    setf("ai_act.roles", roles, "Roller efter AI Act." + (" Systemet bygger på en GPAI-model – virksomheden er downstream-udbyder af systemet."
                                                         if "downstream_provider" in roles else ""), "Art. 3(3)-(4), 3(68), 25")

    # ---------------- AI Act: syntetisk indhold (FR-1) ----------------
    ctx0 = _ctx(answers, facts)
    capable = in_scope and evaluate(rules["synthetic_media_capable"]["when"], ctx0)
    setf("ai_act.synthetic_media_capable", capable,
         "Kan generere eller redigere realistiske billeder, video eller lyd af personer." if capable
         else "Genererer ikke realistiske billeder, video eller lyd af personer.", rules["synthetic_media_capable"]["reference"])
    facts["ai_act.deepfake_possible"] = bool(in_scope and set(_as_list(answers.get("synthetic_media"))) & {"images", "video", "audio", "unknown"})

    # ---------------- AI Act: bilag III ----------------
    annex_direct = [ANNEX_III[u][0] for u in sorted(use_cases) if u in ANNEX_III]
    lines = answers.get("insurance_lines")
    if "underwriting_life_health" in use_cases:
        covers = set(_as_list(lines)) & RISK_COVERS
        if lines is None:
            annex_direct.append("5c")
            setf("pen.life_health_cover", True, "Dækninger ikke oplyst – tegning behandles konservativt som liv-/sundhedsforsikring.", "AI Act bilag III pkt. 5(c)")
            flag("Dækninger ved tegning er ikke oplyst (insurance_lines) – bilag III 5(c) antaget.")
        elif covers:
            annex_direct.append("5c")
            setf("pen.life_health_cover", True, f"Risikovurdering/prisfastsættelse af dækninger: {', '.join(sorted(covers))}.", "AI Act bilag III pkt. 5(c)")
        else:
            setf("pen.life_health_cover", False, "Tegning omfatter kun ren opsparing uden risikodækning – ikke liv-/sundhedsforsikring i bilag III's forstand.", "AI Act bilag III pkt. 5(c)")
    else:
        facts["pen.life_health_cover"] = False
    feeds = sorted(set(_as_list(answers.get("feeds_annex_iii_decision"))) - {"none"})
    if feeds:
        setf("ai_act.feeds_annex_iii", feeds, f"Output indgår i en bilag III-vurdering ({', '.join(feeds)}) – systemet er selv omfattet, "
             "medmindre undtagelsen for forberedende opgaver (art. 6(3)(d)) godkendes.", "Art. 6(2)-(3), bilag III")
    annex = sorted(set(annex_direct) | set(feeds))
    facts["ai_act.annex_iii"] = annex
    if "biometric_verification" in use_cases:
        setf("ai_act.biometric_verification", True, "Biometrisk verifikation (1:1) er ikke omfattet af bilag III pkt. 1(a). Biometriske data er stadig følsomme (GDPR art. 9).", "AI Act bilag III pkt. 1(a)")

    # Profilering (effektiv værdi: svar eller indbygget profilering)
    profiling = answers.get("profiling")
    ip = rules["inherent_profiling"]
    inherent = sorted(set(annex_direct) & set(ip["annex"]))
    if inherent:
        setf("ai_act.inherent_profiling", True, f"Bilag III pkt. {', '.join(inherent)}: {ip['reason']}", ip["reference"])
        if profiling is False:
            open_points.append(f"Svaret 'ingen profilering' er tilsidesat: bilag III pkt. {', '.join(inherent)} er i sig selv "
                               "profilering, så art. 6(3)-undtagelsen kan ikke anvendes.")
    elif profiling is None and annex:
        flag("Profilering er ikke oplyst – undtagelse efter art. 6(3) kan ikke vurderes.")
    # Effektiv profilering: svaret, indbygget profilering, eller ukendt for et bilag III-system (konservativt).
    # GDPR-begrebet (art. 4(4)) afhænger ikke af AI Act-scope.
    facts["ai_act.profiling_effective"] = bool(inherent) or profiling is True or (profiling is None and bool(annex) and in_scope)

    # ---------------- AI Act: art. 6(3) som tilstand (FR-2) ----------------
    derogation_opts = set(_as_list(answers.get("annex_iii_derogation"))) & DEROGATION_OPTIONS
    d_basis = derogation_basis(answers, annex)
    facts["ai_act.art6_3_basis"] = d_basis
    if not annex:
        d_status = "not_applicable"
    elif not derogation_opts:
        d_status = "not_claimed"
    else:
        blockers = []
        if profiling is None and not inherent:
            blockers.append("det er ikke oplyst, om systemet profilerer (profiling)")
        elif facts["ai_act.profiling_effective"]:
            blockers.append("systemet profilerer (art. 6(3), sidste afsnit)")
        mi = answers.get("art6_3_material_influence")
        if mi == "yes":
            blockers.append("output kan påvirke beslutningens udfald væsentligt (art. 6(3), 1. afsnit)")
        elif mi in UNKNOWN:
            blockers.append("det er ikke afklaret, om output påvirker beslutningens udfald væsentligt (art6_3_material_influence)")
        if not str(answers.get("art6_3_no_significant_risk") or "").strip():
            blockers.append("begrundelsen for, at der ikke er væsentlig risiko, mangler (art6_3_no_significant_risk)")
        if not facts["ai_act.is_provider"] and not (answers.get("provider_art6_4_ref") and answers.get("provider_eu_db_ref")):
            blockers.append("leverandørens dokumenterede vurdering (art. 6(4)) og registrering i EU-databasen (art. 49(2)) foreligger ikke")
        if blockers:
            d_status = "not_claimed"
            open_points.append("Art. 6(3)-undtagelsen kan ikke gøres gældende: " + "; ".join(blockers) + ". Systemet behandles som højrisiko.")
        else:
            dec = decisions.get("art6_3")
            if _holds("art6_3", dec, d_basis):
                d_status = "approved" if dec.outcome == "approved" else "rejected"
                if d_status == "approved" and facts["ai_act.is_provider"] and not (dec.reference or "").strip():
                    # specs/014 FR-9: en opfølgning, ikke et juridisk spørgsmål – den holder ikke status i "afventer Legal"
                    open_points.append("Opfølgning: Registreringen i EU-databasen (art. 49(2)) afventer. Det er uafklaret, hvornår "
                                       "den kan og skal ske, fordi højrisikoreglerne først gælder fra 2. december 2027 (U-1). "
                                       "Registrér referencen på art. 6(3)-beslutningen, når den foreligger (art. 49(2); art. 113).")
            else:
                d_status = "claimed"
                if dec:
                    flag("Beslutningen om art. 6(3)-undtagelsen er bortfaldet, fordi de svar, den bygger på, er ændret – den skal træffes igen.",
                         "legal_review", "art6_3_decision_stale", "Art. 6(3)-(4)")
                flag("Art. 6(3)-undtagelsen er gjort gældende, men ikke godkendt af Legal/Compliance. Systemet behandles som højrisiko, "
                     "indtil art. 6(4)-vurderingen er godkendt.", "legal_review", "art6_3_claimed", "Art. 6(3)-(4)")
    setf("ai_act.art6_3_status", d_status, {
        "not_applicable": "Ikke omfattet af bilag III.",
        "not_claimed": "Undtagelsen er ikke gjort gældende eller kan ikke anvendes.",
        "claimed": "Undtagelsen er gjort gældende og afventer godkendelse – systemet behandles som højrisiko.",
        "approved": "Art. 6(4)-vurderingen er godkendt af Legal/Compliance.",
        "rejected": "Legal/Compliance har afvist undtagelsen.",
    }[d_status], "Art. 6(3)-(4)")

    # ---------------- AI Act: art. 5 – forbud ----------------
    practice_from = {k: _as_date(v) for k, v in (rules.get("practice_applies_from") or {}).items()}
    prohibited = set()
    for p in sorted(prohibited_raw):
        start = practice_from.get(p)
        if start and as_of_d < start:
            open_points.append(f"Forbuddet '{p}' gælder først fra {start.isoformat()} (art. 113(3)(a)) – systemet skal være ændret inden da.")
        else:
            prohibited.add(p)
    ctx = answer_context(facts, answers)
    hits, pending_hits = [], []
    for rule in rules.get("prohibition_crosschecks", []):
        start = _as_date(rule.get("applies_from"))
        if not evaluate(rule["when"], ctx):
            continue
        if start and as_of_d < start:
            open_points.append(f"{rule['reason']} Forbuddet gælder fra {start.isoformat()} ({rule['reference']}) – skal afklares inden da.")
            continue
        if rule.get("exception") and evaluate(rule["exception"], ctx):
            flag(rule["exception_open_point"], "legal_review", f"prohibition.{rule['id']}.exception", rule["reference"])
        elif rule.get("outcome") == "pending_legal_review":
            pending_hits.append(rule)
        else:
            hits.append(rule)

    # ---------------- AI Act: risikoklasse ----------------
    pending_review = False
    if not in_scope:
        risk, reason, ref = "out_of_scope", "Ikke et AI-system.", "Art. 3(1)"
    elif prohibited:
        risk, reason, ref = "prohibited", f"Forbudt praksis angivet: {', '.join(sorted(prohibited))}.", "Art. 5"
    elif hits:
        risk = "prohibited"
        reason = " ".join(r["reason"] for r in hits)
        ref = "; ".join(r["reference"] for r in hits)
    elif pending_hits:
        risk, pending_review = "prohibited", True
        reason = " ".join(r["reason"] for r in pending_hits)
        ref = "; ".join(r["reference"] for r in pending_hits)
        flag("Mulig forbudt praksis afventer juridisk vurdering: " + reason, "legal_review", "prohibition_pending", ref)
    elif gating_missing:
        risk = "undetermined"
        reason = "Risikoklassen kan ikke fastlægges, før forbudte praksisser, anvendelsesområder og generering af billeder, video eller lyd er besvaret."
        ref = "Art. 5, art. 6"
        flag(f"Risikoklassen er ikke fastlagt – besvar {', '.join(gating_missing)}.")
    elif annex:
        if d_status == "approved":
            risk = "limited" if _transparency(answers) else "minimal"
            reason = (f"Bilag III ({', '.join(annex)}), men art. 6(3)-undtagelsen ({', '.join(sorted(derogation_opts))}) er godkendt "
                      "af Legal/Compliance.")
            ref = "Art. 6(3)-(4)"
        else:
            risk = "high"
            reason = f"Anvendelse omfattet af bilag III pkt. {', '.join(annex)}."
            if "5c" in annex_direct:
                reason += " Risikovurdering og prisfastsættelse af personer i liv- og sundhedsforsikring."
            if feeds:
                reason += f" Output indgår i en bilag III-vurdering ({', '.join(feeds)})."
            if inherent:
                reason += " Anvendelsen er i sig selv profilering – art. 6(3)-undtagelsen kan ikke anvendes."
            elif facts["ai_act.profiling_effective"]:
                reason += " Systemet profilerer – art. 6(3)-undtagelsen kan ikke anvendes."
            elif d_status == "claimed":
                reason += " Art. 6(3)-undtagelsen er gjort gældende, men endnu ikke godkendt."
            elif d_status == "rejected":
                reason += " Legal/Compliance har afvist art. 6(3)-undtagelsen."
            ref = "Art. 6(2), bilag III"
    elif _transparency(answers):
        risk, reason, ref = "limited", "Interagerer med personer eller genererer syntetisk indhold.", "Art. 50"
    else:
        risk, reason, ref = "minimal", "Ingen forbudt praksis, bilag III-anvendelse eller gennemsigtighedsforpligtelse identificeret.", "Art. 95 (frivillige adfærdskodekser)"
    if risk in ("minimal", "limited") and not annex and use_cases & CLAIMS_USES:
        reason += " Skadesbehandling (TAE/sundhed) er ikke opført i bilag III, men er omfattet af sektorkrav og GDPR."
    setf("ai_act.risk_class", risk, reason, ref)
    facts["ai_act.prohibition_pending_review"] = pending_review
    setf("ai_act.art6_3_derogation", d_status == "approved",
         "Undtagelse fra højrisiko godkendt." if d_status == "approved" else "Ingen godkendt undtagelse.", "Art. 6(3)")

    # Art. 111(2) – overgangsregel for højrisikosystemer i brug før 2.12.2027 (specs/011 FR-3, specs/012 FR-3).
    # Kræver ibrugtagning (art. 3(11)) – test under virkelige forhold tæller ikke (art. 3(57)) – og Legals bekræftelse.
    legacy, t_status, t_basis = False, "not_applicable", None
    tr = (rules.get("transitional") or {}).get("aia_111_2", {})
    if risk == "high" and tr:
        cutoff = _as_date(tr["cutoff"])
        raw_date = answers.get("placed_on_market_date")
        pdate = _as_date(raw_date)
        change = answers.get("significant_change_after_cutoff")
        stage = answers.get("lifecycle_stage")
        pilot_use = answers.get("pilot_real_use")
        t_status = "not_claimed"
        if raw_date and pdate is None:
            flag(f"Ibrugtagningsdatoen '{raw_date}' er ikke en gyldig dato (ÅÅÅÅ-MM-DD) – overgangsreglen i art. 111(2) er ikke anvendt.")
        elif pdate and pdate < cutoff:
            if pdate > as_of_d:
                open_points.append(f"Ibrugtagning er planlagt til {pdate.isoformat()} – overgangsreglen i art. 111(2) kan først "
                                   "vurderes, når systemet er taget i brug (vurderes igen ved genberegning).")
            elif stage == "pilot" and pilot_use in UNKNOWN:
                flag("Afklar, om piloten bruges på rigtige sager til sit formål (pilot_real_use) – test under virkelige forhold er "
                     "ikke ibrugtagning (art. 3(57)), så overgangsreglen i art. 111(2) er ikke anvendt.")
            elif stage == "pilot" and pilot_use == "no":
                open_points.append("Piloten er en test og ikke ibrugtagning (art. 3(11), 3(57)) – overgangsreglen i art. 111(2) "
                                   "kan ikke anvendes.")
            elif stage not in ("production", "pilot"):
                open_points.append("Systemet er ikke i drift – overgangsreglen i art. 111(2) kan ikke anvendes.")
            elif change in UNKNOWN:
                flag("Det er ikke afklaret, om designet ændres væsentligt fra 2.12.2027 – højrisikokravene antages at gælde (art. 111(2)).")
            elif change == "no":
                t_basis = {"placed_on_market_date": pdate.isoformat(), "lifecycle_stage": stage, "pilot_real_use": pilot_use,
                           "significant_change_after_cutoff": change}
                dec = decisions.get("art111_2")
                if _holds("art111_2", dec, t_basis):
                    t_status = "confirmed" if dec.outcome == "confirmed" else "rejected"
                    legacy = t_status == "confirmed"
                    if legacy:
                        open_points.append(tr["open_point"])
                else:
                    t_status = "claimed"
                    if dec:
                        flag("Legals beslutning om overgangsreglen i art. 111(2) er bortfaldet, fordi de svar, den bygger på, er "
                             "ændret – den skal træffes igen.", "legal_review", "art111_2_decision_stale", tr["reference"])
                    flag("Overgangsreglen i art. 111(2) er gjort gældende, men ikke bekræftet af Legal. Højrisikokravene vises som "
                         "gældende/kommende krav, indtil Legal har bekræftet ibrugtagningsdatoen, og at senere ændringer ikke er "
                         "væsentlige designændringer.", "legal_review", "aia_111_2", tr["reference"])
    facts["ai_act.art111_2_status"] = t_status
    facts["ai_act.art111_2_basis"] = t_basis
    setf("ai_act.legacy_111_2", legacy, tr.get("reason", "") if legacy else {
        "claimed": "Overgangsreglen i art. 111(2) er gjort gældende og afventer Legals bekræftelse.",
        "rejected": "Legal har afvist overgangsreglen i art. 111(2).",
    }.get(t_status, "Overgangsreglen i art. 111(2) er ikke anvendt."), tr.get("reference", "Art. 111(2)"))

    # Gennemsigtighed og øvrige AI Act-fakta (FR-5)
    affects = answers.get("affects_natural_persons")
    facts["ai_act.transparency_obligation"] = bool(in_scope and _transparency(answers))
    facts["ai_act.interacts"] = bool(in_scope and answers.get("interacts_with_persons") is not False)
    facts["ai_act.generates_content"] = bool(in_scope and answers.get("generates_content") is not False)
    facts["ai_act.emotion_or_biometric_categorisation"] = bool(in_scope and use_cases & {"emotion_recognition", "biometric_categorisation"})
    if in_scope and None in (answers.get("interacts_with_persons"), answers.get("generates_content")):
        flag("Det er ikke oplyst, om systemet interagerer med personer eller genererer indhold – "
             "gennemsigtighedspligt (art. 50) antages.")
    facts["ai_act.affects_persons"] = bool(in_scope and affects is not False)
    facts["ai_act.workplace_use"] = bool(in_scope and ("employees" in _as_list(answers.get("data_subjects"))
                                                       or use_cases & {"recruitment_hr", "employee_monitoring"}))
    facts["ai_act.art86"] = bool(risk == "high" and affects is not False and answers.get("legal_or_similar_effect") is not False
                                 and any(not p.startswith("2") for p in annex))
    facts["ai_act.bias_special_categories"] = bool(in_scope and answers.get("bias_special_categories") is True)
    facts["ai_act.incident_rule"] = _incident_rule(facts, risk)

    # ---------------- DORA ----------------
    setf("dora.in_scope", True, "Forsikrings-/pensionsselskab er finansiel enhed – AI-systemet er et IKT-aktiv.", "DORA art. 2, art. 8")
    cif = answers.get("supports_critical_function")
    if cif in UNKNOWN:
        setf("dora.supports_cif", True, "Ikke afklaret – behandles konservativt som kritisk/vigtig funktion.", "DORA art. 3(22)")
        facts["dora.cif_unknown"] = True
        flag("Det er ikke afklaret, om systemet understøtter en kritisk eller vigtig funktion.")
    else:
        setf("dora.supports_cif", cif == "yes", "Oplyst af forretningen.", "DORA art. 3(22)")
        facts["dora.cif_unknown"] = False
    ext = answers.get("external_services")
    third = purchased or bool(answers.get("vendor")) or ext is True
    if third:
        third_reason = "Ekstern IKT-leverandør indgår."
    elif ext is None:
        third = True
        third_reason = "Ikke oplyst, om systemet kalder eksterne tjenester eller modeller – IKT-tredjepartsleverandør antages."
        flag("Det er ikke oplyst, om systemet kalder eksterne tjenester eller AI-modeller (external_services) – "
             "IKT-tredjepartsleverandør antages (DORA art. 28).")
    else:
        third_reason = "Ingen ekstern IKT-leverandør eller tjeneste."
    setf("dora.third_party", third, third_reason, "DORA art. 28")

    # ---------------- GDPR ----------------
    pd_answer = answers.get("personal_data")
    pd = pd_answer is not False
    if pd_answer is None:
        setf("gdpr.personal_data", True, "Ikke oplyst – personoplysninger antages.", "GDPR art. 4(1)")
        flag("Det er ikke oplyst, om systemet behandler personoplysninger – det antages.")
    else:
        setf("gdpr.personal_data", pd, "Behandler personoplysninger." if pd else "Ingen personoplysninger.", "GDPR art. 4(1)")

    # Tredjelandsoverførsel og TIA (specs/015) – kun relevant ved personoplysninger
    hosting, tca, mech = answers.get("hosting"), answers.get("third_country_access"), answers.get("transfer_mechanism")
    if not pd:
        transfer, t_reason = False, "Ingen personoplysninger – kapitel V er ikke relevant."
    elif hosting == "non_eu_cloud":
        transfer, t_reason = True, "Data behandles i cloud uden for EU/EØS."
    elif hosting == "mixed":
        transfer, t_reason = True, "Placeringen af data er blandet/ukendt – overførsel antages."
    elif hosting is None:
        # specs/016 FR-1 (R5-02): uafklaret placering behandles konservativt
        transfer, t_reason = True, "Placeringen af data er ikke oplyst – overførsel antages."
        flag("Det er ikke oplyst, hvor systemet afvikles, og hvor data behandles (hosting) – en overførsel til "
             "tredjelande antages, indtil det er afklaret (GDPR art. 44).", id="hosting_unclear", ref="GDPR art. 44")
    elif tca == "yes":
        transfer, t_reason = True, "Leverandøren eller dens underleverandører kan tilgå data fra tredjelande."
    elif tca == "no" or not (purchased or answers.get("vendor") or answers.get("external_services") is True):
        transfer, t_reason = False, "Ingen overførsel til tredjelande – data behandles i EU/EØS uden adgang fra tredjelande."
    else:
        # "ved ikke" eller ubesvaret: et manglende svar må ikke give et bedre resultat end "ved ikke" (R5-02)
        transfer, t_reason = True, "Det er ikke afklaret, om data kan tilgås fra tredjelande – overførsel antages."
        flag("Det er ikke afklaret, om leverandøren eller dens underleverandører kan tilgå personoplysningerne fra lande "
             "uden for EU/EØS (third_country_access) – indtil da antages en overførsel (GDPR art. 44).",
             id="third_country_access_unclear", ref="GDPR art. 44")
    facts["gdpr.transfer_unclear"] = bool(transfer and (hosting in (None, "mixed") or tca in UNKNOWN))
    setf("gdpr.third_country_transfer", transfer, t_reason, "GDPR art. 44")
    if transfer and mech == "adequacy":
        tia, tia_reason = False, "Tilstrækkelighedsafgørelse (art. 45) – en TIA er ikke nødvendig. Kontrollér modtagerens certificering."
    elif transfer and mech == "derogation":
        tia, tia_reason = False, "Undtagelse i art. 49 – ingen TIA, men grundlaget skal vurderes af Legal."
    elif transfer:
        tia = True
        tia_reason = {"scc": "Standardkontraktbestemmelser (art. 46(2)(c)) – modtagerlandet skal vurderes (TIA).",
                      "bcr": "Bindende virksomhedsregler (art. 47) – modtagerlandet skal vurderes (TIA)."}.get(
            mech, "Overførselsgrundlaget er ikke oplyst – en TIA antages nødvendig.")
    else:
        tia, tia_reason = False, "Ingen overførsel til tredjelande."
    setf("gdpr.tia_required", tia, tia_reason, "GDPR art. 46(1); C-311/18")

    # Art. 49-undtagelse: Legal træffer en styret beslutning, bundet til grundlaget (specs/016 FR-4, R5-04)
    if transfer and mech == "derogation":
        b49 = {"mechanism": mech, "hosting": hosting, "third_country_access": tca, "vendor": answers.get("vendor"),
               "purpose": answers.get("purpose"), "special_categories": answers.get("special_categories")}
        facts["gdpr.art49_basis"] = b49
        dec49 = decisions.get("gdpr_art49")
        if _holds("gdpr_art49", dec49, b49):
            s49 = "approved" if dec49.outcome == "approved" else "rejected"
            if s49 == "rejected":
                flag("Legal har afvist, at overførslen kan ske efter en undtagelse i art. 49. Overførslen må ikke ske – vælg "
                     "et andet grundlag (art. 45-47) eller undlad overførslen.", "legal_review", "art49_gdpr_rejected",
                     "GDPR art. 49")
        else:
            s49 = "claimed"
            if dec49:
                flag("Beslutningen om art. 49-undtagelsen er bortfaldet, fordi de svar, den bygger på, er ændret – den skal "
                     "træffes igen.", "legal_review", "gdpr_art49_decision_stale", "GDPR art. 49")
            flag("Overførslen bygger på en undtagelse i art. 49. Undtagelserne kan kun bruges lejlighedsvis og ikke til en "
                 "løbende tjeneste (EDPB-retningslinjer 2/2018) – Legal skal træffe en beslutning om grundlaget.",
                 "legal_review", "art49_gdpr_derogation", "GDPR art. 49")
    else:
        s49 = "not_applicable"
    setf("gdpr.art49_status", s49, {
        "not_applicable": "Overførslen bygger ikke på en undtagelse i art. 49.",
        "claimed": "Undtagelsen i art. 49 er angivet og afventer Legals beslutning.",
        "approved": "Legal har godkendt, at overførslen kan ske efter art. 49.",
        "rejected": "Legal har afvist undtagelsen i art. 49 – overførslen må ikke ske.",
    }[s49], "GDPR art. 49")

    # Art. 22 – også når output er afgørende (C-634/21 SCHUFA) (FR-9)
    d_role, effect, determining = answers.get("decision_role"), answers.get("legal_or_similar_effect"), answers.get("output_determining")
    if affects is False or effect is False or d_role == "no_decision":
        art22, art22_reason = False, "Ikke en art. 22-afgørelse."
    elif d_role == "decision_support":
        if determining == "yes":
            art22, art22_reason = True, ("Beslutningsstøtte, men output er i praksis afgørende for udfaldet – omfattet af art. 22 "
                                         "(EU-Domstolen C-634/21, SCHUFA).")
            flag("Output er afgørende for beslutningen: art. 22 lægges til grund (C-634/21, SCHUFA). Legal skal vurdere grundlaget "
                 "efter art. 22(2) og garantierne efter art. 22(3).", "legal_review", "art22_determining", "GDPR art. 22; C-634/21")
        elif determining in UNKNOWN:
            art22, art22_reason = True, "Ikke afklaret, om sagsbehandleren reelt vurderer selv, eller om output er afgørende – art. 22 antages."
            flag("Afklar, om output i praksis er afgørende for beslutningen (output_determining) – en automatisk afgørelse (GDPR art. 22) antages.")
        else:
            art22, art22_reason = False, "Beslutningsstøtte med reel menneskelig vurdering – ikke en art. 22-afgørelse."
    else:
        art22 = True
        if None in (affects, d_role, effect):
            art22_reason = "Ikke afklaret, om der træffes automatiserede afgørelser med betydelig virkning – antages."
            flag("Afklar berørte personer, afgørelsesrolle og virkning – en automatisk afgørelse (GDPR art. 22) antages.")
        else:
            art22_reason = "Fuldt automatiseret afgørelse med betydelig virkning."
    setf("gdpr.art22", bool(pd and art22), art22_reason, "GDPR art. 22")
    special_answer = answers.get("special_categories")
    special = pd and special_answer is not False
    if special and special_answer is None:
        setf("gdpr.special_categories", True, "Ikke oplyst – følsomme oplysninger antages.", "GDPR art. 9")
        flag("Det er ikke oplyst, om systemet behandler følsomme oplysninger (fx helbred) – det antages.")
    else:
        setf("gdpr.special_categories", special, "Behandler følsomme oplysninger (fx helbred)." if special else "Ingen følsomme oplysninger.", "GDPR art. 9")
    # Børn under 18 (specs/013 FR-1): WP248 kriterium 7 og AI Act art. 9(9). "Ved ikke" og manglende svar antages som ja.
    minors_answer = answers.get("minors_affected")
    if not (pd or affects is True):
        setf("subjects.minors", False, "Ikke relevant – ingen personoplysninger, og output påvirker ikke personer.", "AI Act art. 9(9); WP248 kriterium 7")
    elif minors_answer in UNKNOWN:
        setf("subjects.minors", True, "Ikke afklaret, om børn under 18 år kan berøres – det antages.", "AI Act art. 9(9); WP248 kriterium 7")
        flag("Afklar, om systemet kan berøre børn under 18 år (minors_affected) – det antages.")
    else:
        minors = minors_answer == "yes"
        setf("subjects.minors", minors, "Børn under 18 år kan berøres." if minors else "Børn under 18 år berøres ikke.",
             "AI Act art. 9(9); WP248 kriterium 7")
    if facts["gdpr.art22"] and special:
        flag("Automatisk afgørelse med følsomme oplysninger: art. 22(4) kræver udtrykkeligt samtykke (art. 9(2)(a)) eller væsentlige "
             "samfundsinteresser (art. 9(2)(g)), som i Danmark kræver Datatilsynets tilladelse for private (databeskyttelsesloven § 7, stk. 4).",
             "legal_review", "art22_4", "GDPR art. 22(4); databeskyttelsesloven § 7")

    # DPIA i fire lag (FR-4) – regler i knowledge/gdpr/dpia.yaml
    sc = dpia_screen(facts, answers)
    facts["gdpr.dpia_criteria"] = sc["met"]
    facts["gdpr.dpia_mandatory_basis"] = sc["mandatory_basis"]
    facts["gdpr.dpia_national_basis"] = sc["national_basis"]
    facts["gdpr.dpia_policy_basis"] = sc["policy_basis"]
    facts["gdpr.dpia_assessment"] = sc["assessment"]
    dpia_b = {"assessment": sc["assessment"], "criteria": sc["met"], "mandatory": sc["mandatory_basis"],
              "national": sc["national_basis"], "unknown": sc["decisive_unknown"]}
    facts["gdpr.dpia_basis"] = dpia_b
    dec = decisions.get("dpia_screening")
    if not pd:
        dpia_required, dpia_status = False, "not_relevant"
        reason = "Ingen personoplysninger – DPIA ikke relevant."
    elif sc["assessment"] == "required":
        dpia_required, dpia_status = True, "required"
        parts = [f"{m['title']} ({m['reference']})" for m in sc["mandatory"] if m["met"]]
        parts += [f"Datatilsynets liste pkt. {n['item']}: {n['title'].lower()}" for n in sc["national_list"] if n["met"]]
        reason = "DPIA påkrævet – " + "; ".join(parts) + "."
    elif _holds("dpia_screening", dec, dpia_b):
        dpia_required = dec.outcome == "dpia_required"
        dpia_status = "decided_required" if dpia_required else "decided_not_required"
        reason = (f"Den dataansvarlige ({dec.decided_by}, {dec.decided_at[:10]}) har efter DPO'ens rådgivning besluttet, at "
                  + ("der skal udføres en DPIA." if dpia_required else "behandlingen ikke sandsynligvis medfører høj risiko.")
                  + f" Screeningen viste: {_ASSESSMENT_LABEL[sc['assessment']]}.")
        if not dpia_required and sc["assessment"] == "presumed_required":
            reason += (" Beslutningen fraviger EDPB's formodning om, at en DPIA er påkrævet (WP248: to eller flere kriterier) – "
                       "begrundelsen for hvert opfyldt kriterium fremgår af beslutningen.")
    else:
        if dec:
            flag("Den dataansvarliges DPIA-beslutning er bortfaldet, fordi screeningen er ændret – den skal træffes igen.",
                 "legal_review", "dpia_decision_stale", "GDPR art. 35(1)")
        dpia_required = sc["assessment"] == "presumed_required"
        dpia_status = "pending_controller_decision"
        reason = (f"{_ASSESSMENT_LABEL[sc['assessment']].capitalize()} ({len(sc['met'])} af 9 EDPB-kriterier"
                  + (f": {', '.join(c['title'].lower() for c in sc['criteria'] if c['met'])}" if sc["met"] else "") + "). "
                  + ("DPIA lægges til grund, indtil den dataansvarlige har truffet en dokumenteret beslutning."
                     if dpia_required else "Den dataansvarlige skal træffe og dokumentere beslutningen med DPO'ens rådgivning."))
        flag("DPIA-screening: " + _ASSESSMENT_LABEL[sc["assessment"]] + " – den dataansvarlige skal træffe en "
             "dokumenteret beslutning med DPO'ens rådgivning (art. 35(1)-(2)).",
             "legal_review", "dpia_controller_decision", "GDPR art. 35(1)-(2)")
    if pd and sc["policy_basis"] and not dpia_required:
        dpia_required, dpia_status = True, "required_by_policy"
        reason += " Intern politik kræver DPIA (ikke et lovkrav): " + "; ".join(p["title"] for p in sc["policy"] if p["met"]) + "."
    facts["gdpr.dpia_status"] = dpia_status
    setf("gdpr.dpia_required", dpia_required, reason, "GDPR art. 35(1), (3) og (4); Datatilsynets liste; EDPB WP248 rev.01")
    if pd and answers.get("data_subject_count") is None:
        flag("Antal registrerede er ikke oplyst (data_subject_count) – stort omfang antaget i DPIA-screeningen.")

    # ---------------- Pension og forsikring ----------------
    underwriting = "underwriting_life_health" in use_cases
    setf("use.underwriting", underwriting, "Risikovurdering/prisfastsættelse af personer i liv- og sundhedsforsikring." if underwriting else "Ikke anvendt til risikovurdering/prisfastsættelse.", "Solvens II; FAL; AI Act bilag III 5(c)")
    claims = bool(use_cases & CLAIMS_USES)
    setf("use.claims", claims, "Anvendes i skadesbehandling (TAE/sundhed/kritisk sygdom)." if claims else "Ikke anvendt i skadesbehandling.", "FIL § 43 (god skik)")
    facts["use.pension_advice"] = "pension_advice" in use_cases
    facts["use.investment"] = "investment" in use_cases
    facts["use.actuarial"] = "actuarial" in use_cases
    facts["use.aml"] = "aml_monitoring" in use_cases
    facts["use.marketing"] = "marketing" in use_cases
    facts["use.hr"] = bool(use_cases & {"recruitment_hr", "employee_monitoring"})
    facts["use.insurance_value_chain"] = bool(use_cases & VALUE_CHAIN_USES)
    facts["pen.non_life_health"] = bool(underwriting and (lines is None or "health" in _as_list(lines)))

    if underwriting or claims:
        gen = answers.get("genetic_family_history")
        if gen is None:
            setf("dk.fal3a_risk", True, "Ikke afklaret om oplysninger om arveanlæg eller slægtninges sygdomme indgår – behandles konservativt.", "Forsikringsaftaleloven § 3 a")
            flag("Afklar om oplysninger om arveanlæg eller slægtninges sygdomme kan indgå (FAL § 3 a – gælder både tegning og skadesbehandling).")
        elif gen:
            setf("dk.fal3a_risk", True, "Oplysninger om arveanlæg eller slægtninges sygdomme kan indgå.", "Forsikringsaftaleloven § 3 a")
            flag("FAL § 3 a: oplysninger, der kan belyse arveanlæg og risiko for sygdom (herunder slægtninges sygdomme), må hverken "
                 "anvendes ved tegning eller efter aftaleindgåelse – juridisk vurdering påkrævet.", "legal_review", "fal3a", "Forsikringsaftaleloven § 3 a")
        else:
            setf("dk.fal3a_risk", False, "Oplyst, at oplysninger om arveanlæg og slægtninges sygdomme ikke indgår.", "Forsikringsaftaleloven § 3 a")
    else:
        facts["dk.fal3a_risk"] = False

    if special and (underwriting or claims):
        basis9 = _as_list(answers.get("art9_basis"))
        if not basis9:
            flag("Angiv grundlaget i art. 9(2) for helbredsoplysninger (art9_basis) – der er ingen standard.")
        elif "unknown" in basis9:
            flag("Grundlaget i art. 9(2) for helbredsoplysninger er ikke vurderet – juridisk vurdering påkrævet (databeskyttelsesloven § 7).",
                 "legal_review", "art9_basis", "GDPR art. 9(2); databeskyttelsesloven § 7")
        facts["gdpr.art9_basis"] = basis9

    ibip = answers.get("ibip")
    facts["pen.ibip"] = bool(facts["use.pension_advice"] and ibip in ("yes", "unknown", None))
    if facts["use.pension_advice"] and ibip in UNKNOWN:
        flag("Det er ikke afklaret, om rådgivningen omfatter forsikringsbaserede investeringsprodukter (ibip) – IDD art. 30 antages.")

    sii_applicable = purchased or ext is True
    sii_out = answers.get("sii_outsourcing")
    facts["sii.outsourcing"] = bool(sii_applicable and sii_out in ("yes", "unknown", None))
    sii_crit = answers.get("sii_critical_function")
    facts["sii.critical_operational_function"] = bool(facts["sii.outsourcing"] and sii_crit in ("yes", "unknown", None))
    if sii_applicable and sii_out in UNKNOWN:
        flag("Det er ikke afklaret, om leverandøren udfører en funktion for selskabet (sii_outsourcing) – outsourcing efter Solvens II antages.")
    elif facts["sii.outsourcing"] and sii_crit in UNKNOWN:
        flag("Det er ikke afklaret, om den outsourcede funktion er kritisk eller vigtig efter Solvens II (sii_critical_function) – det antages.")

    if use_cases & {"actuarial", "investment"}:
        prov = answers.get("affects_provisions")
        if prov is None and "actuarial" in use_cases:
            setf("sii.provisions_impact", True, "Aktuarmodel – påvirkning af hensættelser ikke afklaret; antages.", "Solvens II art. 48, 82")
            flag("Afklar om modellen påvirker hensættelser eller solvenskapitalkrav (affects_provisions).")
        else:
            setf("sii.provisions_impact", bool(prov), "Påvirker hensættelser/solvensberegning." if prov else "Påvirker ikke hensættelser/solvensberegning.", "Solvens II art. 48, 82")
    else:
        facts["sii.provisions_impact"] = False

    facts["sii.key_function"] = answers.get("key_function")
    facts["fin.decision_model"] = bool(
        use_cases & {"underwriting_life_health", "claims_disability", "claims_health", "pension_advice", "actuarial",
                     "investment", "fraud_detection", "aml_monitoring"}
    )

    # ---------------- Governance-niveau (intern politik) ----------------
    if risk in ("prohibited", "high", "undetermined") or facts["dora.supports_cif"]:
        tier, months = 1, 12
    elif risk == "limited" or facts["gdpr.dpia_required"] or facts["fin.decision_model"] or (third and pd):
        tier, months = 2, 24
    else:
        tier, months = 3, 36
    if risk == "prohibited":
        open_points.insert(0, "FORBUDT PRAKSIS – systemet må ikke anvendes. Eskalér til AI-komité/direktion."
                           if not pending_review else
                           "MULIG FORBUDT PRAKSIS – systemet må ikke tages i brug, før Legal har vurderet det. Eskalér til AI-komité.")

    status = status_from(issues)
    return Classification(facts=facts, rationale=why, governance_tier=tier, review_interval_months=months,
                          open_points=open_points, as_of=as_of_d.isoformat(), rule_version=knowledge.rule_version(),
                          status=status, issues=issues)


def status_from(issues: list[Issue]) -> str:
    """Vurderingens status ud fra de åbne forhold (modstrid > manglende svar > juridisk vurdering)."""
    kinds = {i.kind for i in issues}
    return ("inconsistent" if "inconsistency" in kinds else "pending_answers" if "missing_answer" in kinds
            else "pending_legal_review" if "legal_review" in kinds else "complete")


_ASSESSMENT_LABEL = {
    "required": "DPIA påkrævet",
    "presumed_required": "DPIA formodes påkrævet",
    "judgement_required": "vurdering påkrævet",
    "not_indicated": "ikke indikeret – afventer dokumenteret vurdering",
}


def _ctx(answers: Mapping[str, Any], facts: Mapping[str, Any] | None = None) -> dict[str, Any]:
    return answer_context(dict(facts or {}), dict(answers))


def _gating(rules: dict[str, Any], answers: Mapping[str, Any]) -> list[str]:
    out = []
    ctx = _ctx(answers)
    for g in rules["risk_gating"]:
        if isinstance(g, str):
            out.append(g)
        elif evaluate(g.get("when"), ctx):
            out.append(g["question"])
    return out


def _incident_rule(facts: Mapping[str, Any], risk: str) -> str:
    """Tekst til ServiceNow: hvilken hændelsespligt gælder (knowledge/rules/incidents.yaml)."""
    if risk != "high":
        return "dora_only"
    return "provider_art73" if facts.get("ai_act.is_provider") else "deployer_art26_5"


def _transparency(answers: dict[str, Any]) -> bool:
    uc = set(_as_list(answers.get("use_cases")))
    # Ubesvaret tæller som ja (konservativt, specs/009)
    return bool(answers.get("interacts_with_persons") is not False or answers.get("generates_content") is not False
                or uc & {"emotion_recognition", "biometric_categorisation"})

"""Deterministisk klassifikation af et AI-system.

Klassifikationen er bevidst regelbaseret (ikke LLM-baseret): samme svar, registrerede beslutninger, vurderingsdato og
vidensbase giver altid samme resultat, og hver konklusion har en begrundelse med henvisning til retsgrundlaget.
Agenten forklarer og indsamler – den beslutter ikke.

Ved manglende eller usikre svar vælges den konservative tolkning, og der oprettes et åbent punkt. Modstridende svar
giver status "inconsistent"; forhold, der kræver juridisk vurdering, giver "pending_legal_review" (specs/011 FR-8).
Fortolkningsregler ligger i knowledge/rules/classification.yaml; nye fakta er dokumenteret i
specs/011-legal-remediation/data-model.md.

Opbygning (specs/019): `classify()` kører en række navngivne trin i fast rækkefølge – AI Act (`_scope` …
`_transparency_and_persons`), DORA (`_dora`), GDPR (`_personal_data` … `_dpia`), sektorregler
(`_pension_and_insurance`) og styringsniveau (`_governance_tier`). Trinene deler arbejdstilstanden `_State`, hvor
mellemresultaterne, som senere trin bygger på, er erklæret. Hvert trin kan gennemgås for sig mod det retsgrundlag,
dets docstring nævner. `scripts/golden_master.py` beviser, at en omstrukturering ikke ændrer resultatet.
"""
from __future__ import annotations

from datetime import date
from typing import Any, Mapping

from . import knowledge
from .conditions import evaluate
from .dpia import context as answer_context
from .dpia import screen as dpia_screen
from .dpia import unknown_labels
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


class _State:
    """Arbejdstilstanden for én klassifikation, delt af trinene i `classify()`.

    Trinene skriver fakta (`facts`), begrundelser (`why`), åbne punkter og forhold (`issues`). Mellemresultater,
    som senere trin bygger på, ligger som attributter og er erklæret her, så afhængighederne mellem trinene kan
    ses ét sted. Rækkefølgen af kald har betydning: begrundelser og forhold vises i den rækkefølge, de opstår, og
    forholdenes løbenumre afhænger af den.
    """

    def __init__(self, answers: dict[str, Any], decisions: Mapping[str, Decision] | None, as_of: date,
                 provisional: frozenset[str]) -> None:
        self.answers = dict(answers)          # kopi – konsistenstjek kan erstatte svar (assume)
        self.decisions = dict(decisions or {})
        self.as_of = as_of
        self.provisional = provisional
        self.rules = knowledge.classification_rules()
        self.facts: dict[str, Any] = {}
        self.why: list[Rationale] = []
        self.open_points: list[str] = []
        self.issues: list[Issue] = []
        # Mellemresultater (sat af trinet i parentes)
        self.use_cases: set[str] = set()            # (_inputs)
        self.gating_missing: list[str] = []         # (_inputs) spørgsmål, der skal besvares før risikoklassen
        self.in_scope = False                       # (_scope)
        self.purchased = False                      # (_roles) købt eller SaaS
        self.annex_direct: list[str] = []           # (_annex_iii) bilag III-punkter fra egen anvendelse
        self.feeds: list[str] = []                  # (_annex_iii) bilag III-vurderinger, output indgår i
        self.annex: list[str] = []                  # (_annex_iii) samlede bilag III-punkter
        self.inherent: list[str] = []               # (_profiling) punkter, der i sig selv er profilering
        self.d_status = "not_applicable"            # (_art6_3)
        self.derogation_opts: set[str] = set()      # (_art6_3)
        self.prohibited: set[str] = set()           # (_prohibitions) angivne forbudte praksisser i kraft
        self.hits: list[dict] = []                  # (_prohibitions) krydstjek, der giver forbud
        self.pending_hits: list[dict] = []          # (_prohibitions) krydstjek, der afventer Legal
        self.risk = "undetermined"                  # (_risk_class)
        self.pending_review = False                 # (_risk_class)
        self.affects: Any = None                    # (_transparency_and_persons) svaret affects_natural_persons
        self.ext: Any = None                        # (_dora) svaret external_services
        self.third = False                          # (_dora) IKT-tredjepartsleverandør
        self.pd = True                              # (_personal_data)
        self.special = False                        # (_special_categories_and_minors)
        self.underwriting = False                   # (_pension_and_insurance)
        self.claims = False                         # (_pension_and_insurance)

    def setf(self, name: str, value: Any, reason: str, ref: str | None = None) -> None:
        """Sæt et faktum med begrundelse og retsgrundlag (vises i dossieret)."""
        self.facts[name] = value
        self.why.append(Rationale(fact=name, value=value, reason=reason, reference=ref))

    def flag(self, message: str, kind: str = "missing_answer", id: str | None = None, ref: str | None = None) -> None:
        """Registrér et åbent forhold. `kind` styrer vurderingens status (se `status_from`)."""
        if message not in self.open_points:
            self.open_points.append(message)
        self.issues.append(Issue(kind=kind, id=id or f"{kind}.{len(self.issues) + 1}", message=message, reference=ref))

    def holds(self, kind: str, dec: Decision | None, basis: Any) -> bool:
        """Beslutningen gælder for grundlaget – eller foreløbigt, indtil nye spørgsmål er besvaret (specs/014 FR-1).

        En beslutning er bundet til de svar, den bygger på (`basis`). Ændres de, bortfalder den – medmindre
        `lifecycle.recompute` har afgjort, at den stadig ville holde under svaret på et nyt, ubesvaret spørgsmål.
        """
        if dec is None:
            return False
        if dec.basis == basis:
            return True
        if kind in self.provisional:
            self.flag(f"{_DECISION_LABEL.get(kind, kind)} gælder foreløbigt: den er truffet, før nye spørgsmål kom til. "
                      "Besvar dem i registreringen – ændrer svarene grundlaget, bortfalder beslutningen.",
                      "missing_answer", f"{kind}_decision_provisional")
            return True
        return False


def classify(answers: dict[str, Any], decisions: Mapping[str, Decision] | None = None,
             as_of: date | str | None = None, provisional: frozenset[str] = frozenset()) -> Classification:
    """Klassificér et AI-system ud fra svar, registrerede beslutninger og vurderingsdato.

    Trinene kører i fast rækkefølge; hvert trin bygger på de foregående (se `_State`). `provisional`:
    beslutningstyper, der gælder foreløbigt, selv om grundlaget er ændret, fordi de stadig ville holde under et svar
    på et nyt, ubesvaret spørgsmål (specs/014 FR-1; afgøres af `lifecycle.recompute`).
    """
    as_of_d = _as_date(as_of) or date.today()
    s = _State(answers, decisions, as_of_d, provisional)
    # AI Act
    _inputs(s)
    _scope(s)
    _roles(s)
    _gpai(s)
    _synthetic_media(s)
    _annex_iii(s)
    _profiling(s)
    _art6_3(s)
    _prohibitions(s)
    _risk_class(s)
    _art111_2(s)
    _transparency_and_persons(s)
    # DORA
    _dora(s)
    # GDPR
    _personal_data(s)
    _transfers(s)
    _art22(s)
    _special_categories_and_minors(s)
    _dpia(s)
    # Sektorregler og intern politik
    _pension_and_insurance(s)
    tier, months = _governance_tier(s)
    return Classification(facts=s.facts, rationale=s.why, governance_tier=tier, review_interval_months=months,
                          open_points=s.open_points, as_of=as_of_d.isoformat(), rule_version=knowledge.rule_version(),
                          status=status_from(s.issues), issues=s.issues)


# =====================================================================================================================
# AI Act
# =====================================================================================================================

def _apply_consistency(a: dict[str, Any], rules: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Normalisér ældre svar og anvend konsistenstjekkenes antagelser (`assume`) på `a` (ændres). Returnerer de
    tjek, der slog ud."""
    mod_raw = a.get("modifies_purchased_system")
    if isinstance(mod_raw, bool):  # svar fra før specs/011 (ja/nej)
        a["modifies_purchased_system"] = "substantial" if mod_raw else "none"
    hits = []
    for chk in rules.get("consistency_checks", []):
        if evaluate(chk["when"], _ctx(a)):
            for k, v in (chk.get("assume") or {}).items():
                a[k] = v
            hits.append(chk)
    return hits


def effective_answers(answers: Mapping[str, Any]) -> dict[str, Any]:
    """Svarene, som klassifikationen lægger til grund – efter konsistenstjekkenes antagelser (specs/021 F5).
    Bruges af DPIA-screening, -dokument og risikoforslag, så de ikke viser et andet grundlag end vurderingen."""
    a = dict(answers)
    _apply_consistency(a, knowledge.classification_rules())
    return a


def _inputs(s: _State) -> None:
    """Konsistenstjek (specs/011 FR-8) og afledte input – før selve klassifikationen.

    Modstridende svar (knowledge/rules/classification.yaml: `consistency_checks`) giver et forhold af typen
    "inconsistency" og kan erstatte svar med en konservativ antagelse (`assume`).
    """
    a = s.answers
    for chk in _apply_consistency(a, s.rules):
        s.flag(f"Modstridende svar: {chk['message']}", "inconsistency", chk["id"], chk.get("reference"))
    s.use_cases = set(_as_list(a.get("use_cases")))
    s.gating_missing = [g for g in _gating(s.rules, a) if not _as_list(a.get(g))]


def _scope(s: _State) -> None:
    """Er systemet et AI-system (AI Act art. 3(1))? Ukendt teknik og grænsetilfælde behandles som AI-system."""
    techniques = set(_as_list(s.answers.get("techniques")))
    if not techniques:
        s.setf("ai_act.in_scope", True, "Teknik ikke oplyst – behandles konservativt som AI-system.", "Art. 3(1)")
        s.setf("ai_act.scope_review_needed", True, "Teknik skal afklares.", "Art. 3(1)")
        s.flag("Teknik er ikke oplyst (techniques).")
    elif techniques & AI_TECHNIQUES:
        s.setf("ai_act.in_scope", True, "Systemet anvender maskinlæring/generativ AI, der udleder output fra input.", "Art. 3(1)")
        s.setf("ai_act.scope_review_needed", False, "Entydigt AI-system.", "Art. 3(1)")
    elif techniques <= {"rules_only"}:
        s.setf("ai_act.in_scope", False, "Udelukkende manuelt definerede regler – falder uden for AI-systemdefinitionen.", "Art. 3(1), betragtning 12")
        s.setf("ai_act.scope_review_needed", False, "Entydigt uden for scope.", "Art. 3(1)")
    else:
        s.setf("ai_act.in_scope", True, "Klassisk statistik/optimering – grænsetilfælde; behandles konservativt som AI-system indtil afklaring.", "Art. 3(1); Kommissionens retningslinjer om AI-systemdefinitionen")
        s.setf("ai_act.scope_review_needed", True, "Grænsetilfælde kræver juridisk afklaring.", "Art. 3(1)")
        s.flag("Det skal afklares juridisk, om systemet er et AI-system (art. 3(1)).", "legal_review", "scope_review", "Art. 3(1)")
    s.in_scope = s.facts["ai_act.in_scope"]


def _roles(s: _State) -> None:
    """Udbyder eller idriftsætter (AI Act art. 3(3)-(4) og art. 25(1); specs/011 FR-5).

    Et købt system gør virksomheden til udbyder, hvis det markedsføres under eget navn, ændres væsentligt eller
    bruges til et andet formål. Er det ikke afklaret, antages udbyderrollen.
    """
    a = s.answers
    sourcing = a.get("sourcing")
    mod = a.get("modifies_purchased_system")
    s.purchased = sourcing in ("purchased", "saas")
    if sourcing in ("in_house", "open_source"):
        provider, p_reason, p_ref = True, "Udviklet internt eller bygget på en open source-model – virksomheden udvikler systemet.", "Art. 3(3)"
    elif a.get("markets_under_own_name"):
        provider, p_reason, p_ref = True, "Stilles til rådighed under virksomhedens navn.", "Art. 3(3), art. 25(1)(a)"
    elif mod in ("substantial", "purpose_change"):
        provider = True
        p_reason = ("Væsentlig ændring af et købt system." if mod == "substantial"
                    else "Det købte system bruges til et andet formål end leverandørens.")
        p_reason += " Bliver systemet derved højrisiko, er virksomheden udbyder efter art. 25(1)(b)/(c)."
        p_ref = "Art. 25(1)(b)-(c)"
    elif sourcing is None:
        provider, p_reason, p_ref = True, "Anskaffelsesform ikke oplyst – udbyderrolle antages.", "Art. 3(3)"
        s.flag("Anskaffelsesform er ikke oplyst (sourcing) – udbyderrolle antaget.")
    elif s.purchased and mod in UNKNOWN:
        provider, p_reason, p_ref = True, "Det er ikke afklaret, om det købte system ændres væsentligt eller bruges til et nyt formål – udbyderrolle antages.", "Art. 25(1)"
        s.flag("Det er ikke afklaret, om det købte system ændres eller bruges til et nyt formål (modifies_purchased_system) – "
               "udbyderrolle antaget (art. 25(1)).")
    else:
        provider, p_reason, p_ref = False, "Anskaffet og anvendt inden for leverandørens formål (konfiguration er ikke en væsentlig ændring).", "Art. 3(4), art. 25(1)"
    s.setf("ai_act.is_provider", provider and s.in_scope, p_reason, p_ref)
    s.setf("ai_act.is_deployer", s.in_scope, "Virksomheden anvender systemet under egen myndighed.", "Art. 3(4)")
    s.facts["ai_act.role"] = ("provider_and_deployer" if s.facts["ai_act.is_provider"]
                              else ("deployer" if s.in_scope else "n/a"))


def _gpai(s: _State) -> None:
    """Generelle AI-modeller (GPAI, art. 3(63), art. 53) og den samlede rolleliste (art. 3(68): downstream-udbyder)."""
    a, f = s.answers, s.facts
    s.setf("ai_act.uses_gpai", bool(a.get("uses_gpai")) and s.in_scope, "Bygger på general-purpose AI-model." if a.get("uses_gpai") else "Ingen GPAI-model.", "Art. 3(63)")
    s.setf("ai_act.gpai_provider", bool(a.get("develops_gpai")), "Udvikler selv GPAI-model til andre." if a.get("develops_gpai") else "Udvikler ikke GPAI-model.", "Art. 53")
    roles = []
    if f["ai_act.is_provider"]:
        roles.append("provider")
    if s.in_scope:
        roles.append("deployer")
    if f["ai_act.is_provider"] and f["ai_act.uses_gpai"]:
        roles.append("downstream_provider")
    if f["ai_act.gpai_provider"]:
        roles.append("gpai_provider")
    s.setf("ai_act.roles", roles, "Roller efter AI Act." + (" Systemet bygger på en GPAI-model – virksomheden er downstream-udbyder af systemet."
                                                           if "downstream_provider" in roles else ""), "Art. 3(3)-(4), 3(68), 25")


def _synthetic_media(s: _State) -> None:
    """Kan systemet lave realistiske billeder, video eller lyd af personer (art. 50(2) og (4); specs/011 FR-1)?"""
    rule = s.rules["synthetic_media_capable"]
    capable = s.in_scope and evaluate(rule["when"], _ctx(s.answers, s.facts))
    s.setf("ai_act.synthetic_media_capable", capable,
           "Kan generere eller redigere realistiske billeder, video eller lyd af personer." if capable
           else "Genererer ikke realistiske billeder, video eller lyd af personer.", rule["reference"])
    s.facts["ai_act.deepfake_possible"] = bool(
        s.in_scope and set(_as_list(s.answers.get("synthetic_media"))) & {"images", "video", "audio", "unknown"})


def _annex_iii(s: _State) -> None:
    """Højrisikoanvendelser i bilag III – direkte, via liv-/sundhedsforsikring (pkt. 5(c)) eller fordi output indgår
    i en anden bilag III-vurdering (art. 6(2)). Ukendte dækninger ved tegning behandles som 5(c)."""
    a = s.answers
    s.annex_direct = [ANNEX_III[u][0] for u in sorted(s.use_cases) if u in ANNEX_III]
    lines = a.get("insurance_lines")
    if "underwriting_life_health" in s.use_cases:
        covers = set(_as_list(lines)) & RISK_COVERS
        if lines is None:
            s.annex_direct.append("5c")
            s.setf("pen.life_health_cover", True, "Dækninger ikke oplyst – tegning behandles konservativt som liv-/sundhedsforsikring.", "AI Act bilag III pkt. 5(c)")
            s.flag("Dækninger ved tegning er ikke oplyst (insurance_lines) – bilag III 5(c) antaget.")
        elif covers:
            s.annex_direct.append("5c")
            s.setf("pen.life_health_cover", True, f"Risikovurdering/prisfastsættelse af dækninger: {', '.join(sorted(covers))}.", "AI Act bilag III pkt. 5(c)")
        else:
            s.setf("pen.life_health_cover", False, "Tegning omfatter kun ren opsparing uden risikodækning – ikke liv-/sundhedsforsikring i bilag III's forstand.", "AI Act bilag III pkt. 5(c)")
    else:
        s.facts["pen.life_health_cover"] = False
    s.feeds = sorted(set(_as_list(a.get("feeds_annex_iii_decision"))) - {"none"})
    if s.feeds:
        s.setf("ai_act.feeds_annex_iii", s.feeds, f"Output indgår i en bilag III-vurdering ({', '.join(s.feeds)}) – systemet er selv omfattet, "
               "medmindre undtagelsen for forberedende opgaver (art. 6(3)(d)) godkendes.", "Art. 6(2)-(3), bilag III")
    s.annex = sorted(set(s.annex_direct) | set(s.feeds))
    s.facts["ai_act.annex_iii"] = s.annex
    if "biometric_verification" in s.use_cases:
        s.setf("ai_act.biometric_verification", True, "Biometrisk verifikation (1:1) er ikke omfattet af bilag III pkt. 1(a). Biometriske data er stadig følsomme (GDPR art. 9).", "AI Act bilag III pkt. 1(a)")


def _use_case_names(ids: list[str]) -> str:
    opts = knowledge.questionnaire().by_id()["use_cases"].options or {}
    return ", ".join(opts.get(u, u).split(" (")[0].lower() for u in ids)


def _profiling(s: _State) -> None:
    """Effektiv profilering: svaret, indbygget profilering (rules: `inherent_profiling` for AI Act-bilag III og
    `gdpr_profiling.inherent` for GDPR art. 4(4)), eller ukendt for et bilag III-system eller en anvendelse, der
    typisk er profilering (`gdpr_profiling.presumed`) – konservativt (specs/021 F4).
    Profilering udelukker art. 6(3)-undtagelsen (art. 6(3), sidste afsnit)."""
    profiling = s.answers.get("profiling")
    gp = s.rules["gdpr_profiling"]
    persons = s.answers.get("personal_data") is not False and s.answers.get("affects_natural_persons") is not False
    uc = set(_as_list(s.answers.get("use_cases"))) if persons else set()
    gdpr_inherent = sorted(uc & set(gp["inherent"]["use_cases"]))
    presumed = sorted(uc & set(gp["presumed"]["use_cases"]))
    ip = s.rules["inherent_profiling"]
    s.inherent = sorted(set(s.annex_direct) & set(ip["annex"]))
    if s.inherent:
        s.setf("ai_act.inherent_profiling", True, f"Bilag III pkt. {', '.join(s.inherent)}: {ip['reason']}", ip["reference"])
        if profiling is False:
            s.open_points.append(f"Svaret 'ingen profilering' er tilsidesat: bilag III pkt. {', '.join(s.inherent)} er i sig selv "
                                 "profilering, så art. 6(3)-undtagelsen kan ikke anvendes.")
    elif profiling is None and s.annex:
        s.flag("Profilering er ikke oplyst – undtagelse efter art. 6(3) kan ikke vurderes.")
    if gdpr_inherent:
        s.setf("gdpr.inherent_profiling", True, f"Anvendelsen ({_use_case_names(gdpr_inherent)}): {gp['inherent']['reason']}",
               gp["reference"])
        if profiling is False and not s.inherent:
            s.open_points.append(f"Svaret 'ingen profilering' er tilsidesat: anvendelsen ({_use_case_names(gdpr_inherent)}) er i sig "
                                 "selv profilering efter GDPR art. 4(4).")
    elif presumed and profiling is False and not s.inherent:
        s.open_points.append(f"Der er svaret nej til profilering, men anvendelsen ({_use_case_names(presumed)}) indebærer typisk "
                             "profilering (GDPR art. 4(4)). Kontrollér svaret – det afgør bl.a. DPIA-screeningen.")
    # GDPR-begrebet (art. 4(4)) afhænger ikke af AI Act-scope.
    s.facts["ai_act.profiling_effective"] = (bool(s.inherent) or bool(gdpr_inherent) or profiling is True
                                             or (profiling is None and ((bool(s.annex) and s.in_scope) or bool(presumed))))


_ART6_3_REASON = {
    "not_applicable": "Ikke omfattet af bilag III.",
    "not_claimed": "Undtagelsen er ikke gjort gældende eller kan ikke anvendes.",
    "claimed": "Undtagelsen er gjort gældende og afventer godkendelse – systemet behandles som højrisiko.",
    "approved": "Art. 6(4)-vurderingen er godkendt af Legal/Compliance.",
    "rejected": "Legal/Compliance har afvist undtagelsen.",
}


def _art6_3(s: _State) -> None:
    """Undtagelsen fra højrisiko i art. 6(3) som tilstand (specs/011 FR-2).

    not_applicable → not_claimed → claimed → approved/rejected. Undtagelsen kan kun gøres gældende, når alle
    betingelser er opfyldt; derefter kræver den en Legal-beslutning, bundet til grundlaget (`derogation_basis`).
    Indtil godkendelse behandles systemet som højrisiko.
    """
    a, f = s.answers, s.facts
    profiling = a.get("profiling")
    s.derogation_opts = set(_as_list(a.get("annex_iii_derogation"))) & DEROGATION_OPTIONS
    d_basis = derogation_basis(a, s.annex)
    f["ai_act.art6_3_basis"] = d_basis
    if not s.annex:
        d_status = "not_applicable"
    elif not s.derogation_opts:
        d_status = "not_claimed"
    else:
        blockers = []
        if profiling is None and not s.inherent:
            blockers.append("det er ikke oplyst, om systemet profilerer (profiling)")
        elif f["ai_act.profiling_effective"]:
            blockers.append("systemet profilerer (art. 6(3), sidste afsnit)")
        mi = a.get("art6_3_material_influence")
        if mi == "yes":
            blockers.append("output kan påvirke beslutningens udfald væsentligt (art. 6(3), 1. afsnit)")
        elif mi in UNKNOWN:
            blockers.append("det er ikke afklaret, om output påvirker beslutningens udfald væsentligt (art6_3_material_influence)")
        if not str(a.get("art6_3_no_significant_risk") or "").strip():
            blockers.append("begrundelsen for, at der ikke er væsentlig risiko, mangler (art6_3_no_significant_risk)")
        if not f["ai_act.is_provider"] and not (a.get("provider_art6_4_ref") and a.get("provider_eu_db_ref")):
            blockers.append("leverandørens dokumenterede vurdering (art. 6(4)) og registrering i EU-databasen (art. 49(2)) foreligger ikke")
        if blockers:
            d_status = "not_claimed"
            s.open_points.append("Art. 6(3)-undtagelsen kan ikke gøres gældende: " + "; ".join(blockers) + ". Systemet behandles som højrisiko.")
        else:
            dec = s.decisions.get("art6_3")
            if s.holds("art6_3", dec, d_basis):
                d_status = "approved" if dec.outcome == "approved" else "rejected"
                if d_status == "approved" and f["ai_act.is_provider"] and not (dec.reference or "").strip():
                    # specs/014 FR-9: en opfølgning, ikke et juridisk spørgsmål – den holder ikke status i "afventer Legal"
                    s.open_points.append("Opfølgning: Registreringen i EU-databasen (art. 49(2)) afventer. Det er uafklaret, hvornår "
                                         "den kan og skal ske, fordi højrisikoreglerne først gælder fra 2. december 2027 (U-1). "
                                         "Registrér referencen på art. 6(3)-beslutningen, når den foreligger (art. 49(2); art. 113).")
            else:
                d_status = "claimed"
                if dec:
                    s.flag("Beslutningen om art. 6(3)-undtagelsen er bortfaldet, fordi de svar, den bygger på, er ændret – den skal træffes igen.",
                           "legal_review", "art6_3_decision_stale", "Art. 6(3)-(4)")
                s.flag("Art. 6(3)-undtagelsen er gjort gældende, men ikke godkendt af Legal/Compliance. Systemet behandles som højrisiko, "
                       "indtil art. 6(4)-vurderingen er godkendt.", "legal_review", "art6_3_claimed", "Art. 6(3)-(4)")
    s.d_status = d_status
    s.setf("ai_act.art6_3_status", d_status, _ART6_3_REASON[d_status], "Art. 6(3)-(4)")


def _prohibitions(s: _State) -> None:
    """Forbudte praksisser (art. 5): angivne praksisser og krydstjek af svarene (rules: `prohibition_crosschecks`).

    Et forbud, der først gælder senere (art. 113(3)(a)), giver et åbent punkt i stedet. Et krydstjek kan have en
    undtagelse (til Legal) eller udfaldet "afventer juridisk vurdering".
    """
    practice_from = {k: _as_date(v) for k, v in (s.rules.get("practice_applies_from") or {}).items()}
    for p in sorted(set(_as_list(s.answers.get("prohibited_practices"))) - {"none"}):
        start = practice_from.get(p)
        if start and s.as_of < start:
            s.open_points.append(f"Forbuddet '{p}' gælder først fra {start.isoformat()} (art. 113(3)(a)) – systemet skal være ændret inden da.")
        else:
            s.prohibited.add(p)
    ctx = answer_context(s.facts, s.answers)
    for rule in s.rules.get("prohibition_crosschecks", []):
        start = _as_date(rule.get("applies_from"))
        if not evaluate(rule["when"], ctx):
            continue
        if start and s.as_of < start:
            s.open_points.append(f"{rule['reason']} Forbuddet gælder fra {start.isoformat()} ({rule['reference']}) – skal afklares inden da.")
            continue
        if rule.get("exception") and evaluate(rule["exception"], ctx):
            s.flag(rule["exception_open_point"], "legal_review", f"prohibition.{rule['id']}.exception", rule["reference"])
        elif rule.get("outcome") == "pending_legal_review":
            s.pending_hits.append(rule)
        else:
            s.hits.append(rule)


def _risk_class(s: _State) -> None:
    """Risikoklassen efter AI Act. Rækkefølgen er prioriteten:

    uden for scope → forbudt (angivet, krydstjek, afventer Legal) → ikke fastlagt (spørgsmål mangler) →
    bilag III (højrisiko, medmindre art. 6(3) er godkendt) → begrænset (art. 50) → minimal.
    """
    a, f = s.answers, s.facts
    pending_review = False
    if not s.in_scope:
        risk, reason, ref = "out_of_scope", "Ikke et AI-system.", "Art. 3(1)"
    elif s.prohibited:
        risk, reason, ref = "prohibited", f"Forbudt praksis angivet: {', '.join(sorted(s.prohibited))}.", "Art. 5"
    elif s.hits:
        risk = "prohibited"
        reason = " ".join(r["reason"] for r in s.hits)
        ref = "; ".join(r["reference"] for r in s.hits)
    elif s.pending_hits:
        risk, pending_review = "prohibited", True
        reason = " ".join(r["reason"] for r in s.pending_hits)
        ref = "; ".join(r["reference"] for r in s.pending_hits)
        s.flag("Mulig forbudt praksis afventer juridisk vurdering: " + reason, "legal_review", "prohibition_pending", ref)
    elif s.gating_missing:
        risk = "undetermined"
        reason = "Risikoklassen kan ikke fastlægges, før forbudte praksisser, anvendelsesområder og generering af billeder, video eller lyd er besvaret."
        ref = "Art. 5, art. 6"
        s.flag(f"Risikoklassen er ikke fastlagt – besvar {', '.join(s.gating_missing)}.")
    elif s.annex:
        if s.d_status == "approved":
            risk = "limited" if _transparency(a) else "minimal"
            reason = (f"Bilag III ({', '.join(s.annex)}), men art. 6(3)-undtagelsen ({', '.join(sorted(s.derogation_opts))}) er godkendt "
                      "af Legal/Compliance.")
            ref = "Art. 6(3)-(4)"
        else:
            risk = "high"
            reason = f"Anvendelse omfattet af bilag III pkt. {', '.join(s.annex)}."
            if "5c" in s.annex_direct:
                reason += " Risikovurdering og prisfastsættelse af personer i liv- og sundhedsforsikring."
            if s.feeds:
                reason += f" Output indgår i en bilag III-vurdering ({', '.join(s.feeds)})."
            if s.inherent:
                reason += " Anvendelsen er i sig selv profilering – art. 6(3)-undtagelsen kan ikke anvendes."
            elif f["ai_act.profiling_effective"]:
                reason += " Systemet profilerer – art. 6(3)-undtagelsen kan ikke anvendes."
            elif s.d_status == "claimed":
                reason += " Art. 6(3)-undtagelsen er gjort gældende, men endnu ikke godkendt."
            elif s.d_status == "rejected":
                reason += " Legal/Compliance har afvist art. 6(3)-undtagelsen."
            ref = "Art. 6(2), bilag III"
    elif _transparency(a):
        risk, reason, ref = "limited", "Interagerer med personer eller genererer syntetisk indhold.", "Art. 50"
    else:
        risk, reason, ref = "minimal", "Ingen forbudt praksis, bilag III-anvendelse eller gennemsigtighedsforpligtelse identificeret.", "Art. 95 (frivillige adfærdskodekser)"
    if risk in ("minimal", "limited") and not s.annex and s.use_cases & CLAIMS_USES:
        reason += " Skadesbehandling (TAE/sundhed) er ikke opført i bilag III, men er omfattet af sektorkrav og GDPR."
    s.risk, s.pending_review = risk, pending_review
    s.setf("ai_act.risk_class", risk, reason, ref)
    f["ai_act.prohibition_pending_review"] = pending_review
    s.setf("ai_act.art6_3_derogation", s.d_status == "approved",
           "Undtagelse fra højrisiko godkendt." if s.d_status == "approved" else "Ingen godkendt undtagelse.", "Art. 6(3)")


def _art111_2(s: _State) -> None:
    """Overgangsreglen i art. 111(2) for højrisikosystemer i brug før 2.12.2027 (specs/011 FR-3, specs/012 FR-3).

    Kræver ibrugtagning (art. 3(11)) – test under virkelige forhold tæller ikke (art. 3(57)) – ingen væsentlig
    designændring efter skæringsdatoen og Legals bekræftelse, bundet til grundlaget.
    """
    a = s.answers
    legacy, t_status, t_basis = False, "not_applicable", None
    tr = (s.rules.get("transitional") or {}).get("aia_111_2", {})
    if s.risk == "high" and tr:
        cutoff = _as_date(tr["cutoff"])
        raw_date = a.get("placed_on_market_date")
        pdate = _as_date(raw_date)
        change = a.get("significant_change_after_cutoff")
        stage = a.get("lifecycle_stage")
        pilot_use = a.get("pilot_real_use")
        t_status = "not_claimed"
        if raw_date and pdate is None:
            s.flag(f"Ibrugtagningsdatoen '{raw_date}' er ikke en gyldig dato (ÅÅÅÅ-MM-DD) – overgangsreglen i art. 111(2) er ikke anvendt.")
        elif pdate and pdate < cutoff:
            if pdate > s.as_of:
                s.open_points.append(f"Ibrugtagning er planlagt til {pdate.isoformat()} – overgangsreglen i art. 111(2) kan først "
                                     "vurderes, når systemet er taget i brug (vurderes igen ved genberegning).")
            elif stage == "pilot" and pilot_use in UNKNOWN:
                s.flag("Afklar, om piloten bruges på rigtige sager til sit formål (pilot_real_use) – test under virkelige forhold er "
                       "ikke ibrugtagning (art. 3(57)), så overgangsreglen i art. 111(2) er ikke anvendt.")
            elif stage == "pilot" and pilot_use == "no":
                s.open_points.append("Piloten er en test og ikke ibrugtagning (art. 3(11), 3(57)) – overgangsreglen i art. 111(2) "
                                     "kan ikke anvendes.")
            elif stage not in ("production", "pilot"):
                s.open_points.append("Systemet er ikke i drift – overgangsreglen i art. 111(2) kan ikke anvendes.")
            elif change in UNKNOWN:
                s.flag("Det er ikke afklaret, om designet ændres væsentligt fra 2.12.2027 – højrisikokravene antages at gælde (art. 111(2)).")
            elif change == "no":
                t_basis = {"placed_on_market_date": pdate.isoformat(), "lifecycle_stage": stage, "pilot_real_use": pilot_use,
                           "significant_change_after_cutoff": change}
                dec = s.decisions.get("art111_2")
                if s.holds("art111_2", dec, t_basis):
                    t_status = "confirmed" if dec.outcome == "confirmed" else "rejected"
                    legacy = t_status == "confirmed"
                    if legacy:
                        s.open_points.append(tr["open_point"])
                else:
                    t_status = "claimed"
                    if dec:
                        s.flag("Legals beslutning om overgangsreglen i art. 111(2) er bortfaldet, fordi de svar, den bygger på, er "
                               "ændret – den skal træffes igen.", "legal_review", "art111_2_decision_stale", tr["reference"])
                    s.flag("Overgangsreglen i art. 111(2) er gjort gældende, men ikke bekræftet af Legal. Højrisikokravene vises som "
                           "gældende/kommende krav, indtil Legal har bekræftet ibrugtagningsdatoen, og at senere ændringer ikke er "
                           "væsentlige designændringer.", "legal_review", "aia_111_2", tr["reference"])
    s.facts["ai_act.art111_2_status"] = t_status
    s.facts["ai_act.art111_2_basis"] = t_basis
    s.setf("ai_act.legacy_111_2", legacy, tr.get("reason", "") if legacy else {
        "claimed": "Overgangsreglen i art. 111(2) er gjort gældende og afventer Legals bekræftelse.",
        "rejected": "Legal har afvist overgangsreglen i art. 111(2).",
    }.get(t_status, "Overgangsreglen i art. 111(2) er ikke anvendt."), tr.get("reference", "Art. 111(2)"))


def _transparency_and_persons(s: _State) -> None:
    """Gennemsigtighed (art. 50), berørte personer, arbejdsplads, forklaringsret (art. 86), bias (art. 10(5)) og
    hændelsesregel (specs/011 FR-5). Ubesvarede spørgsmål om interaktion og indhold tæller som ja."""
    a, f = s.answers, s.facts
    in_scope = s.in_scope
    s.affects = a.get("affects_natural_persons")
    f["ai_act.transparency_obligation"] = bool(in_scope and _transparency(a))
    f["ai_act.interacts"] = bool(in_scope and a.get("interacts_with_persons") is not False)
    f["ai_act.generates_content"] = bool(in_scope and a.get("generates_content") is not False)
    f["ai_act.emotion_or_biometric_categorisation"] = bool(in_scope and s.use_cases & {"emotion_recognition", "biometric_categorisation"})
    if in_scope and None in (a.get("interacts_with_persons"), a.get("generates_content")):
        s.flag("Det er ikke oplyst, om systemet interagerer med personer eller genererer indhold – "
               "gennemsigtighedspligt (art. 50) antages.")
    f["ai_act.affects_persons"] = bool(in_scope and s.affects is not False)
    f["ai_act.workplace_use"] = bool(in_scope and ("employees" in _as_list(a.get("data_subjects"))
                                                   or s.use_cases & {"recruitment_hr", "employee_monitoring"}))
    f["ai_act.art86"] = bool(s.risk == "high" and s.affects is not False and a.get("legal_or_similar_effect") is not False
                             and any(not p.startswith("2") for p in s.annex))
    f["ai_act.bias_special_categories"] = bool(in_scope and a.get("bias_special_categories") is True)
    f["ai_act.incident_rule"] = _incident_rule(f, s.risk)


# =====================================================================================================================
# DORA
# =====================================================================================================================

def _dora(s: _State) -> None:
    """DORA: AI-systemet er et IKT-aktiv (art. 8). Kritisk/vigtig funktion (art. 3(22)) og IKT-tredjepart (art. 28)
    antages, når de ikke er afklaret."""
    a = s.answers
    s.setf("dora.in_scope", True, "Forsikrings-/pensionsselskab er finansiel enhed – AI-systemet er et IKT-aktiv.", "DORA art. 2, art. 8")
    cif = a.get("supports_critical_function")
    if cif in UNKNOWN:
        s.setf("dora.supports_cif", True, "Ikke afklaret – behandles konservativt som kritisk/vigtig funktion.", "DORA art. 3(22)")
        s.facts["dora.cif_unknown"] = True
        s.flag("Det er ikke afklaret, om systemet understøtter en kritisk eller vigtig funktion.")
    else:
        s.setf("dora.supports_cif", cif == "yes", "Oplyst af forretningen.", "DORA art. 3(22)")
        s.facts["dora.cif_unknown"] = False
    s.ext = a.get("external_services")
    third = s.purchased or bool(a.get("vendor")) or s.ext is True
    if third:
        third_reason = "Ekstern IKT-leverandør indgår."
    elif s.ext is None:
        third = True
        third_reason = "Ikke oplyst, om systemet kalder eksterne tjenester eller modeller – IKT-tredjepartsleverandør antages."
        s.flag("Det er ikke oplyst, om systemet kalder eksterne tjenester eller AI-modeller (external_services) – "
               "IKT-tredjepartsleverandør antages (DORA art. 28).")
    else:
        third_reason = "Ingen ekstern IKT-leverandør eller tjeneste."
    s.third = third
    s.setf("dora.third_party", third, third_reason, "DORA art. 28")


# =====================================================================================================================
# GDPR
# =====================================================================================================================

def _personal_data(s: _State) -> None:
    """Behandler systemet personoplysninger (GDPR art. 4(1))? Et manglende svar tæller som ja."""
    pd_answer = s.answers.get("personal_data")
    s.pd = pd_answer is not False
    if pd_answer is None:
        s.setf("gdpr.personal_data", True, "Ikke oplyst – personoplysninger antages.", "GDPR art. 4(1)")
        s.flag("Det er ikke oplyst, om systemet behandler personoplysninger – det antages.")
    else:
        s.setf("gdpr.personal_data", s.pd, "Behandler personoplysninger." if s.pd else "Ingen personoplysninger.", "GDPR art. 4(1)")


def _transfers(s: _State) -> None:
    """Overførsel til tredjelande (GDPR kapitel V, art. 44) og behovet for en TIA (art. 46(1); C-311/18).

    specs/015 og specs/016 FR-1 (R5-02): uafklaret placering eller adgang fra tredjelande antages at være en
    overførsel – et manglende svar må ikke give et bedre resultat end "ved ikke".
    """
    a = s.answers
    hosting, tca, mech = a.get("hosting"), a.get("third_country_access"), a.get("transfer_mechanism")
    if not s.pd:
        transfer, t_reason = False, "Ingen personoplysninger – kapitel V er ikke relevant."
    elif hosting == "non_eu_cloud":
        transfer, t_reason = True, "Data behandles i cloud uden for EU/EØS."
    elif hosting == "mixed":
        transfer, t_reason = True, "Placeringen af data er blandet/ukendt – overførsel antages."
    elif hosting is None:
        transfer, t_reason = True, "Placeringen af data er ikke oplyst – overførsel antages."
        s.flag("Det er ikke oplyst, hvor systemet afvikles, og hvor data behandles (hosting) – en overførsel til "
               "tredjelande antages, indtil det er afklaret (GDPR art. 44).", id="hosting_unclear", ref="GDPR art. 44")
    elif tca == "yes":
        transfer, t_reason = True, "Leverandøren eller dens underleverandører kan tilgå data fra tredjelande."
    elif tca == "no" or not (s.purchased or a.get("vendor") or a.get("external_services") is True):
        transfer, t_reason = False, "Ingen overførsel til tredjelande – data behandles i EU/EØS uden adgang fra tredjelande."
    else:
        transfer, t_reason = True, "Det er ikke afklaret, om data kan tilgås fra tredjelande – overførsel antages."
        s.flag("Det er ikke afklaret, om leverandøren eller dens underleverandører kan tilgå personoplysningerne fra lande "
               "uden for EU/EØS (third_country_access) – indtil da antages en overførsel (GDPR art. 44).",
               id="third_country_access_unclear", ref="GDPR art. 44")
    s.facts["gdpr.transfer_unclear"] = bool(transfer and (hosting in (None, "mixed") or tca in UNKNOWN))
    s.setf("gdpr.third_country_transfer", transfer, t_reason, "GDPR art. 44")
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
    s.setf("gdpr.tia_required", tia, tia_reason, "GDPR art. 46(1); C-311/18")
    _art49(s, transfer and mech == "derogation")


_ART49_REASON = {
    "not_applicable": "Overførslen bygger ikke på en undtagelse i art. 49.",
    "claimed": "Undtagelsen i art. 49 er angivet og afventer Legals beslutning.",
    "approved": "Legal har godkendt, at overførslen kan ske efter art. 49.",
    "rejected": "Legal har afvist undtagelsen i art. 49 – overførslen må ikke ske.",
}


def _art49(s: _State, derogation: bool) -> None:
    """Overførsel efter en undtagelse i art. 49: Legal træffer en styret beslutning, bundet til grundlaget
    (specs/016 FR-4, R5-04). Undtagelserne kan kun bruges lejlighedsvis (EDPB-retningslinjer 2/2018)."""
    a = s.answers
    if derogation:
        b49 = {"mechanism": a.get("transfer_mechanism"), "hosting": a.get("hosting"),
               "third_country_access": a.get("third_country_access"), "vendor": a.get("vendor"),
               "purpose": a.get("purpose"), "special_categories": a.get("special_categories")}
        s.facts["gdpr.art49_basis"] = b49
        dec49 = s.decisions.get("gdpr_art49")
        if s.holds("gdpr_art49", dec49, b49):
            s49 = "approved" if dec49.outcome == "approved" else "rejected"
            if s49 == "rejected":
                s.flag("Legal har afvist, at overførslen kan ske efter en undtagelse i art. 49. Overførslen må ikke ske – vælg "
                       "et andet grundlag (art. 45-47) eller undlad overførslen.", "legal_review", "art49_gdpr_rejected",
                       "GDPR art. 49")
        else:
            s49 = "claimed"
            if dec49:
                s.flag("Beslutningen om art. 49-undtagelsen er bortfaldet, fordi de svar, den bygger på, er ændret – den skal "
                       "træffes igen.", "legal_review", "gdpr_art49_decision_stale", "GDPR art. 49")
            s.flag("Overførslen bygger på en undtagelse i art. 49. Undtagelserne kan kun bruges lejlighedsvis og ikke til en "
                   "løbende tjeneste (EDPB-retningslinjer 2/2018) – Legal skal træffe en beslutning om grundlaget.",
                   "legal_review", "art49_gdpr_derogation", "GDPR art. 49")
    else:
        s49 = "not_applicable"
    s.setf("gdpr.art49_status", s49, _ART49_REASON[s49], "GDPR art. 49")


def _art22(s: _State) -> None:
    """Automatiske afgørelser (GDPR art. 22) – også når beslutningsstøttens output i praksis er afgørende
    (C-634/21 SCHUFA; specs/011 FR-9). Uafklaret tæller som en automatisk afgørelse."""
    a = s.answers
    affects = s.affects
    d_role, effect, determining = a.get("decision_role"), a.get("legal_or_similar_effect"), a.get("output_determining")
    if affects is False or effect is False or d_role == "no_decision":
        art22, art22_reason = False, "Ikke en art. 22-afgørelse."
    elif d_role == "decision_support":
        if determining == "yes":
            art22, art22_reason = True, ("Beslutningsstøtte, men output er i praksis afgørende for udfaldet – omfattet af art. 22 "
                                         "(EU-Domstolen C-634/21, SCHUFA).")
            s.flag("Output er afgørende for beslutningen: art. 22 lægges til grund (C-634/21, SCHUFA). Legal skal vurdere grundlaget "
                   "efter art. 22(2) og garantierne efter art. 22(3).", "legal_review", "art22_determining", "GDPR art. 22; C-634/21")
        elif determining in UNKNOWN:
            art22, art22_reason = True, "Ikke afklaret, om sagsbehandleren reelt vurderer selv, eller om output er afgørende – art. 22 antages."
            s.flag("Afklar, om output i praksis er afgørende for beslutningen (output_determining) – en automatisk afgørelse (GDPR art. 22) antages.")
        else:
            art22, art22_reason = False, "Beslutningsstøtte med reel menneskelig vurdering – ikke en art. 22-afgørelse."
    else:
        art22 = True
        if None in (affects, d_role, effect):
            art22_reason = "Ikke afklaret, om der træffes automatiserede afgørelser med betydelig virkning – antages."
            s.flag("Afklar berørte personer, afgørelsesrolle og virkning – en automatisk afgørelse (GDPR art. 22) antages.")
        else:
            art22_reason = "Fuldt automatiseret afgørelse med betydelig virkning."
    s.setf("gdpr.art22", bool(s.pd and art22), art22_reason, "GDPR art. 22")


# Typer i `special_data_types`, der er særlige kategorier efter art. 9(1) (resten: strafbare forhold, art. 10)
ART9_TYPES = frozenset({"health", "genetic", "biometric", "other_art9"})


def _special_categories_and_minors(s: _State) -> None:
    """Følsomme oplysninger (GDPR art. 9), børn under 18 (specs/013 FR-1: WP248 kriterium 7 og AI Act art. 9(9))
    og kombinationen af automatisk afgørelse og følsomme oplysninger (art. 22(4)). "Ved ikke" og manglende svar
    antages som ja."""
    a = s.answers
    special_answer = a.get("special_categories")
    s.special = special = s.pd and special_answer is not False
    if special and special_answer is None:
        s.setf("gdpr.special_categories", True, "Ikke oplyst – følsomme oplysninger antages.", "GDPR art. 9")
        s.flag("Det er ikke oplyst, om systemet behandler følsomme oplysninger (fx helbred) – det antages.")
    else:
        s.setf("gdpr.special_categories", special, "Behandler følsomme oplysninger (art. 9) eller oplysninger om strafbare "
               "forhold (art. 10)." if special else "Ingen følsomme oplysninger.", "GDPR art. 9 og 10")
    # specs/021 F3: art. 9 og art. 10 har forskellige regler (art. 22(4), Datatilsynets liste pkt. 7, hjemmel).
    # Er typerne ikke oplyst, antages art. 9-oplysninger; strafbare forhold kun, når de er valgt.
    types = set(_as_list(a.get("special_data_types")))
    art9 = special and (not types or bool(types & ART9_TYPES))
    criminal = special and "criminal" in types
    s.setf("gdpr.art9_data", art9, ("Typerne er ikke oplyst – følsomme oplysninger efter art. 9 antages." if special and not types
                                     else "Behandler følsomme oplysninger efter art. 9 (fx helbred)." if art9
                                     else "Ingen følsomme oplysninger efter art. 9."), "GDPR art. 9(1)")
    s.setf("gdpr.criminal_data", criminal, "Behandler oplysninger om strafbare forhold." if criminal
           else "Ingen oplysninger om strafbare forhold.", "GDPR art. 10; databeskyttelsesloven § 8")
    if criminal:
        basis10 = _as_list(a.get("art10_basis"))
        if not basis10:
            s.flag("Angiv hjemlen for oplysninger om strafbare forhold (art10_basis) – art. 10 kræver hjemmel i national ret.")
        elif "unknown" in basis10:
            s.flag("Hjemlen for oplysninger om strafbare forhold er ikke vurderet – juridisk vurdering påkrævet (databeskyttelsesloven § 8).",
                   "legal_review", "art10_basis", "GDPR art. 10; databeskyttelsesloven § 8")
        s.facts["gdpr.art10_basis"] = basis10
    minors_answer = a.get("minors_affected")
    if not (s.pd or s.affects is True):
        s.setf("subjects.minors", False, "Ikke relevant – ingen personoplysninger, og output påvirker ikke personer.", "AI Act art. 9(9); WP248 kriterium 7")
    elif minors_answer in UNKNOWN:
        s.setf("subjects.minors", True, "Ikke afklaret, om børn under 18 år kan berøres – det antages.", "AI Act art. 9(9); WP248 kriterium 7")
        s.flag("Afklar, om systemet kan berøre børn under 18 år (minors_affected) – det antages.")
    else:
        minors = minors_answer == "yes"
        s.setf("subjects.minors", minors, "Børn under 18 år kan berøres." if minors else "Børn under 18 år berøres ikke.",
               "AI Act art. 9(9); WP248 kriterium 7")
    if s.facts["gdpr.art22"] and art9:
        s.flag("Automatisk afgørelse med følsomme oplysninger: art. 22(4) kræver udtrykkeligt samtykke (art. 9(2)(a)) eller væsentlige "
               "samfundsinteresser (art. 9(2)(g)), som i Danmark kræver Datatilsynets tilladelse for private (databeskyttelsesloven § 7, stk. 4).",
               "legal_review", "art22_4", "GDPR art. 22(4); databeskyttelsesloven § 7")


def _dpia(s: _State) -> None:
    """DPIA i fire lag (specs/011 FR-4; regler i knowledge/gdpr/dpia.yaml):

    1. Påkrævet efter art. 35(3) eller Datatilsynets liste → altid påkrævet.
    2. Ellers afgør den dataansvarlige med DPO'ens rådgivning (art. 35(1)-(2)) – en beslutning bundet til
       screeningen. Uden beslutning lægges EDPB's formodning (WP248: to kriterier) til grund.
    3. Intern politik kan kræve en DPIA, selv om loven ikke gør (markeres som politik, ikke lovkrav).
    """
    f = s.facts
    sc = dpia_screen(f, s.answers)
    f["gdpr.dpia_criteria"] = sc["met"]
    f["gdpr.dpia_mandatory_basis"] = sc["mandatory_basis"]
    f["gdpr.dpia_national_basis"] = sc["national_basis"]
    f["gdpr.dpia_policy_basis"] = sc["policy_basis"]
    f["gdpr.dpia_assessment"] = sc["assessment"]
    f["gdpr.dpia_assumed_basis"] = sc["assumed_basis"]
    dpia_b = {"assessment": sc["assessment"], "criteria": sc["met"], "mandatory": sc["mandatory_basis"],
              "national": sc["national_basis"], "unknown": sc["decisive_unknown"]}
    f["gdpr.dpia_basis"] = dpia_b
    dec = s.decisions.get("dpia_screening")
    dec_holds = s.pd and sc["assessment"] != "required" and s.holds("dpia_screening", dec, dpia_b)
    # specs/021 F8: "ingen høj risiko" kan ikke lægges til grund, mens afgørende svar er ukendte. Undtagelse: en
    # foreløbigt gældende beslutning (grundlaget er ændret af et nyt spørgsmål), hvor lifecycle har kontrolleret, at
    # den holder under alle mulige svar (`lifecycle.provisional_decisions`).
    dec_blocked = (dec_holds and dec.outcome == "no_high_risk" and bool(sc["decisive_unknown"])
                   and dec.basis == dpia_b)
    if not s.pd:
        dpia_required, dpia_status = False, "not_relevant"
        reason = "Ingen personoplysninger – DPIA ikke relevant."
    elif sc["assessment"] == "required":
        # specs/021 F1: hvilke grundlag hviler på antagelser (ubesvarede spørgsmål)?
        assumed = set(sc["assumed_basis"])
        mark = lambda i: " – antaget" if i in assumed else ""  # noqa: E731
        dpia_required = True
        dpia_status = "required_pending_answers" if sc["provisional"] else "required"
        parts = [f"{m['title']} ({m['reference']}{mark(m['id'])})" for m in sc["mandatory"] if m["met"]]
        parts += [f"Datatilsynets liste pkt. {n['item']}: {n['title'].lower()}{' (antaget)' if n['id'] in assumed else ''}"
                  for n in sc["national_list"] if n["met"]]
        reason = ("DPIA påkrævet, indtil spørgsmålene er besvaret – " if sc["provisional"] else "DPIA påkrævet – ") + "; ".join(parts) + "."
        if assumed:
            questions = unknown_labels(sc["assumed_answers"])
            reason += (" Grundlag markeret som antaget bygger på ubesvarede spørgsmål, der antages på den strengeste måde: "
                       f"{questions}.")
            s.flag(("Afklar om en DPIA er påkrævet: grundlaget hviler på antagelser. " if sc["provisional"]
                    else "En del af DPIA-grundlaget hviler på antagelser. ") + f"Besvar {questions}.",
                   "missing_answer", "dpia_required_assumed", "GDPR art. 35(1), (3) og (4)")
    elif dec_holds and not dec_blocked:
        dpia_required = dec.outcome == "dpia_required"
        dpia_status = "decided_required" if dpia_required else "decided_not_required"
        reason = (f"Den dataansvarlige ({dec.decided_by}, {dec.decided_at[:10]}) har efter DPO'ens rådgivning besluttet, at "
                  + ("der skal udføres en DPIA." if dpia_required else "behandlingen ikke sandsynligvis medfører høj risiko.")
                  + f" Screeningen viste: {_ASSESSMENT_LABEL[sc['assessment']]}.")
        if not dpia_required and sc["assessment"] == "presumed_required":
            reason += (" Beslutningen fraviger EDPB's formodning om, at en DPIA er påkrævet (WP248: to eller flere kriterier) – "
                       "begrundelsen for hvert opfyldt kriterium fremgår af beslutningen.")
    else:
        if dec_blocked:
            s.flag("Den dataansvarliges beslutning om, at behandlingen ikke sandsynligvis indebærer høj risiko, kan ikke "
                   "lægges til grund, fordi afgørende spørgsmål i DPIA-screeningen ikke er besvaret: "
                   + unknown_labels(sc["decisive_unknown"]) + ".",
                   "legal_review", "dpia_decision_unknown_answers", "GDPR art. 35(1)")
        elif dec:
            s.flag("Den dataansvarliges DPIA-beslutning er bortfaldet, fordi screeningen er ændret – den skal træffes igen.",
                   "legal_review", "dpia_decision_stale", "GDPR art. 35(1)")
        dpia_required = sc["assessment"] == "presumed_required"
        dpia_status = "pending_controller_decision"
        reason = (f"{_ASSESSMENT_LABEL[sc['assessment']].capitalize()} ({len(sc['met'])} af 9 EDPB-kriterier"
                  + (f": {', '.join(c['title'].lower() for c in sc['criteria'] if c['met'])}" if sc["met"] else "") + "). "
                  + ("DPIA lægges til grund, indtil den dataansvarlige har truffet en dokumenteret beslutning."
                     if dpia_required else "Den dataansvarlige skal træffe og dokumentere beslutningen med DPO'ens rådgivning."))
        s.flag("DPIA-screening: " + _ASSESSMENT_LABEL[sc["assessment"]] + " – den dataansvarlige skal træffe en "
               "dokumenteret beslutning med DPO'ens rådgivning (art. 35(1)-(2)).",
               "legal_review", "dpia_controller_decision", "GDPR art. 35(1)-(2)")
    if s.pd and sc["policy_basis"] and not dpia_required:
        dpia_required, dpia_status = True, "required_by_policy"
        reason += " Intern politik kræver DPIA (ikke et lovkrav): " + "; ".join(p["title"] for p in sc["policy"] if p["met"]) + "."
    f["gdpr.dpia_status"] = dpia_status
    s.setf("gdpr.dpia_required", dpia_required, reason, "GDPR art. 35(1), (3) og (4); Datatilsynets liste; EDPB WP248 rev.01")
    if s.pd and s.answers.get("data_subject_count") is None:
        s.flag("Antal registrerede er ikke oplyst (data_subject_count) – stort omfang antaget i DPIA-screeningen.")


# =====================================================================================================================
# Pension og forsikring; intern politik
# =====================================================================================================================

def _pension_and_insurance(s: _State) -> None:
    """Sektorregler: anvendelser i værdikæden, FAL § 3 a (arveanlæg), art. 9(2)-grundlag for helbredsoplysninger,
    IDD art. 30 (ibip), outsourcing efter Solvens II og påvirkning af hensættelser (Solvens II art. 48, 82)."""
    a, f, uc = s.answers, s.facts, s.use_cases
    underwriting = s.underwriting = "underwriting_life_health" in uc
    s.setf("use.underwriting", underwriting, "Risikovurdering/prisfastsættelse af personer i liv- og sundhedsforsikring." if underwriting else "Ikke anvendt til risikovurdering/prisfastsættelse.", "Solvens II; FAL; AI Act bilag III 5(c)")
    claims = s.claims = bool(uc & CLAIMS_USES)
    s.setf("use.claims", claims, "Anvendes i skadesbehandling (TAE/sundhed/kritisk sygdom)." if claims else "Ikke anvendt i skadesbehandling.", "FIL § 43 (god skik)")
    f["use.pension_advice"] = "pension_advice" in uc
    f["use.investment"] = "investment" in uc
    f["use.actuarial"] = "actuarial" in uc
    f["use.aml"] = "aml_monitoring" in uc
    f["use.marketing"] = "marketing" in uc
    f["use.hr"] = bool(uc & {"recruitment_hr", "employee_monitoring"})
    f["use.insurance_value_chain"] = bool(uc & VALUE_CHAIN_USES)
    lines = a.get("insurance_lines")
    f["pen.non_life_health"] = bool(underwriting and (lines is None or "health" in _as_list(lines)))

    if underwriting or claims:
        gen = a.get("genetic_family_history")
        if gen is None:
            s.setf("dk.fal3a_risk", True, "Ikke afklaret om oplysninger om arveanlæg eller slægtninges sygdomme indgår – behandles konservativt.", "Forsikringsaftaleloven § 3 a")
            s.flag("Afklar om oplysninger om arveanlæg eller slægtninges sygdomme kan indgå (FAL § 3 a – gælder både tegning og skadesbehandling).")
        elif gen:
            s.setf("dk.fal3a_risk", True, "Oplysninger om arveanlæg eller slægtninges sygdomme kan indgå.", "Forsikringsaftaleloven § 3 a")
            s.flag("FAL § 3 a: oplysninger, der kan belyse arveanlæg og risiko for sygdom (herunder slægtninges sygdomme), må hverken "
                   "anvendes ved tegning eller efter aftaleindgåelse – juridisk vurdering påkrævet.", "legal_review", "fal3a", "Forsikringsaftaleloven § 3 a")
        else:
            s.setf("dk.fal3a_risk", False, "Oplyst, at oplysninger om arveanlæg og slægtninges sygdomme ikke indgår.", "Forsikringsaftaleloven § 3 a")
    else:
        f["dk.fal3a_risk"] = False

    if f["gdpr.art9_data"] and (underwriting or claims):
        basis9 = _as_list(a.get("art9_basis"))
        if not basis9:
            s.flag("Angiv grundlaget i art. 9(2) for helbredsoplysninger (art9_basis) – der er ingen standard.")
        elif "unknown" in basis9:
            s.flag("Grundlaget i art. 9(2) for helbredsoplysninger er ikke vurderet – juridisk vurdering påkrævet (databeskyttelsesloven § 7).",
                   "legal_review", "art9_basis", "GDPR art. 9(2); databeskyttelsesloven § 7")
        f["gdpr.art9_basis"] = basis9

    ibip = a.get("ibip")
    f["pen.ibip"] = bool(f["use.pension_advice"] and ibip in ("yes", "unknown", None))
    if f["use.pension_advice"] and ibip in UNKNOWN:
        s.flag("Det er ikke afklaret, om rådgivningen omfatter forsikringsbaserede investeringsprodukter (ibip) – IDD art. 30 antages.")

    sii_applicable = s.purchased or s.ext is True
    sii_out = a.get("sii_outsourcing")
    f["sii.outsourcing"] = bool(sii_applicable and sii_out in ("yes", "unknown", None))
    sii_crit = a.get("sii_critical_function")
    f["sii.critical_operational_function"] = bool(f["sii.outsourcing"] and sii_crit in ("yes", "unknown", None))
    if sii_applicable and sii_out in UNKNOWN:
        s.flag("Det er ikke afklaret, om leverandøren udfører en funktion for selskabet (sii_outsourcing) – outsourcing efter Solvens II antages.")
    elif f["sii.outsourcing"] and sii_crit in UNKNOWN:
        s.flag("Det er ikke afklaret, om den outsourcede funktion er kritisk eller vigtig efter Solvens II (sii_critical_function) – det antages.")

    if uc & {"actuarial", "investment"}:
        prov = a.get("affects_provisions")
        if prov is None and "actuarial" in uc:
            s.setf("sii.provisions_impact", True, "Aktuarmodel – påvirkning af hensættelser ikke afklaret; antages.", "Solvens II art. 48, 82")
            s.flag("Afklar om modellen påvirker hensættelser eller solvenskapitalkrav (affects_provisions).")
        else:
            s.setf("sii.provisions_impact", bool(prov), "Påvirker hensættelser/solvensberegning." if prov else "Påvirker ikke hensættelser/solvensberegning.", "Solvens II art. 48, 82")
    else:
        f["sii.provisions_impact"] = False

    f["sii.key_function"] = a.get("key_function")
    f["fin.decision_model"] = bool(
        uc & {"underwriting_life_health", "claims_disability", "claims_health", "pension_advice", "actuarial",
              "investment", "fraud_detection", "aml_monitoring"}
    )


def _governance_tier(s: _State) -> tuple[int, int]:
    """Styringsniveau og revurderingsinterval i måneder (intern politik, ikke lovkrav).

    Niveau 1 (12 mdr.): forbudt, højrisiko, ikke fastlagt eller kritisk funktion. Niveau 2 (24 mdr.): begrænset
    risiko, DPIA, beslutningsmodel eller ekstern leverandør med personoplysninger. Ellers niveau 3 (36 mdr.).
    En forbudt praksis lægges øverst i de åbne punkter.
    """
    f = s.facts
    if s.risk in ("prohibited", "high", "undetermined") or f["dora.supports_cif"]:
        tier, months = 1, 12
    elif s.risk == "limited" or f["gdpr.dpia_required"] or f["fin.decision_model"] or (s.third and s.pd):
        tier, months = 2, 24
    else:
        tier, months = 3, 36
    if s.risk == "prohibited":
        s.open_points.insert(0, "FORBUDT PRAKSIS – systemet må ikke anvendes. Eskalér til AI-komité/direktion."
                             if not s.pending_review else
                             "MULIG FORBUDT PRAKSIS – systemet må ikke tages i brug, før Legal har vurderet det. Eskalér til AI-komité.")
    return tier, months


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

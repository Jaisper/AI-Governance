"""DPIA – screening (GDPR art. 35, WP248) og konsekvensanalyse (art. 35(7)). Se specs/006-dpia.

Reglerne ligger i knowledge/gdpr/*.yaml; her er kun evaluering, opbygning og validering.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from . import knowledge
from .conditions import evaluate
from .models import AISystem, Dpia, DpiaRisk

STATUS_LABEL = {"draft": "Udkast", "dpo_review": "Til DPO-vurdering", "approved": "Godkendt"}
TRANSITIONS = {"draft": {"dpo_review"}, "dpo_review": {"approved", "draft"}, "approved": {"draft"}}


# ---------------------------------------------------------------------- screening
def context(facts: dict[str, Any], answers: dict[str, Any]) -> dict[str, Any]:
    """Fakta + alle spørgsmål som `answers.<id>` (None hvis ubesvaret), så `in: [.., null]` kan bruges."""
    ctx = dict(facts)
    for q in knowledge.questionnaire().questions:
        ctx[f"answers.{q.id}"] = answers.get(q.id)
    return ctx


def _unknown(v: Any) -> bool:
    return v is None or v == "unknown" or (isinstance(v, list) and "unknown" in v)


def _assumed(answers: dict[str, Any], rules: dict[str, Any]) -> list[dict[str, Any]]:
    """Antagelser i `assumptions`, hvis spørgsmål er relevant og ubesvaret (specs/021 F1)."""
    qmap = knowledge.questionnaire().by_id()
    return [a for a in rules.get("assumptions", [])
            if a["answer"] in qmap and evaluate(qmap[a["answer"]].when, answers) and _unknown(answers.get(a["answer"]))]


def _benign(facts: dict[str, Any], answers: dict[str, Any], assumptions: list[dict[str, Any]]) -> tuple[dict, dict]:
    """Fakta og svar med det gunstigste svar på de givne antagelser."""
    facts2, answers2 = dict(facts), dict(answers)
    for a in assumptions:
        answers2[a["answer"]] = a["benign"]
        if not any(facts.get(u) for u in a.get("unless", [])):
            facts2.update(a.get("facts") or {})
    return facts2, answers2


def _hard_basis(sc: dict[str, Any]) -> set[str]:
    return set(sc["mandatory_basis"]) | set(sc["national_basis"])


def screen(facts: dict[str, Any], answers: dict[str, Any], _check_assumptions: bool = True) -> dict[str, Any]:
    """DPIA-screening i fire lag (specs/011 FR-4). Returnerer vurderingen – ikke en juridisk konklusion.

    `assumed_basis` er de hårde grundlag (lag 1-2), der kun er opfyldt på grund af ubesvarede spørgsmål
    (`assumed_answers`), se `assumptions` i dpia.yaml (specs/021 F1)."""
    rules = knowledge.dpia_rules()
    ctx = context(facts, answers)
    for d in rules.get("derived", []):
        ctx[f"dpia.{d['id']}"] = evaluate(d["when"], ctx)
    criteria = [{**{k: c[k] for k in ("id", "title", "description", "reference")}, "weight": c.get("weight", "normal"),
                 "met": evaluate(c["when"], ctx)} for c in rules["criteria"]]
    met = [c["id"] for c in criteria if c["met"]]
    ctx["dpia.criteria_met"] = met
    mandatory = [{**{k: m[k] for k in ("id", "title", "reference")}, "met": evaluate(m["when"], ctx)}
                 for m in rules["mandatory"]]
    national = [{"id": n["id"], "item": n["item"], "title": n["title"], "text": n["text"],
                 "reference": f"Datatilsynets liste efter art. 35(4), pkt. {n['item']}", "met": evaluate(n["when"], ctx)}
                for n in rules.get("national_list", [])]
    policy = [{"id": p["id"], "title": p["title"], "reference": p["reference"], "met": evaluate(p["when"], ctx)}
              for p in rules.get("policy", [])]
    basis = [m["id"] for m in mandatory if m["met"]]
    nat_basis = [n["id"] for n in national if n["met"]]
    strong = [c["id"] for c in criteria if c["met"] and c["weight"] == "strong"]
    qmap = knowledge.questionnaire().by_id()
    decisive_unknown = [q for q in rules.get("decisive_answers", [])
                        if q in qmap and evaluate(qmap[q].when, answers) and _unknown(answers.get(q))]
    personal = bool(facts.get("gdpr.personal_data"))
    if not personal:
        assessment = "not_relevant"
    elif basis or nat_basis:
        assessment = "required"
    elif len(met) >= rules["threshold"] or strong:
        assessment = "presumed_required"
    elif met or decisive_unknown:
        assessment = "judgement_required"
    else:
        assessment = "not_indicated"
    assumed_basis: list[str] = []
    assumed_answers: list[str] = []
    if _check_assumptions and personal and (basis or nat_basis):
        assumptions = _assumed(answers, rules)
        if assumptions:
            kept = _hard_basis(screen(*_benign(facts, answers, assumptions), _check_assumptions=False))
            assumed_basis = [b for b in basis + nat_basis if b not in kept]
        if assumed_basis:
            # De spørgsmål, der hver for sig kan fjerne et antaget grundlag (ellers alle de ubesvarede)
            full = set(basis) | set(nat_basis)
            assumed_answers = [a["answer"] for a in assumptions
                               if full - _hard_basis(screen(*_benign(facts, answers, [a]), _check_assumptions=False))]
            assumed_answers = assumed_answers or [a["answer"] for a in assumptions]
    return {"personal_data": personal, "threshold": rules["threshold"], "criteria": criteria, "mandatory": mandatory,
            "national_list": national, "policy": policy, "met": met, "strong": strong, "mandatory_basis": basis,
            "national_basis": nat_basis, "policy_basis": [p["id"] for p in policy if p["met"]] if personal else [],
            "decisive_unknown": decisive_unknown, "assessment": assessment,
            "assumed_basis": assumed_basis, "assumed_answers": assumed_answers,
            # Alle hårde grundlag hviler på antagelser: påkrævet, indtil spørgsmålene er besvaret
            "provisional": bool(assumed_basis) and set(assumed_basis) == set(basis) | set(nat_basis),
            # `required`: lovens krav (lag 1-2) eller formodning (lag 3) – før den dataansvarliges beslutning
            "required": assessment in ("required", "presumed_required")}


def unknown_labels(qids: list[str]) -> str:
    """Afgørende svar, der er ukendte, som læsbar tekst (spørgsmålenes tekst; specs/021 F8)."""
    qmap = knowledge.questionnaire().by_id()
    return "; ".join(f"»{qmap[q].text}«" if q in qmap else q for q in qids)


def answers_for(system: AISystem) -> dict[str, Any]:
    """De svar, klassifikationen bygger på: uden svar på spørgsmål, der ikke længere er relevante, og efter
    konsistenstjekkenes antagelser – samme grundlag som `lifecycle.recompute` (specs/021 F5)."""
    from .classification import effective_answers   # sen import: classification importerer dpia
    from .intake.engine import stale_answers
    excluded = set(stale_answers(system))
    return effective_answers({k: a.value for k, a in system.answers.items() if k not in excluded})


def screening_for(system: AISystem) -> dict[str, Any]:
    """DPIA-screeningen for et system (se `screen`) – på samme svar som klassifikationen (specs/021 F5)."""
    facts = system.classification.facts if system.classification else {}
    return screen(facts, answers_for(system))


# ---------------------------------------------------------------------- dokument
def _display(qid: str, value: Any) -> str:
    q = knowledge.questionnaire().by_id().get(qid)
    if isinstance(value, bool):
        return "Ja" if value else "Nej"
    if q and q.options:
        vals = value if isinstance(value, list) else [value]
        return ", ".join(q.options.get(v, str(v)) for v in vals)
    return ", ".join(map(str, value)) if isinstance(value, list) else str(value)


def prefill_section(section: dict[str, Any], system: AISystem) -> str:
    """Forudfyld et DPIA-afsnit med de svar, skabelonen peger på."""
    qmap = knowledge.questionnaire().by_id()
    lines = []
    for qid in section.get("prefill", []):
        a = system.answers.get(qid)
        if a is not None and a.value not in (None, "", []):
            lines.append(f"{qmap[qid].text}\n→ {_display(qid, a.value)}")
    return "\n\n".join(lines)


def proposed_risks(system: AISystem) -> list[DpiaRisk]:
    """Risici fra kataloget – uden score. Katalogets værdier vises kun som "typisk niveau" (specs/011 FR-10)."""
    facts = system.classification.facts if system.classification else {}
    ctx = context(facts, answers_for(system))
    return [DpiaRisk(id=r["id"], title=r["title"], description=r.get("description", ""), measures=r.get("measures", ""),
                     proposed=True, typical_likelihood=r.get("likelihood"), typical_severity=r.get("severity"))
            for r in knowledge.dpia_risks()["risks"] if evaluate(r["when"], ctx)]


def catalogue_ids(system: AISystem) -> list[str]:
    """Id'er på de risici, kataloget foreslår ud fra registreringen nu – en del af godkendelsens grundlag (specs/021 F7)."""
    return sorted(r.id for r in proposed_risks(system))


def missing_catalogue_risks(system: AISystem) -> list[DpiaRisk]:
    """Katalogrisici, registreringen foreslår nu, men som ikke er i DPIA'en (specs/021 F7)."""
    have = {r.id for r in system.dpia.risks} if system.dpia else set()
    return [r for r in proposed_risks(system) if r.id not in have]


def create(system: AISystem) -> Dpia:
    """Opret DPIA-dokumentet med forudfyldte afsnit, foreslåede risici og screeningen på oprettelsestidspunktet."""
    sections = {s["id"]: prefill_section(s, system) for s in knowledge.dpia_template()["sections"]}
    return Dpia(id=f"DPIA-{system.id.removeprefix('AIS-')}", sections=sections, risks=proposed_risks(system),
                screening_at_creation=screening_for(system)["met"])


def score(likelihood: int | None, severity: int | None) -> int | None:
    """Risikoscore = sandsynlighed × alvor (None, hvis én mangler)."""
    return likelihood * severity if likelihood and severity else None


def score_warnings(d: Dpia) -> list[str]:
    """Advarsler fra den interne metode. Scoren afgør ikke art. 36 – det gør den dataansvarlige."""
    th = knowledge.dpia_risks()["high_threshold"]
    return [f"Restrisikoen '{r.title}' scorer {score(r.residual_likelihood, r.residual_severity)} (intern tærskel {th})"
            for r in d.risks if (score(r.residual_likelihood, r.residual_severity) or 0) >= th]


def requires_prior_consultation(d: Dpia) -> bool:
    """Art. 36(1): høj restrisiko efter den dataansvarliges vurdering."""
    return d.residual_high_risk is True


def problems_for(d: Dpia, target: str) -> list[str]:
    """Hvad mangler, før DPIA'en kan få status `target`?"""
    out: list[str] = []
    if target in ("dpo_review", "approved"):
        for s in knowledge.dpia_template()["sections"]:
            if s.get("required") and not d.sections.get(s["id"], "").strip():
                out.append(f"Afsnittet '{s['title']}' er ikke udfyldt")
        if not d.dpo_name.strip():
            out.append("Angiv DPO'ens navn (art. 35(2)) – DPO'en rådgiver, men godkender ikke selv")
        if not d.risks:
            out.append("Der er ingen risici i risikovurderingen")
        for r in d.risks:
            if score(r.likelihood, r.severity) is None:
                out.append(f"Risikoen '{r.title}' er ikke vurderet (sandsynlighed og konsekvens) – vurdér eller fjern den")
            if not r.measures.strip():
                out.append(f"Risikoen '{r.title}' mangler foranstaltninger")
            if score(r.residual_likelihood, r.residual_severity) is None:
                out.append(f"Risikoen '{r.title}' mangler vurdering af restrisiko")
    if target == "approved":
        if not d.dpo_advice.strip():
            out.append("DPO'ens rådgivning er ikke noteret (art. 35(2))")
        if d.residual_high_risk is None:
            out.append("Den dataansvarlige skal angive, om restrisikoen er høj (art. 36(1))")
        elif not d.residual_rationale.strip():
            out.append("Begrund vurderingen af restrisikoen")
        if requires_prior_consultation(d) and not d.prior_consultation.strip():
            out.append("Høj restrisiko: angiv reference til forudgående høring af Datatilsynet (art. 36)")
    return out


def review_due(months: int) -> str:
    """Dato for næste gennemgang, `months` måneder fra i dag."""
    return (datetime.now(timezone.utc) + timedelta(days=round(months * 30.44))).date().isoformat()


# ---------------------------------------------------------------------- eksport
def render(system: AISystem) -> str:
    """DPIA'en som Markdown til eksport."""
    d = system.dpia
    if d is None:
        raise ValueError("Der er ikke oprettet en DPIA")
    sc = screening_for(system)
    tpl = knowledge.dpia_template()["sections"]
    out = [f"# DPIA: {system.name}", "",
           f"- **DPIA-id:** {d.id}  ", f"- **AI-system:** {system.id}  ", f"- **Status:** {STATUS_LABEL[d.status]}  ",
           f"- **Oprettet:** {d.created_at}"]
    if d.approved_at:
        out += [f"- **Godkendt:** {d.approved_at} af {d.approved_by}", f"- **Revurderes senest:** {d.review_due} (art. 35(11))"]
    label = {"required": "**påkrævet** (art. 35(3) eller Datatilsynets liste)", "presumed_required": "**formodes påkrævet**",
             "judgement_required": "**kræver vurdering**", "not_indicated": "ikke indikeret – afventer dokumenteret vurdering",
             "not_relevant": "ikke relevant"}[sc["assessment"]]
    out += ["", "## Screening (art. 35(1), (3) og (4); EDPB WP248)", "",
            f"Screeningens vurdering: {label} – {len(sc['met'])} af 9 kriterier opfyldt.", "",
            "| Kriterium | Opfyldt | Hjemmel |", "|---|---|---|"]
    out += [f"| {c['title']} | {'Ja' if c['met'] else 'Nej'} | {c['reference']} |" for c in sc["criteria"]]
    if sc["mandatory_basis"]:
        out += ["", "Obligatorisk DPIA: " + "; ".join(f"{m['title']} ({m['reference']})" for m in sc["mandatory"] if m["met"])]
    if sc["national_basis"]:
        out += ["", "Datatilsynets liste: " + "; ".join(f"pkt. {n['item']} – {n['title']}" for n in sc["national_list"] if n["met"])]
    if sc["policy_basis"]:
        out += ["", "Intern politik (ikke lovkrav): " + "; ".join(p["title"] for p in sc["policy"] if p["met"])]
    dec = system.decisions.get("dpia_screening")
    if dec:
        out += ["", f"Den dataansvarliges beslutning ({dec.decided_by}, {dec.decided_at[:10]}): "
                + ("DPIA udføres." if dec.outcome == "dpia_required" else "ikke sandsynligvis høj risiko.")
                + f" Begrundelse: {dec.rationale} DPO'ens rådgivning: {dec.dpo_advice}"]
        titles = {c["id"]: c["title"] for c in sc["criteria"]}
        out += [f"- {titles.get(k, k)}: {v}" for k, v in dec.criteria_rationale.items()]
    for s in tpl[:3]:
        out += ["", f"## {s['title']}", f"*{s['reference']}*", "", d.sections.get(s["id"], "").strip() or "_Ikke udfyldt_"]
    out += ["", "## 4. Risikovurdering", "*Art. 35(7)(c) – sandsynlighed × konsekvens, skala 1-4 (intern metode)*", "",
            "| Risiko | Før | Foranstaltninger | Efter |", "|---|---|---|---|"]
    for r in d.risks:
        before, after = score(r.likelihood, r.severity), score(r.residual_likelihood, r.residual_severity)
        out.append(f"| **{r.title}** – {r.description} | {before if before else 'ikke vurderet'} | {r.measures.replace(chr(10), ' ')} | {after if after else '–'} |")
    for s in tpl[3:]:
        out += ["", f"## {s['title']}", f"*{s['reference']}*", "", d.sections.get(s["id"], "").strip() or "_Ikke udfyldt_"]
    out += ["", "## 7. DPO'ens rådgivning", "*Art. 35(2)*", "", (f"**{d.dpo_name}:** " if d.dpo_name else "") + (d.dpo_advice.strip() or "_Ikke noteret_"),
            "", "## 8. Den dataansvarliges konklusion", "*Art. 35(7) og art. 36(1)*", ""]
    if d.residual_high_risk is None:
        out.append("_Den dataansvarlige har endnu ikke vurderet restrisikoen._")
    else:
        who = f"{d.approved_by} ({d.approved_at[:10]})" if d.approved_at else "den dataansvarlige (afventer godkendelse)"
        verdict = ("Restrisikoen er **høj** – forudgående høring af Datatilsynet (art. 36): " + (d.prior_consultation or "_mangler_")
                   if d.residual_high_risk else "Restrisikoen vurderes ikke at være høj efter foranstaltningerne.")
        out += [verdict, "", f"Begrundelse: {d.residual_rationale.strip() or '_mangler_'}", "",
                f"Vurderingen er truffet af {who} efter DPO'ens rådgivning. Konklusionen er den dataansvarliges vurdering – "
                "risikoscoren er intern metode og ikke lovens test."]
    for w in score_warnings(d):
        out.append(f"\n> Advarsel (intern metode): {w}.")
    if system.classification and "AIA-ART27" in {o.requirement_id for o in system.obligations}:
        out += ["", "> Systemet kræver også en FRIA (AI Act art. 27). Den kan udarbejdes sammen med denne DPIA (art. 27(4))."]
    return "\n".join(out) + "\n"

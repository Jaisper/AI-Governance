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


def screen(facts: dict[str, Any], answers: dict[str, Any]) -> dict[str, Any]:
    rules = knowledge.dpia_rules()
    ctx = context(facts, answers)
    criteria = [{**{k: c[k] for k in ("id", "title", "description", "reference")}, "met": evaluate(c["when"], ctx)}
                for c in rules["criteria"]]
    mandatory = [{**{k: m[k] for k in ("id", "title", "reference")}, "met": evaluate(m["when"], ctx)}
                 for m in rules["mandatory"]]
    met = [c["id"] for c in criteria if c["met"]]
    basis = [m["id"] for m in mandatory if m["met"]]
    personal = bool(facts.get("gdpr.personal_data"))
    required = personal and (bool(basis) or len(met) >= rules["threshold"])
    return {"personal_data": personal, "threshold": rules["threshold"], "criteria": criteria, "mandatory": mandatory,
            "met": met, "mandatory_basis": basis, "required": required}


def screening_for(system: AISystem) -> dict[str, Any]:
    facts = system.classification.facts if system.classification else {}
    return screen(facts, system.answer_values())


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
    qmap = knowledge.questionnaire().by_id()
    lines = []
    for qid in section.get("prefill", []):
        a = system.answers.get(qid)
        if a is not None and a.value not in (None, "", []):
            lines.append(f"{qmap[qid].text}\n→ {_display(qid, a.value)}")
    return "\n\n".join(lines)


def proposed_risks(system: AISystem) -> list[DpiaRisk]:
    facts = system.classification.facts if system.classification else {}
    ctx = context(facts, system.answer_values())
    return [DpiaRisk(**{k: r[k] for k in ("id", "title", "description", "likelihood", "severity", "measures")})
            for r in knowledge.dpia_risks()["risks"] if evaluate(r["when"], ctx)]


def create(system: AISystem) -> Dpia:
    sections = {s["id"]: prefill_section(s, system) for s in knowledge.dpia_template()["sections"]}
    return Dpia(id=f"DPIA-{system.id.removeprefix('AIS-')}", sections=sections, risks=proposed_risks(system),
                screening_at_creation=screening_for(system)["met"])


def score(likelihood: int | None, severity: int | None) -> int | None:
    return likelihood * severity if likelihood and severity else None


def requires_prior_consultation(d: Dpia) -> bool:
    th = knowledge.dpia_risks()["high_threshold"]
    return any((score(r.residual_likelihood, r.residual_severity) or 0) >= th for r in d.risks)


def problems_for(d: Dpia, target: str) -> list[str]:
    """Hvad mangler, før DPIA'en kan få status `target`?"""
    out: list[str] = []
    if target in ("dpo_review", "approved"):
        for s in knowledge.dpia_template()["sections"]:
            if s.get("required") and not d.sections.get(s["id"], "").strip():
                out.append(f"Afsnittet '{s['title']}' er ikke udfyldt")
        if not d.risks:
            out.append("Der er ingen risici i risikovurderingen")
        for r in d.risks:
            if not r.measures.strip():
                out.append(f"Risikoen '{r.title}' mangler foranstaltninger")
            if score(r.residual_likelihood, r.residual_severity) is None:
                out.append(f"Risikoen '{r.title}' mangler vurdering af restrisiko")
    if target == "approved":
        if not d.dpo_advice.strip():
            out.append("DPO'ens rådgivning er ikke noteret (art. 35(2))")
        if requires_prior_consultation(d) and not d.prior_consultation.strip():
            out.append("Høj restrisiko: angiv reference til forudgående høring af Datatilsynet (art. 36)")
    return out


def review_due(months: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=round(months * 30.44))).date().isoformat()


# ---------------------------------------------------------------------- eksport
def render(system: AISystem) -> str:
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
    out += ["", "## Screening (art. 35(1) og (3); EDPB WP248)", "",
            f"DPIA {'**påkrævet**' if sc['required'] else 'ikke påkrævet'} – {len(sc['met'])} af 9 kriterier opfyldt "
            f"(tærskel {sc['threshold']}).", "", "| Kriterium | Opfyldt | Hjemmel |", "|---|---|---|"]
    out += [f"| {c['title']} | {'Ja' if c['met'] else 'Nej'} | {c['reference']} |" for c in sc["criteria"]]
    if sc["mandatory_basis"]:
        out += ["", "Obligatorisk DPIA: " + "; ".join(f"{m['title']} ({m['reference']})" for m in sc["mandatory"] if m["met"])]
    for s in tpl[:3]:
        out += ["", f"## {s['title']}", f"*{s['reference']}*", "", d.sections.get(s["id"], "").strip() or "_Ikke udfyldt_"]
    out += ["", "## 4. Risikovurdering", "*Art. 35(7)(c) – sandsynlighed × konsekvens, skala 1-4*", "",
            "| Risiko | Før | Foranstaltninger | Efter |", "|---|---|---|---|"]
    for r in d.risks:
        before, after = score(r.likelihood, r.severity), score(r.residual_likelihood, r.residual_severity)
        out.append(f"| **{r.title}** – {r.description} | {before} | {r.measures.replace(chr(10), ' ')} | {after if after else '–'} |")
    for s in tpl[3:]:
        out += ["", f"## {s['title']}", f"*{s['reference']}*", "", d.sections.get(s["id"], "").strip() or "_Ikke udfyldt_"]
    out += ["", "## 7. DPO'ens rådgivning", "*Art. 35(2)*", "", (f"**{d.dpo_name}:** " if d.dpo_name else "") + (d.dpo_advice.strip() or "_Ikke noteret_"),
            "", "## 8. Konklusion"]
    if requires_prior_consultation(d):
        out.append(f"Restrisikoen er **høj**. Forudgående høring af Datatilsynet (art. 36): {d.prior_consultation or '_mangler_'}")
    else:
        out.append("Restrisikoen vurderes acceptabel efter foranstaltningerne; forudgående høring (art. 36) er ikke påkrævet.")
    if system.classification and "AIA-ART27" in {o.requirement_id for o in system.obligations}:
        out += ["", "> Systemet kræver også en FRIA (AI Act art. 27). Den kan udarbejdes sammen med denne DPIA (art. 27(4))."]
    return "\n".join(out) + "\n"

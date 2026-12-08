"""Markdown-dossier pr. AI-system (US4)."""
from __future__ import annotations

from . import knowledge
from .intake.engine import missing_required, stale_answers
from .models import AISystem

SYSTEM_LABEL = {"servicenow": "ServiceNow", "decision_focus": "Decision Focus", "aris": "ARIS", "governance_store": "Governance-store"}


def render(system: AISystem) -> str:
    q = knowledge.questionnaire()
    qmap = q.by_id()
    c = system.classification
    out: list[str] = [f"# AI-dossier: {system.name}", "",
                      f"- **Id:** {system.id}  ", f"- **Version:** {system.version}  ",
                      f"- **Opdateret:** {system.updated_at}"]
    if c:
        out += [f"- **AI Act-risikoklasse:** {c.facts.get('ai_act.risk_class')}",
                f"- **Rolle:** {c.facts.get('ai_act.role')}",
                f"- **Governance-niveau:** {c.governance_tier} (revurdering hver {c.review_interval_months}. måned)"]
    if system.archived:
        a = system.archived
        out += ["", f"> **Arkiveret** {a.at} af {a.by}: {a.reason}"]
        if a.external_refs:
            out.append("> Poster i målsystemer på arkiveringstidspunktet: " + ", ".join(f"{SYSTEM_LABEL.get(k, k)} `{v}`" for k, v in a.external_refs.items()))
        out.append("")
    if system.external_refs:
        out.append("- **Målsystemer:** " + ", ".join(f"{SYSTEM_LABEL.get(k, k)}: `{v}`" for k, v in system.external_refs.items()))

    if c and c.facts.get("gdpr.personal_data"):
        from .dpia import STATUS_LABEL
        crit = c.facts.get("gdpr.dpia_criteria", [])
        line = f"- **DPIA:** {'påkrævet' if c.facts.get('gdpr.dpia_required') else 'ikke påkrævet'} ({len(crit)} af 9 EDPB-kriterier)"
        if system.dpia:
            line += f" – {system.dpia.id}, {STATUS_LABEL[system.dpia.status].lower()}"
            if system.dpia.review_due:
                line += f", revurderes senest {system.dpia.review_due}"
        elif c.facts.get("gdpr.dpia_required"):
            line += " – **ikke oprettet**"
        out.append(line)
    if c:
        from .artefacts import overview
        for d in overview(system):
            if d["type"] == "dpia":
                continue
            a = d["artefact"]
            state = f"{a['id']}, {a['label'].lower()}" + (f", revurderes senest {a['review_due']}" if a.get("review_due") else "") \
                if a else "**ikke oprettet**"
            out.append(f"- **{d['short']}** ({d['reference']}): {state}" + ("" if d["triggered"] else " _(udløses ikke længere)_"))

    missing = missing_required(system)
    if c and (c.open_points or missing):
        out += ["", "## Åbne punkter"]
        out += [f"- {p}" for p in c.open_points]
        out += [f"- Mangler svar: {m.text} (`{m.id}`)" for m in missing]

    out += ["", "## Svar", "", "| Spørgsmål | Svar | Kilde | Bekræftet |", "|---|---|---|---|"]
    stale = set(stale_answers(system))
    for qq in q.questions:
        a = system.answers.get(qq.id)
        if not a:
            continue
        val = a.value
        if qq.options:
            vals = val if isinstance(val, list) else [val]
            val = ", ".join(qq.options.get(str(v), str(v)) for v in vals)
        elif isinstance(val, bool):
            val = "Ja" if val else "Nej"
        txt = str(val).replace("\n", " ").replace("|", "/")
        flag = " _(ikke relevant – indgår ikke)_" if qq.id in stale else ""
        out.append(f"| {qmap[qq.id].text} | {txt}{flag} | {a.source} | {'✓' if a.confirmed else '✗'} |")

    if c:
        out += ["", "## Klassifikation og begrundelse", "", "| Konklusion | Værdi | Begrundelse | Hjemmel |", "|---|---|---|---|"]
        for r in c.rationale:
            out.append(f"| `{r.fact}` | {r.value} | {r.reason} | {r.reference or ''} |")

    out += ["", "## Gældende krav", "", "| Krav | Hjemmel | Kontrol | Evidens | Ejer-system | Status |", "|---|---|---|---|---|---|"]
    for o in system.obligations:
        sev = "🔴 " if o.severity == "critical" else ""
        out.append(f"| {sev}{o.requirement_id} – {o.title} | {o.regulation} {o.reference} | {o.control} | "
                   f"{'; '.join(o.evidence)} | {SYSTEM_LABEL.get(o.system_of_record, o.system_of_record)} | {o.status} |")

    out += ["", "## Relevante frister", ""]
    for m in knowledge.timeline():
        out.append(f"- {m['date']} – {m['regulation']}: {m['event']}" + (" _(verificér)_" if m.get("verify") else ""))
    out.append("")
    return "\n".join(out)

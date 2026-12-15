"""Markdown-dossier pr. AI-system (US4)."""
from __future__ import annotations

from . import incidents, knowledge
from .intake.engine import missing_required, stale_answers
from .models import AISystem

STATUS_LABEL = {"complete": "fuldstændig", "pending_answers": "afventer svar",
                "pending_legal_review": "afventer juridisk vurdering", "inconsistent": "modstridende svar – blokeret"}
DPIA_STATUS_LABEL = {
    "not_relevant": "ikke relevant", "required": "påkrævet (art. 35(3) eller Datatilsynets liste)",
    "required_pending_answers": "påkrævet, indtil ubesvarede spørgsmål er afklaret (grundlaget hviler på antagelser)",
    "decided_required": "påkrævet efter den dataansvarliges beslutning",
    "decided_not_required": "ikke påkrævet efter den dataansvarliges beslutning",
    "pending_controller_decision": "afventer den dataansvarliges beslutning",
    "required_by_policy": "påkrævet efter intern politik"}
APPLICABILITY_LABEL = {"current": "gælder nu", "future": "gælder fra", "not_applicable_transitional": "omfattes ikke (overgangsregel)"}
SOURCE_LABEL = {"binding_eu": "EU-ret", "binding_dk": "dansk ret", "supervisory": "tilsynspraksis",
                "supervisory_by_analogy": "tilsynspraksis (analogt)", "internal_policy": "intern politik",
                "internal_interpretation": "intern fortolkning"}
SYSTEM_LABEL = {"servicenow": "ServiceNow", "decision_focus": "Decision Focus", "aris": "ARIS", "governance_store": "Governance-store"}


def render(system: AISystem) -> str:
    """Dossieret som Markdown: hændelsespligter, beslutninger, åbne punkter, svar, klassifikation med begrundelser,
    krav og frister."""
    q = knowledge.questionnaire()
    qmap = q.by_id()
    c = system.classification
    out: list[str] = [f"# AI-dossier: {system.name}", "",
                      f"- **Id:** {system.id}  ", f"- **Version:** {system.version}  ",
                      f"- **Opdateret:** {system.updated_at}"]
    if c:
        out += [f"- **AI Act-risikoklasse:** {c.facts.get('ai_act.risk_class')}",
                f"- **Rolle:** {c.facts.get('ai_act.role')}",
                f"- **Governance-niveau:** {c.governance_tier} (revurdering hver {c.review_interval_months}. måned)",
                f"- **Vurderingens status:** {STATUS_LABEL.get(c.status, c.status)}",
                f"- **Vurderet pr.:** {c.as_of} med regelversion `{c.rule_version}`", "",
                "> Vurderingen er et beslutningsstøtteværktøj. Den er ikke en juridisk godkendelse og erstatter ikke "
                "Legal/Compliance' og DPO'ens vurdering."]
    if system.archived:
        a = system.archived
        out += ["", f"> **Arkiveret** {a.at} af {a.by}: {a.reason}"]
        if a.external_refs:
            out.append("> Poster i målsystemer på arkiveringstidspunktet: " + ", ".join(f"{SYSTEM_LABEL.get(k, k)} `{v}`" for k, v in a.external_refs.items()))
        out.append("")
    if system.external_refs:
        out.append("- **Målsystemer:** " + ", ".join(f"{SYSTEM_LABEL.get(k, k)}: `{v}`" for k, v in system.external_refs.items()))

    if c and c.facts.get("gdpr.personal_data"):
        from .dpia import STATUS_LABEL as DPIA_DOC_LABEL
        crit = c.facts.get("gdpr.dpia_criteria", [])
        st = c.facts.get("gdpr.dpia_status")
        label = DPIA_STATUS_LABEL.get(st) or ("påkrævet" if c.facts.get("gdpr.dpia_required") else "ikke påkrævet")
        line = f"- **DPIA:** {label} ({len(crit)} af 9 EDPB-kriterier)"
        if system.dpia:
            line += f" – {system.dpia.id}, {DPIA_DOC_LABEL[system.dpia.status].lower()}"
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

    inc = incidents.overview(c)
    if inc and inc["tracks"]:
        out += ["", "## Ved en hændelse", "", "_Sporene håndteres parallelt (specs/014)._"]
        for t in inc["tracks"]:
            out += ["", f"**{t['label']}** ({t['reference']})"]
            out += [f"- {d['condition'] + ': ' if d['condition'] else ''}{d['text']}"
                    + (f" **{d['deadline']}**" if d["deadline"] else "") + f" ({d['reference']})" for d in t["duties"]]

    if system.decisions:
        out += ["", "## Beslutninger", ""]
        for d in system.decisions.values():
            out.append(f"- **{d.kind}**: {d.outcome} – {d.decided_by}, {d.decided_at[:10]}. {d.rationale}"
                       + (f" Reference: {d.reference}." if d.reference else "")
                       + (f" DPO'ens rådgivning: {d.dpo_advice}" if d.dpo_advice else ""))
            out += [f"  - {k}: {v}" for k, v in d.criteria_rationale.items()]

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

    out += ["", "## Krav", "", "| Krav | Hjemmel | Kildetype | Gælder | Kontrol | Evidens | Ejer-system | Status |",
            "|---|---|---|---|---|---|---|---|"]
    for o in system.obligations:
        sev = "🔴 " if o.severity == "critical" else ""
        when = APPLICABILITY_LABEL.get(o.applicability, o.applicability)
        if o.applicability != "current" and o.applies_from:
            when += f" {o.applies_from}"
        src = SOURCE_LABEL.get(o.source_type, o.source_type) + ("" if o.verification == "verified_primary" else " (ikke verificeret)")
        status = o.status + (" – skal genbekræftes" if o.reconfirm else "")
        out.append(f"| {sev}{o.requirement_id} – {o.title} | {o.regulation} {o.reference} | {src} | {when} | {o.control} | "
                   f"{'; '.join(o.evidence)} | {SYSTEM_LABEL.get(o.system_of_record, o.system_of_record)} | {status} |")

    out += ["", "## Relevante frister", ""]
    for m in knowledge.timeline():
        out.append(f"- {m['date']} – {m['regulation']}: {m['event']}" + (" _(verificér)_" if m.get("verify") else ""))
    out.append("")
    return "\n".join(out)

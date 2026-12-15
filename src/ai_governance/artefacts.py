"""Dokumentmotor – udløste compliance-dokumenter defineret i knowledge/artefacts/*.yaml (specs/007-dokumenter).

Typerne (udløser, afsnit, forudfyldning, forløb) ligger i YAML; her er kun evaluering, skabeloner,
validering og eksport. DPIA'en har sin egen implementering (dpia.py), men indgår i oversigten.
"""
from __future__ import annotations

import csv
import io
import re
from datetime import date
from typing import Any

from . import config, knowledge
from . import dpia as dpia_mod
from .conditions import evaluate
from .models import AISystem, Artefact

BASE_LABEL = {"draft": "Udkast", "review": "Til gennemgang", "approved": "Godkendt"}


# ---------------------------------------------------------------------- typer
def types() -> dict[str, dict[str, Any]]:
    """Dokumenttyperne i knowledge/artefacts/, slået op på id."""
    return {t["id"]: t for t in knowledge.artefact_types()}


def get_type(type_id: str) -> dict[str, Any]:
    """Én dokumenttype. `KeyError`, hvis den ikke findes."""
    t = types().get(type_id)
    if t is None:
        raise KeyError(f"Ukendt dokumenttype: {type_id}")
    return t


def status_labels(t: dict[str, Any]) -> dict[str, str]:
    """Statusnavne for typen (fx "Til gennemgang (DPO)")."""
    wf = t.get("workflow") or {}
    out = dict(BASE_LABEL)
    if wf.get("review"):
        out["review"] = f"Til gennemgang ({wf['review']})"
    if wf.get("approved_label"):
        out["approved"] = wf["approved_label"]
    return out


def transitions(t: dict[str, Any]) -> dict[str, set[str]]:
    """Tilladte statusskift: med gennemgang draft → review → approved, ellers draft → approved. Godkendt kan genåbnes."""
    if (t.get("workflow") or {}).get("review"):
        return {"draft": {"review"}, "review": {"approved", "draft"}, "approved": {"draft"}}
    return {"draft": {"approved"}, "approved": {"draft"}}


# ---------------------------------------------------------------------- kontekst og udløsning
def context(system: AISystem) -> dict[str, Any]:
    """Fakta, svar og krav, som udløsere og betingelser i dokumenttyperne evalueres mod."""
    facts = system.classification.facts if system.classification else {}
    ctx = dpia_mod.context(facts, dpia_mod.answers_for(system))   # specs/021 F5
    for o in system.obligations:
        ctx[f"req.{o.requirement_id}"] = True
    ctx["dpia.exists"] = system.dpia is not None
    ctx["dpia.status"] = system.dpia.status if system.dpia else None
    for tid in types():
        a = system.artefacts.get(tid)
        ctx[f"doc.{tid}.exists"] = a is not None
        ctx[f"doc.{tid}.status"] = a.status if a else None
    return ctx


def is_triggered(t: dict[str, Any], system: AISystem, ctx: dict[str, Any] | None = None) -> bool:
    """Udløses dokumenttypen for systemet (typens `trigger`)?"""
    return bool(system.classification) and evaluate(t["trigger"], ctx if ctx is not None else context(system))


def triggered_types(system: AISystem) -> list[dict[str, Any]]:
    """De dokumenttyper, systemet udløser."""
    ctx = context(system)
    return [t for t in types().values() if is_triggered(t, system, ctx)]


def visible_sections(t: dict[str, Any], system: AISystem, ctx: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Typens afsnit, der er relevante for systemet (`when`)."""
    ctx = ctx if ctx is not None else context(system)
    return [s for s in t["sections"] if evaluate(s.get("when"), ctx)]


# ---------------------------------------------------------------------- skabeloner
_PH = re.compile(r"\{([a-z]+)(?::([^{}]+))?\}")
_OPT = re.compile(r"\[\[(.*?)\]\]", re.S)


def _fmt(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, bool):
        return "Ja" if v else "Nej"
    if isinstance(v, (list, tuple)):
        return ", ".join(map(str, v))
    return str(v)


def _dpia_risks(system: AISystem) -> str:
    risks = system.dpia.risks if system.dpia else dpia_mod.proposed_risks(system)
    lines = []
    for r in risks:
        line = f"- {r.title}: {r.description}".rstrip(": ")
        if r.measures.strip():
            line += f" Foranstaltninger: {r.measures.strip()}"
        lines.append(line)
    if lines and not system.dpia:
        lines.insert(0, "Foreslået ud fra risikokataloget (ingen DPIA endnu):")
    return "\n".join(lines)


def _resolve(kind: str, arg: str | None, system: AISystem) -> str:
    facts = system.classification.facts if system.classification else {}
    if kind == "a" and arg:
        a = system.answers.get(arg)
        return dpia_mod._display(arg, a.value) if a is not None and a.value not in (None, "", []) else ""
    if kind == "f" and arg:
        return _fmt(facts.get(arg))
    if kind == "sys":
        return {"id": system.id, "name": system.name}.get(arg or "", "")
    if kind == "org":
        return str(config.section("organisation").get("name") or "virksomheden")
    if kind == "today":
        return date.today().isoformat()
    if kind == "dpia":
        d = system.dpia
        if arg == "risks":
            return _dpia_risks(system)
        if d is None:
            return ""
        if arg == "id":
            return d.id
        if arg == "status":
            return dpia_mod.STATUS_LABEL[d.status].lower()
        return (d.sections.get(arg or "") or "").strip()
    if kind == "doc" and arg:
        tid, _, field = arg.partition(":")
        a = system.artefacts.get(tid)
        if a is None:
            return ""
        if field == "status":
            return status_labels(get_type(tid))[a.status].lower()
        return a.id if field == "id" else (a.sections.get(field) or "").strip()
    raise ValueError(f"Ukendt pladsholder: {{{kind}{':' + arg if arg else ''}}}")


# Et ikke-udfyldt felt i et forslag, fx »[angiv frist]« (specs/023)
_TODO = re.compile(r"\[angiv[^\]]*\]")


def has_todo(text: str | None) -> bool:
    """Indeholder teksten et felt, brugeren skal udfylde (`[angiv …]`)?"""
    return bool(_TODO.search(text or ""))


def render_template(text: str, system: AISystem) -> str:
    """Udfyld pladsholdere ({a:svar}, {f:faktum}) i en forudfyldningstekst. Et segment i [[…]] udelades, hvis én af
    dets pladsholdere er tom.
    """
    def segment(m: re.Match[str]) -> str:
        inner = m.group(1)
        vals = [_resolve(k, a, system) for k, a in _PH.findall(inner)]
        if any(not v for v in vals):
            return ""
        return _PH.sub(lambda x: _resolve(x.group(1), x.group(2), system), inner)

    out = _OPT.sub(segment, text)
    return _PH.sub(lambda x: _resolve(x.group(1), x.group(2), system), out).strip()


def suggest(section: dict[str, Any], system: AISystem, ctx: dict[str, Any] | None = None) -> str:
    """Forslag til et afsnit: `value` (skabelon eller første matchende variant), ellers spørgsmål → svar."""
    value = section.get("value")
    text = ""
    if isinstance(value, str):
        text = render_template(value, system)
    elif isinstance(value, list):
        ctx = ctx if ctx is not None else context(system)
        hits = [render_template(v.get("text", ""), system) for v in value if evaluate(v.get("when"), ctx)]
        if section.get("value_mode") == "all":     # alle matchende varianter, adskilt af semikolon (specs/023)
            text = "; ".join(h for h in hits if h)
        else:                                       # første match
            text = hits[0] if hits else ""
    if not text and section.get("prefill"):
        text = dpia_mod.prefill_section(section, system)
    return text


# ---------------------------------------------------------------------- opret og validering
def create(system: AISystem, type_id: str) -> Artefact:
    """Opret et udløst dokument med forudfyldte afsnit. `ValueError`, hvis typen ikke udløses for systemet."""
    t = get_type(type_id)
    ctx = context(system)
    if not is_triggered(t, system, ctx):
        raise ValueError(f"{t['short']} udløses ikke for dette system")
    return Artefact(
        id=f"{t['id_prefix']}-{system.id.removeprefix('AIS-')}", type=type_id,
        sections={s["id"]: suggest(s, system, ctx) for s in visible_sections(t, system, ctx)},
        trigger_at_creation=sorted({o.requirement_id for o in system.obligations} & set(t.get("satisfies") or [])),
    )


def problems_for(system: AISystem, a: Artefact, target: str) -> list[str]:
    """Hvad mangler, før dokumentet kan få status `target`?"""
    if target == "draft":
        return []
    t = get_type(a.type)
    levels = {"review", True} | ({"approve"} if target == "approved" else set())
    out = [f"'{s['title']}' er ikke udfyldt" for s in visible_sections(t, system)
           if s.get("required") in levels and not (a.sections.get(s["id"]) or "").strip()]
    for s in visible_sections(t, system):
        n = len(_TODO.findall(a.sections.get(s["id"]) or ""))
        if n:
            out.append(f"'{s['title']}': {n} {'felt' if n == 1 else 'felter'} med [angiv …] er ikke udfyldt")
    if target == "approved" and t.get("outcome") and a.outcome not in (t["outcome"].get("options") or {}):
        out.append(f"Vælg '{t['outcome'].get('label', 'Konklusion')}'")
    return out


def outcome_option(t: dict[str, Any], a: Artefact | None) -> dict[str, Any] | None:
    """Den valgte konklusion (specs/016 FR-3) eller None."""
    if a is None or not t.get("outcome"):
        return None
    return (t["outcome"].get("options") or {}).get(a.outcome)


def outcome_ok(t: dict[str, Any], a: Artefact) -> bool:
    """Opfylder dokumentet sit krav? Uden struktureret konklusion: ja; ellers kun et udfald med `satisfies`."""
    if not t.get("outcome"):
        return True
    opt = outcome_option(t, a)
    return bool(opt and opt.get("satisfies"))


def satisfied_requirements(system: AISystem) -> set[str]:
    """Krav, hvor alle udløste dokumenter, der opfylder kravet, er godkendt."""
    ctx = context(system)
    trig = [t for t in types().values() if is_triggered(t, system, ctx)]
    out = set()
    for req in {r for t in trig for r in t.get("satisfies") or []}:
        needed = [t["id"] for t in trig if req in (t.get("satisfies") or [])]
        if all(system.artefacts.get(tid) and system.artefacts[tid].status == "approved"
               and outcome_ok(types()[tid], system.artefacts[tid]) for tid in needed):
            out.add(req)
    return out


# ---------------------------------------------------------------------- oversigt
def overview(system: AISystem) -> list[dict[str, Any]]:
    """Oversigt over systemets dokumenter (DPIA og udløste typer) med status til vurderingssiden."""
    facts = system.classification.facts if system.classification else {}
    out: list[dict[str, Any]] = []
    if facts.get("gdpr.dpia_required") or system.dpia:
        d = system.dpia
        out.append({"type": "dpia", "short": "DPIA", "title": "DPIA – konsekvensanalyse vedrørende databeskyttelse",
                    "reference": "GDPR art. 35", "trigger_text": "Behandlingen indebærer sandsynligvis en høj risiko (screening)",
                    "triggered": bool(facts.get("gdpr.dpia_required")), "format": "document",
                    "artefact": {"id": d.id, "status": d.status, "label": dpia_mod.STATUS_LABEL[d.status],
                                 "review_due": d.review_due, "needs_review": d.needs_review} if d else None})
    ctx = context(system)
    for t in types().values():
        trig = is_triggered(t, system, ctx)
        a = system.artefacts.get(t["id"])
        if not trig and a is None:
            continue
        out.append({"type": t["id"], "short": t["short"], "title": t["title"], "reference": t["reference"],
                    "trigger_text": t.get("trigger_text", ""), "triggered": trig, "format": t.get("format", "document"),
                    "satisfies": t.get("satisfies") or [],
                    "artefact": {"id": a.id, "status": a.status, "label": status_labels(t)[a.status],
                                 "review_due": a.review_due, "needs_review": a.needs_review} if a else None})
    return out


# ---------------------------------------------------------------------- eksport
def _require(system: AISystem, type_id: str) -> tuple[dict[str, Any], Artefact]:
    t = get_type(type_id)
    a = system.artefacts.get(type_id)
    if a is None:
        raise KeyError(f"Der er ikke oprettet {t['short']}")
    return t, a


def render(system: AISystem, type_id: str) -> str:
    """Dokumentet som Markdown til eksport."""
    t, a = _require(system, type_id)
    out = [f"# {t['title']}: {system.name}", "", f"*{t['reference']}*", "",
           f"- **Dokument-id:** {a.id}  ", f"- **AI-system:** {system.id}  ",
           f"- **Status:** {status_labels(t)[a.status]}  ", f"- **Oprettet:** {a.created_at}"]
    if a.approved_at:
        out.append(f"- **Godkendt:** {a.approved_at} af {a.approved_by}" + (f" – revurderes senest {a.review_due}" if a.review_due else ""))
    if a.reviewer or a.review_note:
        out.append(f"- **Gennemgået af:** {a.reviewer or '–'}" + (f" – {a.review_note}" if a.review_note else ""))
    opt = outcome_option(t, a)
    if t.get("outcome"):
        out.append(f"- **{t['outcome'].get('label', 'Konklusion')}:** {opt['label'] if opt else 'ikke valgt'}")
    if not is_triggered(t, system):
        out += ["", "> Dokumentet udløses ikke længere af systemets klassifikation."]
    if t.get("description"):
        out += ["", t["description"].strip()]
    secs = visible_sections(t, system)
    if t.get("format") == "register":
        out += ["", "| Kolonne | Værdi | Hjemmel |", "|---|---|---|"]
        out += [f"| {s['title']} | {(a.sections.get(s['id']) or '–').replace(chr(10), ' ').replace('|', '/')} | {s.get('reference', '')} |"
                for s in secs]
    else:
        for s in secs:
            out += ["", f"## {s['title']}", f"*{s.get('reference', '')}*", "", (a.sections.get(s["id"]) or "").strip() or "_Ikke udfyldt_"]
    return "\n".join(out) + "\n"


def row(system: AISystem, type_id: str) -> tuple[list[str], list[str]]:
    """Dokumentets afsnit som én CSV-række (overskrifter, værdier)."""
    t, a = _require(system, type_id)
    secs = t["sections"]
    return [s["title"] for s in secs], [(a.sections.get(s["id"]) or "").strip() for s in secs]


# Tegn, som får et regneark til at fortolke en celle som formel (CSV-/formelinjektion, specs/020).
_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def _safe_cell(value: str) -> str:
    """Foranstil `'`, hvis cellen ellers ville blive en formel i Excel. Teksten vises så uændret."""
    return "'" + value if value.startswith(_FORMULA_START) else value


def to_csv(header: list[str], rows: list[list[str]]) -> str:
    """Semikolonsepareret med BOM – åbner korrekt i dansk Excel. Celler, der ligner formler, neutraliseres."""
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";", lineterminator="\r\n")
    w.writerow([_safe_cell(c) for c in header])
    w.writerows([_safe_cell(c) for c in r] for r in rows)
    return "﻿" + buf.getvalue()


def to_tsv(values: list[str]) -> str:
    """Én linje til indsætning i et regneark (tabulatorsepareret, uden linjeskift i cellerne; formler neutraliseres)."""
    return "\t".join(_safe_cell(re.sub(r"\s+", " ", v).strip()) for v in values)


def export_all(systems: list[AISystem], type_id: str) -> str:
    """Samlet CSV for en dokumenttype på tværs af systemer (fx art. 30-fortegnelsen til Excel)."""
    t = get_type(type_id)
    header = [s["title"] for s in t["sections"]] + ["Dokumentstatus"]
    rows = []
    for s in systems:
        if s.archived or type_id not in s.artefacts:
            continue
        _, vals = row(s, type_id)
        rows.append(vals + [status_labels(t)[s.artefacts[type_id].status]])
    return to_csv(header, rows)

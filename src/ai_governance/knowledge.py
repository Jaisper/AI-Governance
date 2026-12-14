"""Indlæsning af vidensbasen (YAML) – regulering, spørgeskema og datamapping."""
from __future__ import annotations

import hashlib
import json
import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from .models import Questionnaire, Requirement


def knowledge_dir() -> Path:
    """Vidensbasens mappe: `AIGOV_KNOWLEDGE_DIR` eller `knowledge/` i repoet. Filerne caches pr. proces (`lru_cache`)."""
    env = os.environ.get("AIGOV_KNOWLEDGE_DIR")
    if env:
        return Path(env)
    return Path(__file__).resolve().parents[2] / "knowledge"


def _load(path: Path) -> Any:
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


@lru_cache
def questionnaire() -> Questionnaire:
    """Spørgeskemaet (knowledge/intake/questionnaire.yaml), valideret mod `Questionnaire`-modellen."""
    return Questionnaire.model_validate(_load(knowledge_dir() / "intake" / "questionnaire.yaml"))


@lru_cache
def fasttrack_profiles() -> tuple[dict[str, Any], ...]:
    """Fasttrack-profiler (specs/010-fasttrack)."""
    return tuple(_load(knowledge_dir() / "intake" / "fasttrack.yaml")["profiles"])


def fasttrack_profile(profile_id: str) -> dict[str, Any]:
    """Én fasttrack-profil (specs/010). `KeyError`, hvis den ikke findes."""
    for p in fasttrack_profiles():
        if p["id"] == profile_id:
            return p
    raise KeyError(profile_id)


@lru_cache
def sources() -> dict[str, Any]:
    """Retskilderne med kildetype (bindende EU-ret, dansk ret, tilsynspraksis …) – grundlaget for sporbarheden."""
    return _load(knowledge_dir() / "regulations" / "sources.yaml")


def requirement_sources(req: Requirement) -> list[dict[str, str]]:
    """Links til de retsakter, et krav bygger på (kravets egen regulering + retsakter nævnt i `reference`)."""
    import re
    src = sources()
    hits: list[tuple[int, dict[str, Any]]] = []
    for act in src["acts"]:
        positions = [m.start() for p in act.get("patterns", []) for m in [re.search(p, req.reference)] if m]
        if act.get("primary") == req.regulation:
            hits.append((-1, act))
        elif positions:
            hits.append((min(positions), act))
    hits.sort(key=lambda h: h[0])
    return [{"id": a["id"], "label": a["label"], "url": src["url"].format(celex=a["celex"])} for _, a in hits]


VERIFICATION_KEYS = frozenset({"verification", "verified_on", "verification_note"})


@lru_cache
def requirements() -> tuple[Requirement, ...]:
    """Alle krav fra knowledge/regulations/*.yaml, valideret mod `Requirement`. Hvert krav har kildetype,
    verifikation og anvendelsesdato (specs/011, specs/014).
    """
    reqs: list[Requirement] = []
    for path in sorted((knowledge_dir() / "regulations").glob("*.yaml")):
        doc = _load(path)
        if not doc or "requirements" not in doc:
            continue
        defaults = doc.get("defaults") or {}
        if VERIFICATION_KEYS & set(defaults):
            # specs/014 FR-1 (R4-02): et nyt krav må aldrig arve en kontrol, der er foretaget før det fandtes
            raise ValueError(f"{path.name}: verifikation må ikke stå under defaults – angiv den på hvert krav")
        for item in doc["requirements"]:
            if "verification" not in item:
                raise ValueError(f"{path.name}: kravet {item.get('id')} mangler 'verification'")
            if item["verification"] == "verified_primary" and not (item.get("verified_on") and item.get("verification_note")):
                raise ValueError(f"{path.name}: kravet {item.get('id')} er verificeret uden 'verified_on' og 'verification_note'")
            reqs.append(Requirement.model_validate({"regulation": doc["regulation"], **defaults, **item}))
    ids = [r.id for r in reqs]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise ValueError(f"Dublerede krav-id'er i vidensbasen: {sorted(dupes)}")
    return tuple(reqs)


@lru_cache
def data_ownership() -> dict[str, Any]:
    """Datamappingen til målsystemerne. Kun felter herfra må sendes ud (CLAUDE.md)."""
    return _load(knowledge_dir() / "mappings" / "data_ownership.yaml")


@lru_cache
def dpia_rules() -> dict[str, Any]:
    """DPIA-screeningens regler: art. 35(3), Datatilsynets liste, EDPB's kriterier og intern politik."""
    return _load(knowledge_dir() / "gdpr" / "dpia.yaml")


@lru_cache
def dpia_template() -> dict[str, Any]:
    """DPIA-dokumentets afsnit og deres forudfyldning."""
    return _load(knowledge_dir() / "gdpr" / "dpia_template.yaml")


@lru_cache
def dpia_risks() -> dict[str, Any]:
    """Kataloget over typiske risici, der foreslås i en ny DPIA."""
    return _load(knowledge_dir() / "gdpr" / "dpia_risks.yaml")


@lru_cache
def classification_rules() -> dict[str, Any]:
    """Fortolkningsregler til klassifikationen (specs/009)."""
    return _load(knowledge_dir() / "rules" / "classification.yaml")


@lru_cache
def timeline() -> list[dict[str, Any]]:
    """Reguleringens milepæle (anvendelsesdatoer) til tidslinjen."""
    return _load(knowledge_dir() / "regulations" / "timeline.yaml")["milestones"]


@lru_cache
def artefact_types() -> tuple[dict[str, Any], ...]:
    """Dokumenttyper fra knowledge/artefacts/*.yaml, sorteret efter `order` (specs/007-dokumenter)."""
    docs = [_load(p) for p in sorted((knowledge_dir() / "artefacts").glob("*.yaml"))]
    ids = [d["id"] for d in docs]
    if len(set(ids)) != len(ids):
        raise ValueError(f"Dublerede dokumenttyper: {ids}")
    return tuple(sorted(docs, key=lambda d: (d.get("order", 999), d["id"])))


def definition_hash(req: Requirement) -> str:
    """Hash af et kravs definition – bruges til at opdage, at et krav er ændret, efter status blev sat (specs/011)."""
    data = req.model_dump(exclude={"evidence"})
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


# Redaktionelle nøgler: vises for brugeren, men ændrer ikke reglerne (specs/013 FR-3). Svarmulighedernes tekster hører
# også hertil. Alt andet – betingelser, ids, kildetyper, referencer, datoer, kontroller, evidens og skabelonernes
# struktur (prefill, værdier, required) – er normativt. Undtagelser (specs/014 FR-7): et spørgsmåls og et stopspørgsmåls
# `text` definerer, hvad svaret betyder, og er normativ; og de svar og fakta ({a:…}/{f:…}), en redaktionel tekst
# henter ind, tæller med.
EDITORIAL_KEYS = frozenset({"help", "why", "guide", "guidance", "option_help", "text", "title", "short", "description",
                            "trigger_text", "notes", "verification_note", "label", "summary", "message", "measures"})
_PLACEHOLDER = re.compile(r"\{([af]):([^{}]+)\}")


def _is_question(node: dict[str, Any]) -> bool:
    """Et spørgsmål i spørgeskemaet eller et stopspørgsmål i en fasttrack-profil."""
    return "id" in node and "text" in node and ("type" in node or "reason" in node)


def _placeholders(node: Any) -> list[str]:
    found: set[str] = set()

    def walk(n: Any) -> None:
        if isinstance(n, str):
            found.update(f"{k}:{v}" for k, v in _PLACEHOLDER.findall(n))
        elif isinstance(n, (list, tuple)):
            for x in n:
                walk(x)
        elif isinstance(n, dict):
            for x in n.values():
                walk(x)
    walk(node)
    return sorted(found)


def normative(node: Any) -> Any:
    """Vidensbasen uden redaktionel tekst – grundlaget for regelversionen."""
    if isinstance(node, dict):
        out = {}
        question = _is_question(node)
        for k, v in node.items():
            if k in EDITORIAL_KEYS and not (k == "text" and question):
                refs = _placeholders(v)
                if refs:
                    out[f"{k}@refs"] = refs
                continue
            out[str(k)] = sorted(map(str, v)) if k == "options" and isinstance(v, dict) else normative(v)
        return out
    if isinstance(node, list):
        return [normative(x) for x in node]
    return node


def rule_version_of(root: Path) -> str:
    """Regelversionen for en vidensbase i mappen `root`: hash af det normative indhold i alle YAML-filer, så ren
    redaktionel tekst ikke ændrer versionen (se `normative`).
    """
    h = hashlib.sha256()
    for p in sorted(root.rglob("*.yaml")):
        h.update(p.relative_to(root).as_posix().encode())
        h.update(json.dumps(normative(_load(p)), sort_keys=True, ensure_ascii=False, default=str).encode())
    return h.hexdigest()[:12]


@lru_cache
def rule_version() -> str:
    """Hash af vidensbasens normative indhold (specs/013 FR-3): betingelser og krav, ikke hjælpetekster eller
    formatering. Gemmes på hver klassifikation (specs/011 FR-3); se knowledge/CHANGELOG.md. Caches pr. proces."""
    return rule_version_of(knowledge_dir())


@lru_cache
def incident_rules() -> dict[str, Any]:
    """Pligter ved alvorlige hændelser pr. rolle (specs/011 FR-5)."""
    return _load(knowledge_dir() / "rules" / "incidents.yaml")

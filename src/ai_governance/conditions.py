"""Lille, sikker betingelsesmotor til `when` og `applies_when` i YAML-vidensbasen.

Syntaks (ingen eval):
    {all: [...]}, {any: [...]}, {not: {...}}
    {fact: <navn>, eq: v} | ne | in: [..] | contains: v | contains_any: [..] | exists: bool
"""
from __future__ import annotations

from typing import Any, Mapping

_MISSING = object()


def get_fact(facts: Mapping[str, Any], name: str) -> Any:
    """Slå et fakta op – først som flad nøgle, derefter som punktum-sti i nestede dicts."""
    if name in facts:
        return facts[name]
    node: Any = facts
    for part in name.split("."):
        if isinstance(node, Mapping) and part in node:
            node = node[part]
        else:
            return _MISSING
    return node


def evaluate(cond: Mapping[str, Any] | None, facts: Mapping[str, Any]) -> bool:
    """Evaluér en betingelse mod fakta/svar. En tom betingelse er sand.

    Et fakta, der ikke findes, gør alle sammenligninger falske – også `ne` – så en regel aldrig udløses af et
    manglende svar. Konservative antagelser for manglende svar ligger i klassifikationen, ikke her. Brug
    `exists: false` for at teste for et manglende svar.
    """
    if not cond:
        return True
    if "all" in cond:
        return all(evaluate(c, facts) for c in cond["all"])
    if "any" in cond:
        return any(evaluate(c, facts) for c in cond["any"])
    if "not" in cond:
        return not evaluate(cond["not"], facts)
    if "fact" not in cond:
        raise ValueError(f"Ugyldig betingelse: {cond!r}")

    value = get_fact(facts, cond["fact"])
    if "exists" in cond:
        return (value is not _MISSING and value is not None) == bool(cond["exists"])
    if value is _MISSING:
        return False
    if "eq" in cond:
        return value == cond["eq"]
    if "ne" in cond:
        return value != cond["ne"]
    if "in" in cond:
        return value in cond["in"]
    if "contains" in cond:
        return isinstance(value, (list, tuple, set)) and cond["contains"] in value
    if "contains_any" in cond:
        return isinstance(value, (list, tuple, set)) and any(v in value for v in cond["contains_any"])
    raise ValueError(f"Ukendt operator i betingelse: {cond!r}")

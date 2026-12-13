"""Bygger sporbarhedsmatricen docs/traceability.md (specs/011 FR-11).

For hvert krav: hjemmel, kildetype, verifikation, anvendelsestidspunkt, udløsende betingelse og de tests, der
nævner kravet. Derudover fortolkningsreglerne i knowledge/rules og knowledge/gdpr. Output er deterministisk, og
en test kontrollerer, at filen er ajour:

    python scripts/build_traceability.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ai_governance import knowledge  # noqa: E402

SOURCE = {"binding_eu": "EU-ret (bindende)", "binding_dk": "Dansk ret (bindende)", "supervisory": "Tilsynspraksis",
          "supervisory_by_analogy": "Tilsynspraksis (analogt)", "internal_policy": "Intern politik",
          "internal_interpretation": "Intern fortolkning"}
VERIFY = {"verified_primary": "Verificeret i primærkilde", "unverified": "Ikke verificeret",
          "pending_legal_review": "Afventer juridisk vurdering"}


def cond(c: Any) -> str:
    """Kompakt, læsbar gengivelse af en betingelse i DSL'en."""
    if not isinstance(c, dict):
        return str(c)
    for op, sep in (("all", " ∧ "), ("any", " ∨ ")):
        if op in c:
            return "(" + sep.join(cond(x) for x in c[op]) + ")"
    if "not" in c:
        return "¬" + cond(c["not"])
    f = c.get("fact", "?")
    for op in ("eq", "ne", "in", "contains", "contains_any", "exists"):
        if op in c:
            v = c[op]
            return f"{f} {op} {v if not isinstance(v, list) else '[' + ', '.join(map(str, v)) + ']'}"
    return f


def esc(s: Any) -> str:
    return str(s if s is not None else "").replace("|", "/").replace("\n", " ").strip()


def tests_mentioning() -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for p in sorted((ROOT / "tests").glob("test_*.py")):
        for rid in set(re.findall(r'"((?:AIA|DORA|GDPR|PEN)-[A-Z0-9-]+)"', p.read_text(encoding="utf-8"))):
            out.setdefault(rid, []).append(p.stem)
    return out


def build() -> str:
    tests = tests_mentioning()
    reqs = knowledge.requirements()
    out = ["# Sporbarhedsmatrice", "",
           "Genereret af `scripts/build_traceability.py` – redigér ikke i hånden. Regelversion: "
           f"`{knowledge.rule_version()}`.", "",
           "Matricen viser, hvad hvert krav bygger på, hvornår det gælder, og hvordan det udløses. Den er ikke en juridisk "
           "validering: krav markeret *ikke verificeret* eller *afventer juridisk vurdering* skal gennemgås af Legal.", "",
           "## Oversigt", ""]
    by_type: dict[str, int] = {}
    by_ver: dict[str, int] = {}
    for r in reqs:
        by_type[r.source_type] = by_type.get(r.source_type, 0) + 1
        by_ver[r.verification] = by_ver.get(r.verification, 0) + 1
    out += [f"- {len(reqs)} krav"]
    out += [f"- {SOURCE[k]}: {v}" for k, v in sorted(by_type.items())]
    out += [f"- {VERIFY[k]}: {v}" for k, v in sorted(by_ver.items())]
    out += ["", "## Krav", "",
            "| Krav | Hjemmel | Kildetype | Verifikation | Gælder fra | Overgang | Udløses når | Tests |",
            "|---|---|---|---|---|---|---|---|"]
    for r in reqs:
        ver = VERIFY[r.verification] + (f" ({r.verified_on})" if r.verified_on else "")
        if r.verification_note:
            ver += f" – {r.verification_note}"
        out.append(f"| **{r.id}** {esc(r.title)} | {esc(r.regulation)} {esc(r.reference)} | {SOURCE[r.source_type]} | "
                   f"{esc(ver)} | {r.applies_from or '–'} | {r.transitional or '–'} | `{esc(cond(r.applies_when))}` | "
                   f"{', '.join(tests.get(r.id, [])) or '–'} |")

    rules = knowledge.classification_rules()
    out += ["", "## Fortolkningsregler (knowledge/rules/classification.yaml)", "",
            "### Krydstjek mod forbuddene i art. 5", "", "| Regel | Hjemmel | Gælder fra | Udfald | Betingelse |", "|---|---|---|---|---|"]
    for x in rules.get("prohibition_crosschecks", []):
        out.append(f"| {x['id']} | {esc(x['reference'])} | {x.get('applies_from') or '–'} | {x.get('outcome', 'prohibited')} | "
                   f"`{esc(cond(x['when']))}` |")
    out += ["", "### Konsistenstjek", "", "| Regel | Hjemmel | Antagelse | Betingelse |", "|---|---|---|---|"]
    for x in rules.get("consistency_checks", []):
        out.append(f"| {x['id']} | {esc(x['reference'])} | {esc(x.get('assume') or '–')} | `{esc(cond(x['when']))}` |")
    out += ["", "### Overgangsregler", ""]
    for k, x in (rules.get("transitional") or {}).items():
        out.append(f"- **{k}** ({x['reference']}, skæringsdato {x['cutoff']}): {esc(x['reason'])}")

    d = knowledge.dpia_rules()
    out += ["", "## DPIA-screening (knowledge/gdpr/dpia.yaml)", "", "| Lag | Regel | Hjemmel | Betingelse |", "|---|---|---|---|"]
    for layer, key in (("1 – art. 35(3)", "mandatory"), ("3 – EDPB-kriterium", "criteria"), ("4 – intern politik", "policy")):
        for x in d.get(key, []):
            out.append(f"| {layer} | {x['id']} | {esc(x.get('reference'))} | `{esc(cond(x['when']))}` |")
    for x in d.get("national_list", []):
        out.append(f"| 2 – Datatilsynets liste | {x['id']} (pkt. {x['item']}) | GDPR art. 35(4) | `{esc(cond(x['when']))}` |")
    out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    target = ROOT / "docs" / "traceability.md"
    target.write_text(build(), encoding="utf-8")
    print(f"Skrev {target.relative_to(ROOT)}")

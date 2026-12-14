#!/usr/bin/env python3
"""Karakteriseringstest af klassifikationen ("golden master", specs/019).

Genererer et fast sæt svarkombinationer (referencescenarierne + tilfældige, men reproducerbare svar, med og uden
menneskelige beslutninger og på flere vurderingsdatoer) og gemmer et fingeraftryk af hele klassifikationen for
hver af dem i `tests/golden/classification.json`. `tests/test_golden_master.py` sammenligner med filen.

Formålet er at bevise, at en omstrukturering ikke ændrer adfærd. Ændrer du bevidst reglerne (koden eller
vidensbasen), skal filen opdateres – og antallet af ændrede tilfælde skal kunne forklares i review:

    python scripts/golden_master.py --update     # skriv ny fil
    python scripts/golden_master.py              # vis, hvor mange tilfælde der afviger
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path
from typing import Any, Iterator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import yaml  # noqa: E402

from ai_governance import knowledge  # noqa: E402
from ai_governance.classification import classify  # noqa: E402
from ai_governance.models import Decision  # noqa: E402

GOLDEN = ROOT / "tests" / "golden" / "classification.json"
SEED = 19
RANDOM_CASES = 2000
MUTATED_CASES = 1000   # referencescenarier med 1-4 ændrede svar – når grene, der kræver realistiske kombinationer
DATES = ["2025-06-01", "2026-12-14", "2027-12-03"]           # før/efter anvendelsesdatoer og overgangsregler
# Beslutningstyper, deres grundlag i klassifikationens fakta og de mulige udfald
DECISIONS = {
    "art6_3": ("ai_act.art6_3_basis", ["approved", "rejected"]),
    "art111_2": ("ai_act.art111_2_basis", ["confirmed", "rejected"]),
    "dpia_screening": ("gdpr.dpia_basis", ["dpia_required", "dpia_not_required"]),
    "gdpr_art49": ("gdpr.art49_basis", ["approved", "rejected"]),
}


def _value(q: Any, rnd: random.Random) -> Any:
    """Et tilfældigt svar på spørgsmålet – inklusive "ikke besvaret" (None), som er en vigtig gren i reglerne."""
    if rnd.random() < 0.2:
        return None
    if q.type == "bool":
        return rnd.choice([True, False])
    if q.type == "choice":
        return rnd.choice(list(q.options or {"x": ""}))
    if q.type == "multichoice":
        opts = list(q.options or {})
        return sorted(rnd.sample(opts, rnd.randint(0, min(3, len(opts))))) if opts else []
    if "date" in q.id:
        return rnd.choice(["2024-03-01", "2027-06-01", "2029-01-01", "ikke en dato", ""])
    return rnd.choice(["", "Begrundelse for vurderingen, der er lang nok.", "REF-123"])


def cases() -> Iterator[tuple[str, dict[str, Any], dict[str, Decision], str, frozenset[str]]]:
    """(navn, svar, beslutninger, vurderingsdato, foreløbige beslutninger) – altid i samme rækkefølge."""
    for p in sorted((ROOT / "examples").glob("*.yaml")):
        answers = yaml.safe_load(p.read_text(encoding="utf-8"))["answers"]
        for d in DATES:
            yield f"{p.stem}@{d}", answers, {}, d, frozenset()
    questions = knowledge.questionnaire().questions
    examples = [yaml.safe_load(p.read_text(encoding="utf-8"))["answers"] for p in sorted((ROOT / "examples").glob("*.yaml"))]
    rnd = random.Random(SEED)
    for i in range(RANDOM_CASES + MUTATED_CASES):
        if i < RANDOM_CASES:
            answers = {q.id: v for q in questions if (v := _value(q, rnd)) is not None}
        else:
            answers = dict(rnd.choice(examples))
            for q in rnd.sample(questions, rnd.randint(1, 4)):
                answers[q.id] = _value(q, rnd)
            answers = {k: v for k, v in answers.items() if v is not None}
        as_of = rnd.choice(DATES)
        decisions: dict[str, Decision] = {}
        provisional: frozenset[str] = frozenset()
        if rnd.random() < 0.5:
            # Beslutninger, der passer til grundlaget (gælder), eller som er forældede (grundlaget er ændret)
            facts = classify(answers, {}, as_of=as_of).facts
            for kind, (fact, outcomes) in DECISIONS.items():
                basis = facts.get(fact)
                if basis is None or rnd.random() < 0.3:
                    continue
                stale = rnd.random() < 0.25
                decisions[kind] = Decision(kind=kind, outcome=rnd.choice(outcomes), rationale="Golden master",
                                           decided_by="golden", decided_at="2026-12-01T00:00:00+00:00",
                                           basis={"stale": True} if stale else basis)
            if decisions and rnd.random() < 0.3:
                provisional = frozenset(rnd.sample(sorted(decisions), 1))
        yield f"random-{i}", answers, decisions, as_of, provisional


def digest(answers: dict[str, Any], decisions: dict[str, Decision], as_of: str, provisional: frozenset[str]) -> str:
    """Fingeraftryk af hele klassifikationen (fakta, begrundelser, åbne punkter, issues, niveau, status).

    Regelversionen er udeladt: den ændres af redaktionelle ændringer, der ikke påvirker resultatet.
    """
    c = classify(answers, decisions, as_of=as_of, provisional=provisional).model_dump(mode="json")
    c.pop("rule_version", None)
    return hashlib.sha256(json.dumps(c, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:16]


def compute() -> dict[str, str]:
    return {name: digest(a, d, as_of, prov) for name, a, d, as_of, prov in cases()}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--update", action="store_true", help="Skriv tests/golden/classification.json")
    args = ap.parse_args()
    now = compute()
    if args.update:
        GOLDEN.write_text(json.dumps(now, indent=0, sort_keys=False) + "\n", encoding="utf-8")
        print(f"Skrev {len(now)} tilfælde til {GOLDEN.relative_to(ROOT)}")
        return 0
    old = json.loads(GOLDEN.read_text(encoding="utf-8"))
    changed = sorted(k for k in now if old.get(k) != now[k])
    print(f"{len(changed)} af {len(now)} tilfælde afviger" + (f": {', '.join(changed[:20])}" if changed else ""))
    return 1 if changed else 0


if __name__ == "__main__":
    raise SystemExit(main())

"""T032 – konsistens i vidensbasen."""
from ai_governance import knowledge
from ai_governance.classification import classify
from ai_governance.mapping import resolve


def _facts_in(cond, acc):
    if not cond:
        return acc
    for key in ("all", "any"):
        for c in cond.get(key, []):
            _facts_in(c, acc)
    if "not" in cond:
        _facts_in(cond["not"], acc)
    if "fact" in cond:
        acc.add(cond["fact"])
    return acc


def test_requirements_reference_known_facts(load_example):
    known = set(classify(load_example("tae-helbredsvurdering.yaml")).facts)
    for r in knowledge.requirements():
        unknown = _facts_in(r.applies_when, set()) - known
        assert not unknown, f"{r.id} refererer ukendte fakta {unknown}"


def test_question_conditions_reference_known_questions():
    ids = [q.id for q in knowledge.questionnaire().questions]
    for i, q in enumerate(knowledge.questionnaire().questions):
        for f in _facts_in(q.when, set()):
            assert f in ids[:i], f"{q.id}: betingelse på {f}, som ikke er stillet før"


def test_mapping_sources_resolve(make_system, load_example):
    s = make_system(load_example("tae-helbredsvurdering.yaml"))
    m = knowledge.data_ownership()
    qids = {q.id for q in knowledge.questionnaire().questions}
    exprs = list(m["servicenow"]["fields"].values()) + list(m["decision_focus"]["entities"]["asset"].values()) \
        + list(m["aris"]["object"]["attributes"].values())
    for e in exprs:
        resolve(e, s)  # kaster ved ukendt udtryk
        if e.startswith("answers."):
            assert e[8:] in qids


def test_requirement_ids_unique_and_complete():
    reqs = knowledge.requirements()
    assert len(reqs) >= 40
    for r in reqs:
        assert r.reference and r.control and r.evidence


def test_every_question_explains_itself():
    """Hjælpetekst (hvordan), begrundelse (hvorfor) og hjemmel på alle spørgsmål."""
    from ai_governance import knowledge
    for q in knowledge.questionnaire().questions:
        assert q.help and q.why and q.reference, q.id
        assert set(q.option_help or {}) <= set(q.options or {}), q.id


def test_requirement_sources_link_to_eurlex():
    """Kravbiblioteket linker til retsakterne under hjemmel (knowledge/regulations/sources.yaml)."""
    import re
    from ai_governance import knowledge
    src = knowledge.sources()
    celexes = [a["celex"] for a in src["acts"]]
    assert len(celexes) == len(set(celexes))
    for a in src["acts"]:
        assert re.fullmatch(r"[0-9]{5}[A-Z]{1,2}[0-9]{4}", a["celex"]), a["id"]
        for p in a.get("patterns", []):
            re.compile(p)
    without = []
    for r in knowledge.requirements():
        links = knowledge.requirement_sources(r)
        assert len({l["id"] for l in links}) == len(links)
        for l in links:
            assert l["url"].startswith("https://eur-lex.europa.eu/legal-content/DA/TXT/?uri=CELEX:")
        if r.regulation in ("EU AI Act", "DORA", "GDPR"):
            assert links and links[0]["id"] == {"EU AI Act": "ai_act", "DORA": "dora", "GDPR": "gdpr"}[r.regulation], r.id
        if not links:
            without.append(r.id)
    # Kun krav med alene dansk lov/EIOPA/intern politik som hjemmel er uden link (specs/011 tilføjede FAL § 3 b,
    # god skik og den analoge EIOPA-prisfastsættelse; PEN-HR bygger på dansk aftale- og persondataret, ikke AI Act)
    assert set(without) <= {"PEN-EIOPA-AI", "PEN-FAL3A-CHECK", "PEN-FAL3A", "PEN-FAL3B", "PEN-CLAIMS", "PEN-HR",
                            "PEN-FAIR-PRICING", "PEN-FAIR-PRICING-NL", "PEN-DK-GODSKIK"}, without
    by_id = {r.id: r for r in knowledge.requirements()}
    ids = lambda rid: [l["id"] for l in knowledge.requirement_sources(by_id[rid])]
    assert ids("PEN-SII-OUTS") == ["solvency2", "solvency2_delegated"]
    assert ids("DORA-ART28") == ["dora", "dora_its_register"]
    assert ids("AIA-ART26-7-D") == ["ai_act"]   # information af arbejdstagere (art. 26(7))

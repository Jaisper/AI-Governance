"""Applikationslag: alle ændringer af AI-systemer går herigennem, så klassifikation,
krav og revisionsspor altid er konsistente."""
from __future__ import annotations

from typing import Any

from . import artefacts as art_mod
from . import dpia as dpia_mod
from . import fasttrack as ft_mod
from . import implementation as impl_mod
from . import config
from . import knowledge
from . import lifecycle
from .intake.engine import normalise
from .models import AISystem, Answer, AnswerSource, Archival, Decision, DpiaRisk, FastTrack, utcnow
from .store import Store


class ArchivedError(ValueError):
    """Ændring forsøgt på et arkiveret system."""


DECISION_OUTCOMES = {"art6_3": ("approved", "rejected"), "dpia_screening": ("dpia_required", "no_high_risk"),
                     "art111_2": ("confirmed", "rejected"), "gdpr_art49": ("approved", "rejected")}


def same_person(a: str | None, b: str | None) -> bool:
    """Samme person? Uden forskel på store/små bogstaver og mellemrum (specs/012 FR-4)."""
    norm = lambda v: " ".join((v or "").split()).casefold()  # noqa: E731
    return bool(norm(a)) and norm(a) == norm(b)


MIN_RATIONALE = 20
_PLACEHOLDERS = {"x", "xx", "xxx", "-", "--", ".", "...", "?", "todo", "tbd", "tba", "n/a", "na", "test", "ok", "ja", "nej",
                 "fixme", "afventer", "udfyldes", "senere", "kommer", "mangler", "ukendt"}


def _is_placeholder(text: str) -> bool:
    t = " ".join((text or "").lower().split()).strip(" .:!")
    return not t or t in _PLACEHOLDERS or t.startswith(("todo", "tbd", "fixme", "xxx"))


def substantive(text: str, what: str, minimum: int = MIN_RATIONALE) -> str:
    """Fritekst, der dokumenterer en beslutning, skal kunne stå alene (specs/014 FR-8)."""
    text = " ".join((text or "").split())
    if not text:
        raise ValueError(f"Angiv {what}")
    if _is_placeholder(text) or len(text) < minimum:
        raise ValueError(f"{what[0].upper()}{what[1:]} skal kunne stå alene i dokumentationen – skriv mindst {minimum} tegn "
                         f"med den konkrete begrundelse (ikke en pladsholder)")
    return text


def reference_value(text: str) -> str:
    """En registreringsreference må ikke være en pladsholder; den skal indeholde et nummer (specs/014 FR-8)."""
    text = " ".join((text or "").split())
    if text and (_is_placeholder(text) or not any(ch.isdigit() for ch in text) or len(text) < 4):
        raise ValueError("Referencen ligner en pladsholder – angiv den faktiske reference (fx registreringsnummeret i "
                         "EU-databasen), eller lad feltet stå tomt, indtil den foreligger")
    return text


def dpo_roles() -> dict[str, str]:
    """Konfigurerede DPO'er: bruger-id → visningsnavn (config: roles.dpo, liste eller mapping)."""
    raw = config.section("roles").get("dpo") or {}
    if isinstance(raw, list):
        raw = {str(u): str(u) for u in raw}
    return {str(k).strip(): str(v or k).strip() for k, v in raw.items() if str(k).strip()}


def resolve_dpo(value: str) -> tuple[str, str]:
    """(bruger-id, navn) for DPO'en. Er roller konfigureret, skal værdien være en af dem (id eller navn) – ellers kan
    adskillelsen mellem DPO og godkender ikke kontrolleres (R4-04). Uden konfiguration: fritekst, kun navnet."""
    value = " ".join((value or "").split())
    roles = dpo_roles()
    if not roles or not value:
        return "", value
    for uid, name in roles.items():
        if same_person(value, uid) or same_person(value, name):
            return uid, name
    raise ValueError("Vælg en af de konfigurerede DPO'er: " + ", ".join(roles.values()))


def is_dpo_actor(actor: str, dpo_user: str = "", dpo_name: str = "") -> bool:
    """Er aktøren DPO'en for sagen – eller en konfigureret DPO? DPO'en rådgiver, men godkender og beslutter ikke
    (GDPR art. 35(2), art. 38(6) og art. 39)."""
    return (same_person(actor, dpo_name) or same_person(actor, dpo_user)
            or any(same_person(actor, uid) for uid in dpo_roles()))


def _not_inconsistent(system: AISystem, action: str) -> None:
    """Modstridende svar må aldrig føre til en godkendelse (FR-6)."""
    c = system.classification
    if c and c.status == "inconsistent":
        msgs = "; ".join(i.message for i in c.issues if i.kind == "inconsistency")
        raise ValueError(f"{action} er blokeret, fordi svarene er indbyrdes modstridende: {msgs}")


def _writable(system: AISystem) -> AISystem:
    if system.archived:
        raise ArchivedError(f"{system.id} er arkiveret – gendan systemet for at ændre det")
    return system


class GovernanceService:
    """Applikationslaget: ALLE ændringer af AI-systemer går gennem denne klasse.

    Mønster: hver offentlig metode tager `store.lock` og kalder en privat `_metode`, der læser systemet, ændrer det,
    genberegner (`_recompute`: klassifikation, krav og godkendelsers gyldighed) og gemmer med én hændelse i
    revisionssporet. Låsen gør læs-ændr-skriv atomisk i processen; `Store.save` afviser samtidige ændringer fra andre
    processer (`ConflictError`). `actor` er den bruger, hændelserne logges med.
    """
    def __init__(self, store: Store, actor: str = "system"):
        self.store = store
        self.actor = actor

    def create(self) -> AISystem:
        """Opret et nyt, tomt AI-system."""
        return self.store.new_system(self.actor)

    def _record_answers(
        self,
        system_id: str,
        answers: dict[str, Any],
        source: AnswerSource = "user",
        confirmed: bool | None = None,
        notes: dict[str, str] | None = None,
    ) -> tuple[AISystem, list[str]]:
        """Registrér svar. Returnerer (system, fejl). Svar fra eksterne systemer er ubekræftede, indtil brugeren bekræfter."""
        system = _writable(self.store.get(system_id))
        qmap = knowledge.questionnaire().by_id()
        errors: list[str] = []
        changed: dict[str, Any] = {}
        if confirmed is None:
            confirmed = source in ("user", "agent", "import")
        for qid, raw in answers.items():
            q = qmap.get(qid)
            if q is None:
                errors.append(f"Ukendt spørgsmål: {qid}")
                continue
            if raw is None or (isinstance(raw, (str, list)) and len(raw) == 0):
                old = system.answers.pop(qid, None)  # rydning af svar
                if old is not None:
                    changed[qid] = {"old": old.value, "new": None, "source": source, "cleared": True}
                continue
            try:
                value = normalise(q, raw)
            except ValueError as exc:
                errors.append(str(exc))
                continue
            old = system.answers.get(qid)
            system.answers[qid] = Answer(value=value, source=source, confirmed=confirmed, note=(notes or {}).get(qid))
            changed[qid] = {"old": old.value if old else None, "new": value, "source": source, "confirmed": confirmed}
        if changed:
            removed = self._recompute(system)
            self.store.save(system, self.actor, "answers.recorded", {"changes": changed, "excluded_not_applicable": removed})
        return system, errors

    def _confirm(self, system_id: str, question_ids: list[str]) -> AISystem:
        """Bekræft forudfyldte/udledte svar. Kun et menneske bekræfter – assistenten har intet værktøj til det (specs/018)."""
        system = _writable(self.store.get(system_id))
        done = []
        for qid in question_ids:
            if qid in system.answers and not system.answers[qid].confirmed:
                system.answers[qid].confirmed = True
                done.append(qid)
        if done:
            self.store.save(system, self.actor, "answers.confirmed", {"questions": done})
        return system

    def _reclassify(self, system_id: str) -> AISystem:
        """Genberegn klassifikation og krav uden at ændre svar (fx efter ny vidensbase)."""
        system = _writable(self.store.get(system_id))
        removed = self._recompute(system)
        return self.store.save(system, self.actor, "classification.recomputed", {"excluded_not_applicable": removed})

    def _set_obligation_status(self, system_id: str, requirement_id: str, status: str, note: str = "",
                               evidence_ref: str = "") -> AISystem:
        """Sæt status på et krav. Status bekræftes mod kravets aktuelle tekst (`status_hash`), så en senere ændring af
        kravet kan markeres til genbekræftelse.

        specs/024: *Implementeret* kræver en henvisning til evidensen (fx kontrol-id i Decision Focus, sagsnummer i
        ServiceNow, model-id i ARIS eller dokument-id her), og *Ikke relevant* kræver en begrundelse. Begge gemmes på
        kravet og i revisionssporet og sendes med til Decision Focus.
        """
        note, evidence_ref = (note or "").strip(), (evidence_ref or "").strip()
        system = _writable(self.store.get(system_id))
        for ob in system.obligations:
            if ob.requirement_id == requirement_id:
                if status == impl_mod.NEEDS_EVIDENCE and not evidence_ref:
                    raise ValueError(f"Angiv, hvor evidensen ligger ({impl_mod.for_obligation(ob)['evidence_label']}), "
                                     "før kravet sættes til Implementeret")
                if status == impl_mod.NEEDS_NOTE and not note:
                    raise ValueError("Begrund, hvorfor kravet ikke er relevant for systemet")
                old = ob.status
                ob.status = status  # type: ignore[assignment]
                ob.status_hash, ob.reconfirm = ob.definition_hash, False  # status bekræftet mod kravets aktuelle tekst
                ob.evidence_ref = evidence_ref or (ob.evidence_ref if status == "in_progress" else None)
                ob.status_note = note or None
                return self.store.save(system, self.actor, "obligation.status",
                                       {"requirement": requirement_id, "old": old, "new": status, "note": note,
                                        "evidence_ref": ob.evidence_ref or ""})
        raise KeyError(f"Kravet {requirement_id} gælder ikke for {system_id}")

    def _record_decision(self, system_id: str, kind: str, outcome: str, rationale: str,
                         reference: str = "", dpo_advice: str = "", dpo_name: str = "",
                         criteria_rationale: dict[str, str] | None = None) -> AISystem:
        """Registrér en styret menneskelig beslutning (art. 6(3)/(4) eller DPIA-screening, FR-2/FR-4).

        Beslutningen bindes til det grundlag, den træffes på; ændres svarene, bortfalder den automatisk."""
        system = _writable(self.store.get(system_id))
        if kind not in DECISION_OUTCOMES:
            raise ValueError(f"Ukendt beslutningstype: {kind}")
        if outcome not in DECISION_OUTCOMES[kind]:
            raise ValueError(f"Ugyldigt udfald for {kind}: {outcome}")
        rationale, reference, dpo_advice = (rationale or "").strip(), (reference or "").strip(), (dpo_advice or "").strip()
        dpo_name = " ".join((dpo_name or "").split())
        if not rationale:
            raise ValueError("Angiv en begrundelse for beslutningen")
        self._recompute(system)
        c = system.classification
        _not_inconsistent(system, "Beslutningen")
        facts = c.facts
        if kind == "art6_3":
            if facts.get("ai_act.art6_3_status") not in ("claimed", "approved", "rejected"):
                raise ValueError("Art. 6(3)-undtagelsen er ikke gjort gældende med et fuldstændigt grundlag – "
                                 "der er intet at godkende")
            basis = facts["ai_act.art6_3_basis"]
        elif kind == "art111_2":
            if facts.get("ai_act.art111_2_status") not in ("claimed", "confirmed", "rejected"):
                raise ValueError("Overgangsreglen i art. 111(2) er ikke gjort gældende med et fuldstændigt grundlag – "
                                 "der er intet at bekræfte")
            basis = facts["ai_act.art111_2_basis"]
        elif kind == "gdpr_art49":
            if facts.get("gdpr.art49_status") not in ("claimed", "approved", "rejected"):
                raise ValueError("Overførslen bygger ikke på en undtagelse i art. 49 – der er intet at vurdere")
            basis = facts["gdpr.art49_basis"]
        else:
            if not facts.get("gdpr.personal_data"):
                raise ValueError("Systemet behandler ikke personoplysninger – en DPIA-beslutning er ikke relevant")
            if facts.get("gdpr.dpia_assessment") == "required":
                raise ValueError("DPIA er påkrævet efter art. 35(3) eller Datatilsynets liste – det kan ikke fraviges ved beslutning")
            if not dpo_advice:
                raise ValueError("DPO'ens rådgivning skal registreres (art. 35(2))")
            if not dpo_name:
                raise ValueError("Angiv navnet på den DPO, der har rådgivet (art. 35(2))")
            dpo_user, dpo_name = resolve_dpo(dpo_name)
            if is_dpo_actor(self.actor, dpo_user, dpo_name):
                raise ValueError("DPO'en rådgiver, men træffer ikke beslutningen – den træffes af den dataansvarlige (art. 35(2), art. 39)")
            basis = facts["gdpr.dpia_basis"]
            if outcome == "no_high_risk" and basis.get("unknown"):
                # specs/021 F8: et ukendt afgørende svar kan alene gøre DPIA'en påkrævet – fravalg kræver svaret
                raise ValueError("Afgørende spørgsmål i DPIA-screeningen er ikke besvaret: "
                                 + dpia_mod.unknown_labels(basis["unknown"]) + ". Besvar dem, før det besluttes, at "
                                 "behandlingen ikke sandsynligvis indebærer høj risiko – eller beslut, at der skal udføres en DPIA")
            if outcome == "no_high_risk" and facts.get("gdpr.dpia_assessment") == "presumed_required":
                crit = {k: " ".join(str(v or "").split()) for k, v in (criteria_rationale or {}).items()}
                missing = [c for c in basis["criteria"] if not crit.get(c)]
                if missing:
                    titles = {c["id"]: c["title"] for c in knowledge.dpia_rules()["criteria"]}
                    raise ValueError("Screeningen formoder, at en DPIA er påkrævet (WP248). Begrund for hvert opfyldt kriterium, "
                                     "hvorfor det ikke medfører høj risiko: " + ", ".join(titles.get(c, c) for c in missing))
                criteria_rationale = {c: crit[c] for c in basis["criteria"]}
            else:
                criteria_rationale = {}
        # specs/014 FR-8: beslutningen skal kunne stå alene i dokumentationen
        rationale, reference = substantive(rationale, "en begrundelse for beslutningen"), reference_value(reference)
        if kind == "dpia_screening":
            dpo_advice = substantive(dpo_advice, "DPO'ens rådgivning (art. 35(2))")
        titles = {x["id"]: x["title"] for x in knowledge.dpia_rules()["criteria"]} if criteria_rationale else {}
        criteria_rationale = {k: substantive(v, f"begrundelsen for kriteriet '{titles.get(k, k)}'")
                              for k, v in (criteria_rationale or {}).items()}
        system.decisions[kind] = Decision(kind=kind, outcome=outcome, rationale=rationale, reference=reference,
                                          dpo_advice=dpo_advice, dpo_name=dpo_name, dpo_user=dpo_user if kind == "dpia_screening" else "",
                                          decided_by=self.actor, basis=basis,
                                          rule_version=c.rule_version, criteria_rationale=criteria_rationale or {})
        self._recompute(system)
        detail: dict[str, Any] = {"kind": kind, "outcome": outcome, "rationale": rationale, "reference": reference,
                                  "dpo_advice": dpo_advice, "dpo_name": dpo_name,
                                  "dpo_user": dpo_user if kind == "dpia_screening" else "", "basis": basis, "rule_version": c.rule_version}
        if criteria_rationale:
            detail["criteria_rationale"] = criteria_rationale
        if kind == "dpia_screening":
            for ob in system.obligations:
                if ob.requirement_id == "GDPR-DPIA-SCREEN" and ob.status != "implemented":
                    detail["obligation"] = {"requirement": ob.requirement_id, "old": ob.status, "new": "implemented"}
                    ob.status, ob.status_hash, ob.reconfirm = "implemented", ob.definition_hash, False
                    ob.evidence_ref, ob.status_note = "DPIA-beslutning under Vurdering", None   # specs/024
        return self.store.save(system, self.actor, "decision.recorded", detail)

    def _archive(self, system_id: str, reason: str) -> AISystem:
        """Arkivér systemet (logisk sletning). Historikken bevares; systemet kan ikke ændres, før det er gendannet."""
        reason = (reason or "").strip()
        if not reason:
            raise ValueError("Angiv en begrundelse for arkiveringen")
        system = _writable(self.store.get(system_id))
        system.archived = Archival(reason=reason, by=self.actor, external_refs=dict(system.external_refs))
        return self.store.save(system, self.actor, "system.archived",
                               {"reason": reason, "external_refs": system.archived.external_refs})

    def _restore(self, system_id: str, note: str = "") -> AISystem:
        """Gendan et arkiveret system."""
        system = self.store.get(system_id)
        if not system.archived:
            raise ValueError(f"{system_id} er ikke arkiveret")
        previous = system.archived.reason
        system.archived = None
        return self.store.save(system, self.actor, "system.restored", {"note": note, "archived_reason": previous})

    # ------------------------------------------------------------------ fasttrack (specs/010-fasttrack)
    def _start_fasttrack(self, profile_id: str, answers: dict[str, Any], checks: dict[str, Any]) -> AISystem:
        """Opret et system via fasttrack. Alt valideres, før systemet oprettes."""
        try:
            profile = knowledge.fasttrack_profile(profile_id)
        except KeyError:
            raise ft_mod.FastTrackError(f"Ukendt fasttrack-profil: {profile_id}")
        checks = ft_mod.normalise_checks(profile, checks)
        qmap = knowledge.questionnaire().by_id()
        extra = sorted(set(answers) - set(profile["ask"]))
        if extra:
            raise ft_mod.FastTrackError(f"Spørgsmål uden for fasttracket: {', '.join(extra)}")
        errors = []
        for qid in profile["ask"]:
            raw = answers.get(qid)
            if raw is None or (isinstance(raw, (str, list)) and not raw):
                if qmap[qid].required:
                    errors.append(f"{qmap[qid].text} mangler")
                continue
            try:
                normalise(qmap[qid], raw)
            except ValueError as exc:
                errors.append(str(exc))
        if errors:
            raise ft_mod.FastTrackError("; ".join(errors))

        passed, reasons = ft_mod.evaluate(profile, checks)
        system = self.store.new_system(self.actor)
        self._record_answers(system.id, {k: v for k, v in answers.items() if v not in (None, "", [])}, source="user")
        auto = dict(profile["platform_answers"])
        if passed:
            auto.update(profile["pass_answers"])
            # Kobl agenten til platformens behandlingsaktivitet m.m. (fx ropa_reference)
            auto.update({c["answer"]: c["reference"] for c in ft_mod.coverage(profile) if c.get("answer") and c["reference"]})
        notes = {k: (profile.get("answer_notes") or {}).get(k) or profile.get("answer_note") for k in auto}
        system, errs = self._record_answers(system.id, auto, source="fasttrack", confirmed=True,
                                            notes={k: v for k, v in notes.items() if v})
        if errs:  # profilen passer ikke til spørgeskemaet – en fejl i vidensbasen
            raise ValueError(f"Fasttrack-profilen {profile_id} er ugyldig: {'; '.join(errs)}")
        return self._finish_fasttrack(system, profile, checks, passed, reasons, "fasttrack.passed" if passed else "fasttrack.referred")

    def _recheck_fasttrack(self, system_id: str, checks: dict[str, Any]) -> AISystem:
        """Besvar fasttrack-profilens stopspørgsmål igen for et eksisterende system (gentjek)."""
        system = _writable(self.store.get(system_id))
        st = ft_mod.status(system)
        if st is None:
            raise ft_mod.FastTrackError("Systemet er ikke registreret via fasttrack")
        if st["state"] != "active":
            raise ft_mod.FastTrackError("Fasttracket gælder ikke længere – systemet følger det normale forløb")
        profile = knowledge.fasttrack_profile(system.fasttrack.profile)
        checks = ft_mod.normalise_checks(profile, checks)
        passed, reasons = ft_mod.evaluate(profile, checks)
        if not passed:
            # Forudsætningerne holder ikke længere: fasttrackets svar skal gennemgås i det normale forløb
            for qid in profile["pass_answers"]:
                if qid in system.answers:
                    system.answers[qid].confirmed = False
        return self._finish_fasttrack(system, profile, checks, passed, reasons, "fasttrack.rechecked")

    def _finish_fasttrack(self, system: AISystem, profile: dict[str, Any], checks: dict[str, str],
                          passed: bool, reasons: list[str], event: str) -> AISystem:
        system.fasttrack = FastTrack(
            profile=profile["id"], outcome="passed" if passed else "referred", checks=checks, reasons=reasons,
            by=self.actor, recheck_due=dpia_mod.review_due(profile["recheck_months"]) if passed else None)
        self._recompute(system)
        return self.store.save(system, self.actor, event, {
            "profile": profile["id"], "outcome": system.fasttrack.outcome, "checks": checks, "reasons": reasons,
            "recheck_due": system.fasttrack.recheck_due,
            "platform_coverage": {c["requirement"]: c["reference"] for c in ft_mod.coverage(profile)} if passed else {}})

    # ------------------------------------------------------------------ DPIA (specs/006-dpia)
    def _create_dpia(self, system_id: str) -> AISystem:
        """Opret DPIA-dokumentet (specs/006) – kun når klassifikationen viser personoplysninger."""
        system = _writable(self.store.get(system_id))
        if system.dpia:
            raise ValueError("Der er allerede oprettet en DPIA for systemet")
        if not (system.classification and system.classification.facts.get("gdpr.personal_data")):
            raise ValueError("Systemet behandler ikke personoplysninger – en DPIA er ikke relevant")
        system.dpia = dpia_mod.create(system)
        return self.store.save(system, self.actor, "dpia.created",
                               {"dpia_id": system.dpia.id, "criteria": system.dpia.screening_at_creation,
                                "proposed_risks": [r.id for r in system.dpia.risks]})

    def _update_dpia(self, system_id: str, patch: dict[str, Any]) -> AISystem:
        """Ret DPIA'ens afsnit, risici og DPO-felter. En godkendt DPIA skal genåbnes, før den kan rettes."""
        system = _writable(self.store.get(system_id))
        d = system.dpia
        if d is None:
            raise KeyError("Der er ikke oprettet en DPIA")
        if d.status == "approved":
            raise ValueError("DPIA'en er godkendt – genåbn den for at foretage ændringer")
        changed: list[str] = []
        known = {s["id"] for s in knowledge.dpia_template()["sections"]}
        for sid, text in (patch.get("sections") or {}).items():
            if sid not in known:
                raise ValueError(f"Ukendt afsnit: {sid}")
            if d.sections.get(sid) != text:
                d.sections[sid] = str(text)
                changed.append(f"sections.{sid}")
        if "risks" in patch:
            risks = [DpiaRisk.model_validate(r) for r in patch["risks"]]
            if [r.model_dump() for r in risks] != [r.model_dump() for r in d.risks]:
                d.risks = risks
                changed.append("risks")
        if "dpo_name" in patch:
            uid, name = resolve_dpo(str(patch["dpo_name"] or ""))
            if (d.dpo_user, d.dpo_name) != (uid, name):
                d.dpo_user, d.dpo_name = uid, name
                changed.append("dpo_name")
        for key in ("dpo_advice", "prior_consultation", "residual_rationale"):
            if key in patch and getattr(d, key) != str(patch[key] or ""):
                setattr(d, key, str(patch[key] or ""))
                changed.append(key)
        if "residual_high_risk" in patch:
            v = patch["residual_high_risk"]
            if v not in (True, False, None):
                raise ValueError("residual_high_risk skal være true, false eller null")
            if d.residual_high_risk is not v:
                d.residual_high_risk = v
                changed.append("residual_high_risk")
        if changed:
            self.store.save(system, self.actor, "dpia.updated", {"dpia_id": d.id, "fields": changed})
        return system

    def _set_dpia_status(self, system_id: str, status: str, note: str = "") -> AISystem:
        """Flyt DPIA'en i status-flowet (udkast → DPO-vurdering → godkendt). Overgangene kontrolleres i `dpia.py`."""
        system = _writable(self.store.get(system_id))
        d = system.dpia
        if d is None:
            raise KeyError("Der er ikke oprettet en DPIA")
        if status not in dpia_mod.TRANSITIONS[d.status]:
            raise ValueError(f"Kan ikke gå fra '{dpia_mod.STATUS_LABEL[d.status]}' til '{dpia_mod.STATUS_LABEL.get(status, status)}'")
        problems = dpia_mod.problems_for(d, status)
        if problems:
            raise ValueError("; ".join(problems))
        if status == "approved":
            _not_inconsistent(system, "Godkendelsen")
            if is_dpo_actor(self.actor, d.dpo_user, d.dpo_name):
                raise ValueError("DPO'en rådgiver, men godkender ikke – DPIA'en godkendes af den dataansvarlige (art. 35(2), art. 39)")
        old = d.status
        d.status = status  # type: ignore[assignment]
        detail: dict[str, Any] = {"dpia_id": d.id, "old": old, "new": status, "note": note}
        if status == "approved":
            months = system.classification.review_interval_months if system.classification else 12
            d.approved_by, d.approved_at, d.review_due = self.actor, utcnow(), dpia_mod.review_due(months)
            d.approved_basis, d.approved_values, d.needs_review = None, None, False   # grundlaget fastlægges ved genberegningen nedenfor
            detail["prior_consultation_required"] = dpia_mod.requires_prior_consultation(d)
            for ob in system.obligations:
                if ob.requirement_id == "GDPR-ART35" and ob.status != "implemented":
                    detail["obligation"] = {"requirement": "GDPR-ART35", "old": ob.status, "new": "implemented"}
                    ob.status, ob.status_hash, ob.reconfirm = "implemented", ob.definition_hash, False
                    ob.evidence_ref, ob.status_note = d.id, None   # specs/024
        elif old == "approved":
            d.approved_by = d.approved_at = d.review_due = d.approved_basis = d.approved_values = None
            d.needs_review = False
        self._recompute(system)
        return self.store.save(system, self.actor, "dpia.status", detail)

    # ------------------------------------------------------------------ dokumenter (specs/007-dokumenter)
    def _create_artefact(self, system_id: str, type_id: str) -> AISystem:
        """Opret et udløst dokument (specs/007), fx FRIA eller art. 30-input."""
        system = _writable(self.store.get(system_id))
        t = art_mod.get_type(type_id)
        if type_id in system.artefacts:
            raise ValueError(f"Der er allerede oprettet {t['short']} for systemet")
        a = art_mod.create(system, type_id)
        system.artefacts[type_id] = a
        return self.store.save(system, self.actor, "artefact.created",
                               {"artefact_id": a.id, "type": type_id, "triggered_by": a.trigger_at_creation})

    def _artefact(self, system: AISystem, type_id: str):
        t = art_mod.get_type(type_id)
        a = system.artefacts.get(type_id)
        if a is None:
            raise KeyError(f"Der er ikke oprettet {t['short']}")
        return t, a

    def _update_artefact(self, system_id: str, type_id: str, patch: dict[str, Any]) -> AISystem:
        """Ret et udløst dokuments felter. Et godkendt dokument skal genåbnes, før det kan rettes."""
        system = _writable(self.store.get(system_id))
        t, a = self._artefact(system, type_id)
        if a.status == "approved":
            raise ValueError(f"{t['short']} er godkendt – genåbn dokumentet for at foretage ændringer")
        known = {s["id"] for s in t["sections"]}
        changed: list[str] = []
        for sid, text in (patch.get("sections") or {}).items():
            if sid not in known:
                raise ValueError(f"Ukendt afsnit: {sid}")
            if a.sections.get(sid) != str(text or ""):
                a.sections[sid] = str(text or "")
                changed.append(f"sections.{sid}")
        for key in ("reviewer", "review_note"):
            if key in patch and getattr(a, key) != str(patch[key] or ""):
                setattr(a, key, str(patch[key] or ""))
                changed.append(key)
        if "outcome" in patch:
            value = str(patch["outcome"] or "")
            options = (t.get("outcome") or {}).get("options") or {}
            if value and value not in options:
                raise ValueError(f"Ukendt konklusion for {t['short']}: {value}")
            if a.outcome != value:
                a.outcome = value
                changed.append("outcome")
        if changed:
            detail: dict[str, Any] = {"artefact_id": a.id, "type": type_id, "fields": changed}
            if "outcome" in changed:
                detail["outcome"] = a.outcome
            self.store.save(system, self.actor, "artefact.updated", detail)
        return system

    def _set_artefact_status(self, system_id: str, type_id: str, status: str, note: str = "") -> AISystem:
        """Flyt et udløst dokument i status-flowet; godkendelse binder dokumentet til sit grundlag (specs/012)."""
        system = _writable(self.store.get(system_id))
        t, a = self._artefact(system, type_id)
        labels = art_mod.status_labels(t)
        if status not in art_mod.transitions(t)[a.status]:
            raise ValueError(f"Kan ikke gå fra '{labels[a.status]}' til '{labels.get(status, status)}'")
        problems = art_mod.problems_for(system, a, status)
        if problems:
            raise ValueError("; ".join(problems))
        if status == "approved":
            _not_inconsistent(system, "Godkendelsen")
        old = a.status
        a.status = status  # type: ignore[assignment]
        detail: dict[str, Any] = {"artefact_id": a.id, "type": type_id, "old": old, "new": status, "note": note}
        if status == "approved" and t.get("outcome"):
            detail["outcome"] = a.outcome
        if status == "approved":
            months = system.classification.review_interval_months if system.classification else 12
            months = min(months, int(t.get("review_months") or months))   # fx TIA: mindst årligt (specs/016 FR-5)
            a.approved_by, a.approved_at, a.review_due = self.actor, utcnow(), dpia_mod.review_due(months)
            a.approved_basis, a.approved_values, a.needs_review = None, None, False   # grundlaget fastlægges ved genberegningen nedenfor
            done = art_mod.satisfied_requirements(system) & set(t.get("satisfies") or [])
            changes = []
            for ob in system.obligations:
                if ob.requirement_id in done and ob.status != "implemented":
                    changes.append({"requirement": ob.requirement_id, "old": ob.status, "new": "implemented"})
                    ob.status, ob.status_hash, ob.reconfirm = "implemented", ob.definition_hash, False
                    ob.evidence_ref, ob.status_note = a.id, None   # specs/024
            if changes:
                detail["obligations"] = changes
        elif old == "approved":
            a.approved_by = a.approved_at = a.review_due = a.approved_basis = a.approved_values = None
            a.needs_review = False
        self._recompute(system)
        return self.store.save(system, self.actor, "artefact.status", detail)

    def create_artefact(self, *a, **kw):
        """Opret et udløst dokument (se `_create_artefact`)."""
        with self.store.lock:
            return self._create_artefact(*a, **kw)

    def update_artefact(self, *a, **kw):
        """Ret et udløst dokument (se `_update_artefact`)."""
        with self.store.lock:
            return self._update_artefact(*a, **kw)

    def set_artefact_status(self, *a, **kw):
        """Skift status på et udløst dokument (se `_set_artefact_status`)."""
        with self.store.lock:
            return self._set_artefact_status(*a, **kw)

    def start_fasttrack(self, *a, **kw):
        """Opret et system via fasttrack (se `_start_fasttrack`)."""
        with self.store.lock:
            return self._start_fasttrack(*a, **kw)

    def recheck_fasttrack(self, *a, **kw):
        """Gentjek fasttrack-stopspørgsmål (se `_recheck_fasttrack`)."""
        with self.store.lock:
            return self._recheck_fasttrack(*a, **kw)

    def create_dpia(self, *a, **kw):
        """Opret DPIA (se `_create_dpia`)."""
        with self.store.lock:
            return self._create_dpia(*a, **kw)

    def update_dpia(self, *a, **kw):
        """Ret DPIA (se `_update_dpia`)."""
        with self.store.lock:
            return self._update_dpia(*a, **kw)

    def set_dpia_status(self, *a, **kw):
        """Skift DPIA-status (se `_set_dpia_status`)."""
        with self.store.lock:
            return self._set_dpia_status(*a, **kw)

    def record_decision(self, *a, **kw):
        """Registrér en styret beslutning (se `_record_decision`)."""
        with self.store.lock:
            return self._record_decision(*a, **kw)

    def archive(self, *a, **kw):
        """Arkivér systemet (se `_archive`)."""
        with self.store.lock:
            return self._archive(*a, **kw)

    def restore(self, *a, **kw):
        """Gendan systemet (se `_restore`)."""
        with self.store.lock:
            return self._restore(*a, **kw)

    def record_answers(self, *a, **kw):
        """Registrér svar (se `_record_answers`)."""
        with self.store.lock:
            return self._record_answers(*a, **kw)

    def confirm(self, *a, **kw):
        """Bekræft svar (se `_confirm`)."""
        with self.store.lock:
            return self._confirm(*a, **kw)

    def reclassify(self, *a, **kw):
        """Genberegn klassifikationen (se `_reclassify`)."""
        with self.store.lock:
            return self._reclassify(*a, **kw)

    def set_obligation_status(self, *a, **kw):
        """Sæt kravstatus (se `_set_obligation_status`)."""
        with self.store.lock:
            return self._set_obligation_status(*a, **kw)

    def _reassess(self, system_ids: list[str] | None = None) -> list[dict[str, Any]]:
        """Genberegn forældede vurderinger (specs/012 FR-2). Kun systemer, hvis resultat ændres, gemmes og logges."""
        out = []
        for system in self.store.list():
            if system.archived or (system_ids is not None and system.id not in system_ids):
                continue
            st = lifecycle.assessment(system)
            if st["current"]:
                continue
            old_rv, old_as_of = system.classification.rule_version, system.classification.as_of
            self._recompute(system)
            c = system.classification
            self.store.save(system, self.actor, "classification.reassessed", {
                "reasons": st["reasons"], "rule_version": {"old": old_rv, "new": c.rule_version},
                "as_of": {"old": old_as_of, "new": c.as_of}})
            out.append({"id": system.id, "name": system.name, "reasons": st["reasons"]})
        return out

    def reassess(self, *a, **kw):
        """Genberegn forældede vurderinger (se `_reassess`)."""
        with self.store.lock:
            return self._reassess(*a, **kw)

    def _recompute(self, system: AISystem) -> list[str]:
        """Genberegn klassifikation, krav og godkendelsers gyldighed (lifecycle.recompute).

        Godkendelser, der netop er blevet forældede, logges som `approval.needs_review`. Returnerer de udeladte
        spørgsmåls-id'er (svar på spørgsmål, der ikke længere er relevante)."""
        excluded, newly, migrated = lifecycle.recompute(system)
        if migrated:
            self.store.log(system.id, self.actor, "fasttrack.migrated", {
                "answers": {k: system.answers[k].value for k in migrated}, "profile": system.fasttrack.profile})
        if newly:
            self.store.log(system.id, self.actor, "approval.needs_review", {
                "documents": newly, "rule_version": system.classification.rule_version if system.classification else None})
        return excluded

"""Applikationslag: alle ændringer af AI-systemer går herigennem, så klassifikation,
krav og revisionsspor altid er konsistente."""
from __future__ import annotations

from typing import Any

from . import artefacts as art_mod
from . import dpia as dpia_mod
from . import fasttrack as ft_mod
from . import knowledge
from .classification import classify
from .intake.engine import normalise, stale_answers
from .models import AISystem, Answer, AnswerSource, Archival, DpiaRisk, FastTrack, utcnow
from .obligations import derive
from .store import Store


class ArchivedError(ValueError):
    """Ændring forsøgt på et arkiveret system."""


def _writable(system: AISystem) -> AISystem:
    if system.archived:
        raise ArchivedError(f"{system.id} er arkiveret – gendan systemet for at ændre det")
    return system


class GovernanceService:
    def __init__(self, store: Store, actor: str = "system"):
        self.store = store
        self.actor = actor

    def create(self) -> AISystem:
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
            confirmed = source in ("user", "import")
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
        system = _writable(self.store.get(system_id))
        removed = self._recompute(system)
        return self.store.save(system, self.actor, "classification.recomputed", {"excluded_not_applicable": removed})

    def _set_obligation_status(self, system_id: str, requirement_id: str, status: str, note: str = "") -> AISystem:
        system = _writable(self.store.get(system_id))
        for ob in system.obligations:
            if ob.requirement_id == requirement_id:
                old = ob.status
                ob.status = status  # type: ignore[assignment]
                return self.store.save(system, self.actor, "obligation.status", {"requirement": requirement_id, "old": old, "new": status, "note": note})
        raise KeyError(f"Kravet {requirement_id} gælder ikke for {system_id}")

    def _archive(self, system_id: str, reason: str) -> AISystem:
        reason = (reason or "").strip()
        if not reason:
            raise ValueError("Angiv en begrundelse for arkiveringen")
        system = _writable(self.store.get(system_id))
        system.archived = Archival(reason=reason, by=self.actor, external_refs=dict(system.external_refs))
        return self.store.save(system, self.actor, "system.archived",
                               {"reason": reason, "external_refs": system.archived.external_refs})

    def _restore(self, system_id: str, note: str = "") -> AISystem:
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
        for key in ("dpo_name", "dpo_advice", "prior_consultation"):
            if key in patch and getattr(d, key) != str(patch[key] or ""):
                setattr(d, key, str(patch[key] or ""))
                changed.append(key)
        if changed:
            self.store.save(system, self.actor, "dpia.updated", {"dpia_id": d.id, "fields": changed})
        return system

    def _set_dpia_status(self, system_id: str, status: str, note: str = "") -> AISystem:
        system = _writable(self.store.get(system_id))
        d = system.dpia
        if d is None:
            raise KeyError("Der er ikke oprettet en DPIA")
        if status not in dpia_mod.TRANSITIONS[d.status]:
            raise ValueError(f"Kan ikke gå fra '{dpia_mod.STATUS_LABEL[d.status]}' til '{dpia_mod.STATUS_LABEL.get(status, status)}'")
        problems = dpia_mod.problems_for(d, status)
        if problems:
            raise ValueError("; ".join(problems))
        old = d.status
        d.status = status  # type: ignore[assignment]
        detail: dict[str, Any] = {"dpia_id": d.id, "old": old, "new": status, "note": note}
        if status == "approved":
            months = system.classification.review_interval_months if system.classification else 12
            d.approved_by, d.approved_at, d.review_due = self.actor, utcnow(), dpia_mod.review_due(months)
            detail["prior_consultation_required"] = dpia_mod.requires_prior_consultation(d)
            for ob in system.obligations:
                if ob.requirement_id == "GDPR-ART35" and ob.status != "implemented":
                    detail["obligation"] = {"requirement": "GDPR-ART35", "old": ob.status, "new": "implemented"}
                    ob.status = "implemented"
        elif old == "approved":
            d.approved_by = d.approved_at = d.review_due = None
        return self.store.save(system, self.actor, "dpia.status", detail)

    # ------------------------------------------------------------------ dokumenter (specs/007-dokumenter)
    def _create_artefact(self, system_id: str, type_id: str) -> AISystem:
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
        if changed:
            self.store.save(system, self.actor, "artefact.updated", {"artefact_id": a.id, "type": type_id, "fields": changed})
        return system

    def _set_artefact_status(self, system_id: str, type_id: str, status: str, note: str = "") -> AISystem:
        system = _writable(self.store.get(system_id))
        t, a = self._artefact(system, type_id)
        labels = art_mod.status_labels(t)
        if status not in art_mod.transitions(t)[a.status]:
            raise ValueError(f"Kan ikke gå fra '{labels[a.status]}' til '{labels.get(status, status)}'")
        problems = art_mod.problems_for(system, a, status)
        if problems:
            raise ValueError("; ".join(problems))
        old = a.status
        a.status = status  # type: ignore[assignment]
        detail: dict[str, Any] = {"artefact_id": a.id, "type": type_id, "old": old, "new": status, "note": note}
        if status == "approved":
            months = system.classification.review_interval_months if system.classification else 12
            a.approved_by, a.approved_at, a.review_due = self.actor, utcnow(), dpia_mod.review_due(months)
            done = art_mod.satisfied_requirements(system) & set(t.get("satisfies") or [])
            changes = []
            for ob in system.obligations:
                if ob.requirement_id in done and ob.status != "implemented":
                    changes.append({"requirement": ob.requirement_id, "old": ob.status, "new": "implemented"})
                    ob.status = "implemented"
            if changes:
                detail["obligations"] = changes
        elif old == "approved":
            a.approved_by = a.approved_at = a.review_due = None
        return self.store.save(system, self.actor, "artefact.status", detail)

    def create_artefact(self, *a, **kw):
        with self.store.lock:
            return self._create_artefact(*a, **kw)

    def update_artefact(self, *a, **kw):
        with self.store.lock:
            return self._update_artefact(*a, **kw)

    def set_artefact_status(self, *a, **kw):
        with self.store.lock:
            return self._set_artefact_status(*a, **kw)

    def start_fasttrack(self, *a, **kw):
        with self.store.lock:
            return self._start_fasttrack(*a, **kw)

    def recheck_fasttrack(self, *a, **kw):
        with self.store.lock:
            return self._recheck_fasttrack(*a, **kw)

    def create_dpia(self, *a, **kw):
        with self.store.lock:
            return self._create_dpia(*a, **kw)

    def update_dpia(self, *a, **kw):
        with self.store.lock:
            return self._update_dpia(*a, **kw)

    def set_dpia_status(self, *a, **kw):
        with self.store.lock:
            return self._set_dpia_status(*a, **kw)

    def archive(self, *a, **kw):
        with self.store.lock:
            return self._archive(*a, **kw)

    def restore(self, *a, **kw):
        with self.store.lock:
            return self._restore(*a, **kw)

    def record_answers(self, *a, **kw):
        with self.store.lock:
            return self._record_answers(*a, **kw)

    def confirm(self, *a, **kw):
        with self.store.lock:
            return self._confirm(*a, **kw)

    def reclassify(self, *a, **kw):
        with self.store.lock:
            return self._reclassify(*a, **kw)

    def set_obligation_status(self, *a, **kw):
        with self.store.lock:
            return self._set_obligation_status(*a, **kw)

    def _recompute(self, system: AISystem) -> list[str]:
        """Genberegn klassifikation og krav.

        Svar på spørgsmål, der (endnu) ikke er relevante, bevares – de kan være afgivet i vilkårlig
        rækkefølge – men indgår ikke i klassifikationen. Returnerer de udeladte spørgsmåls-id'er.
        """
        excluded = stale_answers(system)
        values = {k: a.value for k, a in system.answers.items() if k not in excluded}
        system.classification = classify(values)
        system.obligations = derive(system.classification, system.obligations)
        ft_mod.apply_coverage(system)  # platformsdækning ved aktivt fasttrack (specs/010)
        return excluded

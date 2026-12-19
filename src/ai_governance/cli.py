"""Kommandolinje `aigov` (contracts/cli.md).

Hver underkommando er en funktion `cmd_<navn>(args, service)`, der kalder `GovernanceService` eller et
læsemodul – samme regler og revisionsspor som webfladen. `build_parser` definerer kommandoerne og deres argumenter.
"""
from __future__ import annotations

import argparse
import getpass
import json
import sys
from pathlib import Path

import yaml

from . import mapping
from .connectors.base import NotConfigured
from .connectors.registry import get_connector
from .report import render
from .service import GovernanceService
from .store import Store
from .sync import sync

TARGETS = list(mapping.TARGETS)


def _svc(args) -> GovernanceService:
    return GovernanceService(Store(args.db), actor=args.actor or getpass.getuser())


def _log_export(svc: GovernanceService, system_id: str | None, command: str, out: str | None, **detail) -> None:
    """Udtræk via kommandolinjen logges i revisionssporet som i webfladen (specs/028)."""
    svc.store.log(system_id, svc.actor, "data.exported", {"command": command, "file": out or "stdout", **detail})


def cmd_new(args) -> int:
    s = _svc(args).create()
    print(s.id)
    return 0


def cmd_intake(args) -> int:
    from .intake.cli_intake import run_intake
    svc = _svc(args)
    sid = args.id or svc.create().id
    print(f"AI-system: {sid}")
    run_intake(svc, sid, prefill=args.prefill)
    return 0


def cmd_agent(args) -> int:
    from .intake.agent import run_agent
    svc = _svc(args)
    sid = args.id or svc.create().id
    print(f"AI-system: {sid}")
    run_agent(svc, sid)
    return 0


def cmd_import(args) -> int:
    svc = _svc(args)
    data = yaml.safe_load(Path(args.file).read_text(encoding="utf-8"))
    answers = data.get("answers", data)
    sid = args.id or svc.create().id
    system, errors = svc.record_answers(sid, answers, source="import")
    for e in errors:
        print(f"✗ {e}", file=sys.stderr)
    c = system.classification
    print(f"{sid}: {system.name} – risikoklasse {c.facts.get('ai_act.risk_class') if c else '?'}, "
          f"niveau {c.governance_tier if c else '?'}, {len(system.obligations)} krav")
    return 1 if errors else 0


def cmd_list(args) -> int:
    rows = [s for s in _svc(args).store.list() if bool(s.archived) == args.archived]
    print(f"{'ID':<14} {'Navn':<36} {'Risiko':<13} {'Niv.':<4} {'Åbne krav':>9}")
    for s in rows:
        c = s.classification
        open_n = sum(1 for o in s.obligations if o.status in ("open", "in_progress"))
        print(f"{s.id:<14} {s.name[:36]:<36} {(c.facts.get('ai_act.risk_class') if c else '-'):<13} "
              f"{(c.governance_tier if c else '-')!s:<4} {open_n:>9}")
    return 0


def cmd_archive(args) -> int:
    s = _svc(args).archive(args.id, args.reason)
    print(f"{s.id} arkiveret: {args.reason}")
    if s.archived.external_refs:
        print("Bemærk: posterne i målsystemerne lukkes ikke automatisk: " +
              ", ".join(f"{k}={v}" for k, v in s.archived.external_refs.items()))
    return 0


def cmd_restore(args) -> int:
    s = _svc(args).restore(args.id, args.note or "")
    print(f"{s.id} gendannet")
    return 0


def cmd_show(args) -> int:
    s = _svc(args).store.get(args.id)
    print(json.dumps(s.model_dump(mode="json"), indent=2, ensure_ascii=False))
    return 0


def cmd_classify(args) -> int:
    s = _svc(args).reclassify(args.id)
    c = s.classification
    for r in c.rationale:
        print(f"{r.fact:<32} {str(r.value):<12} {r.reason} [{r.reference or ''}]")
    print(f"\nGovernance-niveau {c.governance_tier}, {len(s.obligations)} krav")
    for p in c.open_points:
        print(f"! {p}")
    return 0


def cmd_reassess(args) -> int:
    """Genberegn forældede vurderinger (specs/012 FR-2) – fx dagligt eller efter en ændring af vidensbasen."""
    done = _svc(args).reassess()
    for d in done:
        print(f"{d['id']} {d['name']}: " + " ".join(d["reasons"]))
    print(f"{len(done)} vurdering(er) genberegnet")
    return 0


def cmd_status(args) -> int:
    _svc(args).set_obligation_status(args.id, args.requirement, args.status, args.note or "", args.evidence or "")
    print(f"{args.requirement}: {args.status}")
    return 0


def cmd_plan(args) -> int:
    s = _svc(args).store.get(args.id)
    targets = [args.target] if args.target else TARGETS
    print(json.dumps({t: mapping.build_payload(s, t) for t in targets}, indent=2, ensure_ascii=False, default=str))
    return 0


def cmd_sync(args) -> int:
    svc = _svc(args)
    targets = TARGETS if args.target == "all" else [args.target]
    rc = 0
    for t in targets:
        try:
            r = sync(svc.store, args.id, t, apply=args.apply, actor=svc.actor)
        except NotConfigured as exc:
            print(f"{t}: ikke konfigureret – {exc}")
            rc = 1
            continue
        print(f"{t}: {r.action} {r.external_id or ''} {r.message}")
        if r.action == "dry_run":
            print(json.dumps(r.payload, indent=2, ensure_ascii=False, default=str))
        if r.action == "failed":
            rc = 1
    return rc


def cmd_export(args) -> int:
    svc = _svc(args)
    s = svc.store.get(args.id)
    out = Path(args.out)
    conn = get_connector(args.target)
    payload = mapping.build_payload(s, args.target)
    if hasattr(conn, "export_files"):
        files = conn.export_files(payload, out)
    else:
        from .connectors.base import write_json
        files = [out / f"{s.id}_{args.target}.json"]
        write_json(files[0], payload)
    for f in files:
        print(f)
    _log_export(svc, s.id, "export", str(out), target=args.target)
    return 0


def cmd_doc(args) -> int:
    from . import artefacts as art
    svc = _svc(args)
    s = svc.store.get(args.id)
    if not args.type:
        for d in art.overview(s):
            a = d["artefact"]
            print(f"{d['type']:<16} {d['short']:<22} {(a['id'] + ' ' + a['label']) if a else 'ikke oprettet'}"
                  + ("" if d["triggered"] else "  (udløses ikke længere)"))
        return 0
    if args.create:
        s = svc.create_artefact(args.id, args.type)
    if args.csv:
        header, values = art.row(s, args.type)
        text = art.to_csv(header, [values])
    else:
        text = art.render(s, args.type)
    _log_export(svc, s.id, "doc", args.out, document_type=args.type, format="csv" if args.csv else "markdown")
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
        print(args.out)
    else:
        print(text)
    return 0


def cmd_register(args) -> int:
    from .artefacts import export_all
    svc = _svc(args)
    text = export_all(svc.store.list(), args.type)
    _log_export(svc, None, "register", args.out, document_type=args.type)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(text, encoding="utf-8")
    print(args.out)
    return 0


def cmd_dpia(args) -> int:
    from .dpia import render as render_dpia, screening_for
    svc = _svc(args)
    s = svc.store.get(args.id)
    if args.create:
        s = svc.create_dpia(args.id)
    if not s.dpia:
        sc = screening_for(s)
        print(f"DPIA {'PÅKRÆVET' if sc['required'] else 'ikke påkrævet'} – kriterier: {', '.join(sc['met']) or 'ingen'}; "
              f"obligatorisk: {', '.join(sc['mandatory_basis']) or 'nej'}. Opret med --create.")
        return 0
    md = render_dpia(s)
    _log_export(svc, s.id, "dpia", args.out)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(md, encoding="utf-8")
        print(args.out)
    else:
        print(md)
    return 0


def cmd_report(args) -> int:
    svc = _svc(args)
    s = svc.store.get(args.id)
    md = render(s)
    _log_export(svc, s.id, "report", args.out)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(md, encoding="utf-8")
        print(args.out)
    else:
        print(md)
    return 0


def cmd_audit(args) -> int:
    store = _svc(args).store
    if args.head:   # specs/018 FR-7: gem outputtet uden for databasen og verificér senere med --anchor
        h = store.head()
        print(f"{h['seq']}:{h['hash']}")
        return 0
    if args.verify:
        try:
            ok, msg = store.verify_audit_chain(anchor=args.anchor)
        except ValueError as exc:
            print(exc)
            return 2
        print(msg)
        return 0 if ok else 2
    for e in store.events(args.id):
        print(f"{e['seq']:>5} {e['ts']} {e['actor']:<12} {e['system_id'] or '-':<14} {e['action']:<28} {e['payload'][:120]}")
    return 0


def cmd_serve(args) -> int:
    try:
        import uvicorn
        from .web.app import create_app
    except ImportError:
        print("Webfladen kræver: pip install 'ai-governance[web]'", file=sys.stderr)
        return 1
    print(f"AI Governance kører på http://{args.host}:{args.port}")
    from . import oplog
    oplog.configure()   # specs/028: JSON-driftslog til stderr; uvicorns egen adgangslog er slået fra
    uvicorn.run(create_app(args.db), host=args.host, port=args.port, log_level="warning", access_log=False)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="aigov", description="AI Governance – inventar, klassifikation og integration")
    p.add_argument("--db", help="Sti til governance-store (ellers AIGOV_DB eller data/ai_governance.db)")
    p.add_argument("--actor", help="Aktør i revisionssporet (ellers brugernavn)")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("new", help="Opret AI-system").set_defaults(fn=cmd_new)
    x = sub.add_parser("intake", help="Regelbaseret intake (uden LLM)")
    x.add_argument("id", nargs="?")
    x.add_argument("--prefill", action="store_true", help="Forsøg forudfyldning fra ServiceNow")
    x.set_defaults(fn=cmd_intake)
    x = sub.add_parser("agent", help="Claude-samtaleagent til intake")
    x.add_argument("id", nargs="?")
    x.set_defaults(fn=cmd_agent)
    x = sub.add_parser("import", help="Importér svar fra YAML")
    x.add_argument("file")
    x.add_argument("--id")
    x.set_defaults(fn=cmd_import)
    x = sub.add_parser("list", help="Inventaroversigt")
    x.add_argument("--archived", action="store_true", help="Vis arkiverede systemer i stedet")
    x.set_defaults(fn=cmd_list)
    x = sub.add_parser("archive", help="Arkivér (slet) AI-system – historikken bevares")
    x.add_argument("id")
    x.add_argument("--reason", required=True)
    x.set_defaults(fn=cmd_archive)
    x = sub.add_parser("restore", help="Gendan arkiveret AI-system")
    x.add_argument("id")
    x.add_argument("--note")
    x.set_defaults(fn=cmd_restore)
    for name, fn in (("show", cmd_show), ("classify", cmd_classify)):
        x = sub.add_parser(name)
        x.add_argument("id")
        x.set_defaults(fn=fn)
    sub.add_parser("reassess", help="Genberegn forældede vurderinger (datoer, vidensbase, godkendelser)").set_defaults(fn=cmd_reassess)
    x = sub.add_parser("status", help="Opdatér kravstatus")
    x.add_argument("id")
    x.add_argument("requirement")
    x.add_argument("status", choices=["open", "in_progress", "implemented", "not_applicable"])
    x.add_argument("--note", help="Begrundelse – påkrævet ved not_applicable")
    x.add_argument("--evidence", help="Hvor evidensen ligger (fx kontrol-id eller sagsnummer) – påkrævet ved implemented")
    x.set_defaults(fn=cmd_status)
    x = sub.add_parser("plan", help="Vis payloads til målsystemer")
    x.add_argument("id")
    x.add_argument("--target", choices=TARGETS)
    x.set_defaults(fn=cmd_plan)
    x = sub.add_parser("sync", help="Synkronisér (dry-run uden --apply)")
    x.add_argument("id")
    x.add_argument("--target", choices=TARGETS + ["all"], default="all")
    x.add_argument("--apply", action="store_true")
    x.set_defaults(fn=cmd_sync)
    x = sub.add_parser("export", help="Fil-eksport til målsystem")
    x.add_argument("id")
    x.add_argument("--target", choices=TARGETS, required=True)
    x.add_argument("--out", default="exports")
    x.set_defaults(fn=cmd_export)
    x = sub.add_parser("dpia", help="DPIA-screening, opret DPIA (--create) og eksportér")
    x.add_argument("id")
    x.add_argument("--create", action="store_true")
    x.add_argument("--out")
    x.set_defaults(fn=cmd_dpia)
    x = sub.add_parser("doc", help="Udløste dokumenter: oversigt, opret (--create) og eksportér (Markdown eller --csv)")
    x.add_argument("id")
    x.add_argument("type", nargs="?", help="fx scope, legal_basis, deployer_input, employee_info, annex_iv, conformity, gpai, misuse_safeguards, fria, ropa, dora_roi, dora_exit, customer_texts, sii_outsourcing, art6_4")
    x.add_argument("--create", action="store_true")
    x.add_argument("--csv", action="store_true", help="registerlinje som CSV (til Excel)")
    x.add_argument("--out")
    x.set_defaults(fn=cmd_doc)
    x = sub.add_parser("register", help="Samlet CSV for en registertype (fx ropa til art. 30-fortegnelsen i Excel)")
    x.add_argument("type")
    x.add_argument("--out", required=True)
    x.set_defaults(fn=cmd_register)
    x = sub.add_parser("report", help="Markdown-dossier")
    x.add_argument("id")
    x.add_argument("--out")
    x.set_defaults(fn=cmd_report)
    x = sub.add_parser("audit", help="Vis/verificér revisionsspor")
    x.add_argument("id", nargs="?")
    x.add_argument("--verify", action="store_true")
    x.add_argument("--anchor", help="SEQ:HASH fra et tidligere 'audit --head' – opdager en omskrevet kæde")
    x.add_argument("--head", action="store_true", help="Udskriv seneste hændelse som SEQ:HASH til forankring")
    x.set_defaults(fn=cmd_audit)
    x = sub.add_parser("serve", help="Start webbrugerfladen")
    x.add_argument("--host", default="127.0.0.1")
    x.add_argument("--port", type=int, default=8000)
    x.set_defaults(fn=cmd_serve)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.fn(args)
    except (KeyError, ValueError) as exc:
        print(f"Fejl: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

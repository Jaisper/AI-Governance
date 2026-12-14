#!/usr/bin/env python3
"""Byg browser-demoen til GitHub Pages (specs/004-pages-demo).

    python scripts/build_pages.py --out _site                       # Pyodide hentes fra jsDelivr ved build
    python scripts/build_pages.py --pyodide /sti/til/pyodide --out _site   # lokal Pyodide-distribution

Resultatet er et rent statisk site: frontend, app.zip (Python-kode, vidensbase, eksempler) og en
minimal Pyodide-distribution (kerne + de pakker, løsningen bruger). Ingen CDN ved runtime.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "src" / "ai_governance" / "web" / "static"
_spec = importlib.util.spec_from_file_location("aigov_assets", STATIC.parent / "assets.py")
_assets = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_assets)
PYODIDE_VERSION = "0.27.7"
DEFAULT_PYODIDE = f"https://cdn.jsdelivr.net/pyodide/v{PYODIDE_VERSION}/full/"
CORE = ["pyodide.js", "pyodide.mjs", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]
PACKAGES = ["pydantic", "pyyaml", "sqlite3"]


def fetch(source: str, name: str) -> bytes:
    if re.match(r"https?://", source):
        with urllib.request.urlopen(source.rstrip("/") + "/" + name, timeout=120) as r:
            return r.read()
    return (Path(source) / name).read_bytes()


def norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def resolve(lock: dict, wanted: list[str]) -> list[dict]:
    pkgs = {norm(k): v for k, v in lock["packages"].items()}
    out, todo = {}, [norm(w) for w in wanted]
    while todo:
        n = todo.pop()
        if n in out:
            continue
        if n not in pkgs:
            raise SystemExit(f"Pakken {n} findes ikke i pyodide-lock.json")
        out[n] = pkgs[n]
        todo += [norm(d) for d in pkgs[n].get("depends", [])]
    return list(out.values())


def build_app_zip(dest: Path) -> None:
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted((ROOT / "src" / "ai_governance").rglob("*.py")):
            z.write(p, p.relative_to(ROOT).as_posix())
        for folder, pattern in (("knowledge", "**/*.yaml"), ("examples", "*.yaml")):
            for p in sorted((ROOT / folder).glob(pattern)):
                z.write(p, p.relative_to(ROOT).as_posix())
        for folder in ("guide", "teknisk"):          # brugervejledning + teknisk dokumentation (specs/017)
            for p in sorted((ROOT / "docs" / folder).glob("*.md")):
                z.write(p, p.relative_to(ROOT).as_posix())
        z.write(ROOT / "config" / "settings.example.yaml", "config/settings.example.yaml")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pyodide", default=DEFAULT_PYODIDE, help="Mappe eller URL med Pyodide-distributionen")
    ap.add_argument("--out", default="_site")
    args = ap.parse_args()

    out = Path(args.out)
    if out.exists():
        shutil.rmtree(out)
    (out / "pyodide").mkdir(parents=True)

    shutil.copytree(STATIC, out / "static")
    index = (STATIC / "index.html").read_text(encoding="utf-8")
    module = '<script type="module" src="static/app.js"></script>'
    assert module in index, "index.html har ændret struktur"
    index = index.replace(module, '<script src="pyodide/pyodide.js"></script>\n  <script src="static/demo.js"></script>\n  ' + module)
    index = index.replace("<head>", '<head>\n  <meta name="robots" content="noindex">', 1)
    version = _assets.asset_version(STATIC)
    index = _assets.versioned(index, version)  # ny app.js/app.css hentes altid efter deploy
    for name, source in _assets.versioned_modules(STATIC, version).items():   # også imports mellem ES-moduler
        (out / "static" / name).write_text(source, encoding="utf-8")
    (out / "index.html").write_text(index, encoding="utf-8")
    (out / ".nojekyll").write_text("")

    build_app_zip(out / "app.zip")

    for name in CORE:
        (out / "pyodide" / name).write_bytes(fetch(args.pyodide, name))
    lock = json.loads((out / "pyodide" / "pyodide-lock.json").read_text(encoding="utf-8"))
    for pkg in resolve(lock, PACKAGES):
        data = fetch(args.pyodide, pkg["file_name"])
        if pkg.get("sha256") and hashlib.sha256(data).hexdigest() != pkg["sha256"]:
            raise SystemExit(f"Checksum passer ikke for {pkg['file_name']}")
        (out / "pyodide" / pkg["file_name"]).write_bytes(data)

    size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
    print(f"Demo bygget i {out}/ ({size / 1e6:.1f} MB, Pyodide {lock['info']['version']})")


if __name__ == "__main__":
    main()

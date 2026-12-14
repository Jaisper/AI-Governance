"""Cache-busting af frontend-filer: `static/app.js` → `static/app.js?v=<hash af indholdet>`.

Uden dette kan en browser kombinere en ny index.html med en gammel app.js fra cachen (GitHub Pages cacher i 10 min).
Webfladen er ES-moduler (specs/019 FR-4), så også importerne mellem modulerne får versionen – ellers kunne en ny
app.js hente et gammelt modul fra cachen. Kun standardbiblioteket – bruges både af FastAPI-appen og af
scripts/build_pages.py.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

_REF = re.compile(r'((?:src|href)=")(static/[\w./-]+\.(?:js|css))(")')
_IMPORT = re.compile(r'((?:\bfrom|^import)\s*")(\.{1,2}/[\w./-]+\.js)(")', re.MULTILINE)


def asset_version(static: Path) -> str:
    """Hash af alle frontend-filer – skifter, når én af dem ændres."""
    h = hashlib.sha256()
    for p in sorted(static.rglob("*")):
        if p.is_file() and p.suffix in (".js", ".css", ".html"):
            h.update(p.name.encode())
            h.update(p.read_bytes())
    return h.hexdigest()[:10]


def versioned(index_html: str, version: str) -> str:
    """Tilføj versionen til `static/...`-referencer i index.html."""
    return _REF.sub(lambda m: f"{m.group(1)}{m.group(2)}?v={version}{m.group(3)}", index_html)


def versioned_js(source: str, version: str) -> str:
    """Tilføj versionen til relative imports i et ES-modul: `from "./core.js"` → `from "./core.js?v=<version>"`."""
    return _IMPORT.sub(lambda m: f"{m.group(1)}{m.group(2)}?v={version}{m.group(3)}", source)


def versioned_modules(static: Path, version: str) -> dict[str, str]:
    """Alle JS-filer under `static` med versionerede imports, nøglet på stien relativt til `static`."""
    return {p.relative_to(static).as_posix(): versioned_js(p.read_text(encoding="utf-8"), version)
            for p in sorted(static.rglob("*.js"))}

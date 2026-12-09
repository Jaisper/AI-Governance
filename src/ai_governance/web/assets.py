"""Cache-busting af frontend-filer: `static/app.js` → `static/app.js?v=<hash af indholdet>`.

Uden dette kan en browser kombinere en ny index.html med en gammel app.js fra cachen (GitHub Pages cacher i 10 min).
Kun standardbiblioteket – bruges både af FastAPI-appen og af scripts/build_pages.py.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

_REF = re.compile(r'((?:src|href)=")(static/[\w./-]+\.(?:js|css))(")')


def asset_version(static: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(static.rglob("*")):
        if p.is_file() and p.suffix in (".js", ".css", ".html"):
            h.update(p.name.encode())
            h.update(p.read_bytes())
    return h.hexdigest()[:10]


def versioned(index_html: str, version: str) -> str:
    return _REF.sub(lambda m: f"{m.group(1)}{m.group(2)}?v={version}{m.group(3)}", index_html)

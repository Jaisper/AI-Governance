"""Brugervejledningen (specs/008-brugervejledning): indlæsning, søgning og AI-svar.

Vejledningen ligger som markdown i `docs/guide/NN-<id>.md`. Den tekniske dokumentation (`docs/teknisk/`, specs/017)
indlæses og søges på samme måde, men uden AI-svar. Søgningen er deterministisk og virker uden netværk
(også i browser-demoen). `GuideAssistant` lader Claude svare på spørgsmål med vejledningen som eneste grundlag.
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any

from . import config

GUIDE_DIR = config.ROOT / "docs" / "guide"
TECH_DIR = config.ROOT / "docs" / "teknisk"   # teknisk dokumentation (specs/017)
_FILE = re.compile(r"^(\d+)-([a-z0-9-]+)\.md$")

_STOP = set("""
af alle andre at blive bliver bor da de dem den denne der deres det dette dig din dine du efter eller en end er et
for fra fik får gør har hun hvad hvem hvilke hvilken hvis hvor hvordan hvornår hvorfor i ikke ind jeg jer kan kun
man med mig min mine mit må ned noget nogle når og om op os over på sig sin skal som så til ud under ved vi vil
være vores være the a an of to is in how what when why
""".split())
_SUFFIXES = ("eringer", "ering", "erne", "eret", "ende", "ede", "ene", "ing", "er", "en", "et", "e", "s", "r")


def slug(text: str) -> str:
    """Anker-id for en overskrift (æøå skrives som ae/oe/aa) – samme regel som `slugify` i webfladen."""
    t = unicodedata.normalize("NFKD", text.lower().replace("æ", "ae").replace("ø", "oe").replace("å", "aa"))
    return re.sub(r"[^a-z0-9]+", "-", t.encode("ascii", "ignore").decode()).strip("-")


def _stem(word: str) -> str:
    for suf in _SUFFIXES:
        if len(word) - len(suf) >= 4 and word.endswith(suf):
            return word[: -len(suf)]
    return word


def tokens(text: str) -> list[str]:
    """Søgeord fra en tekst: små bogstaver, uden accenter (men med æøå), og henvisninger som "35(3)" bevaret."""
    low = "".join(c for c in unicodedata.normalize("NFKD", text.lower().replace("å", "\0")) if not unicodedata.combining(c))
    low = low.replace("\0", "å")
    words = re.findall(r"[a-zæøå0-9]+(?:\([0-9a-z]+\))?", low)
    out = []
    for w in words:
        w = re.sub(r"\W", "", w)
        if len(w) < 2 or w in _STOP:
            continue
        out.append(_stem(w))
    return out


def _plain(md: str) -> str:
    """Markdown → læsbar tekst til uddrag."""
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", md)
    t = re.sub(r"(?m)^\s*(?:[-*]|\d+\.)\s+", "", t)
    t = re.sub(r"[*`]", "", t)
    t = re.sub(r"[#>|]", " ", t)
    t = re.sub(r"-{3,}", " ", t)
    return re.sub(r"\s+", " ", t).strip()


@lru_cache(maxsize=1)
def _load(folder: str) -> tuple[dict[str, Any], ...]:
    out = []
    for p in sorted(Path(folder).glob("*.md")):
        m = _FILE.match(p.name)
        if not m:
            continue
        text = p.read_text(encoding="utf-8").strip()
        first, _, body = text.partition("\n")
        if not first.startswith("# "):
            raise ValueError(f"{p.name}: første linje skal være '# Titel'")
        subs = []
        for block in re.split(r"(?m)^## ", body)[1:]:
            head, _, sub_body = block.partition("\n")
            subs.append({"id": slug(head), "title": head.strip(), "markdown": sub_body.strip()})
        out.append({"id": m.group(2), "order": int(m.group(1)), "title": re.sub(r"^\d+\s+–\s+", "", first[2:].strip()),
                    "markdown": body.strip(), "subsections": subs, "file": p.name})
    return tuple(out)


def sections(folder: Path | None = None) -> list[dict[str, Any]]:
    """Kapitlerne i en dokumentationsmappe (brugervejledningen som standard)."""
    return list(_load(str(folder or GUIDE_DIR)))


def section(section_id: str) -> dict[str, Any] | None:
    """Ét kapitel i brugervejledningen (eller None)."""
    return next((s for s in sections() if s["id"] == section_id), None)


def full_text() -> str:
    """Hele vejledningen med afsnits-id'er – grundlaget for AI-svar."""
    return "\n\n".join(f'<section id="{s["id"]}">\n# {s["title"]}\n\n{s["markdown"]}\n</section>' for s in sections())


def _chunks(folder: Path | None = None) -> list[dict[str, Any]]:
    out = []
    for s in sections(folder):
        intro = re.split(r"(?m)^## ", s["markdown"])[0]
        out.append({"section": s["id"], "sub": None, "title": s["title"], "section_title": s["title"], "text": intro})
        for sub in s["subsections"]:
            out.append({"section": s["id"], "sub": sub["id"], "title": sub["title"], "section_title": s["title"],
                        "text": sub["markdown"]})
    return out


def _match(term: str, toks: list[str]) -> int:
    """Antal forekomster; lange termer matcher også inde i sammensatte ord (fx 'fortegnelse' i 'behandlingsfortegnelse')."""
    if len(term) >= 5:
        return sum(1 for t in toks if term in t or (len(t) >= 6 and t in term))
    return sum(1 for t in toks if t == term)


def _snippet(text: str, terms: list[str], width: int = 200) -> str:
    plain = _plain(text)
    low = plain.lower()
    pos = min((i for i in (low.find(t) for t in terms) if i >= 0), default=0)
    start = max(0, pos - width // 3)
    if start:
        start = low.rfind(" ", 0, start) + 1
    snip = plain[start:start + width]
    if start + width < len(plain):
        snip = snip[: snip.rfind(" ")] + " …"
    return ("… " if start else "") + snip


def search(query: str, limit: int = 6, folder: Path | None = None) -> list[dict[str, Any]]:
    """Søg i vejledningen eller den tekniske dokumentation (`folder`). Rangering efter forekomst af søgeordene;
    deterministisk og uden AI.
    """
    terms = list(dict.fromkeys(tokens(query)))
    if not terms:
        return []
    chunks = _chunks(folder)
    for c in chunks:
        c["_body"] = tokens(c["text"])
        c["_title"] = tokens(c["title"] + " " + c["section_title"])
    n = len(chunks)
    section_toks: dict[str, list[str]] = {}
    for c in chunks:
        section_toks.setdefault(c["section"], []).extend(c["_body"] + c["_title"])
    idf = {}
    for t in terms:
        df = sum(1 for d in chunks if _match(t, d["_body"]) or _match(t, d["_title"]))
        if df:
            idf[t] = math.log(1 + n / df)
    hits = []
    for c in chunks:
        score = 0.0
        found = 0.0
        for t, w in idf.items():
            tf = _match(t, c["_body"])
            tt = _match(t, c["_title"])
            if tf or tt:
                found += 1
                score += w * (1 + math.log(1 + tf)) + 2.5 * w * min(tt, 1)
            elif _match(t, section_toks[c["section"]]):  # ordet står andetsteds i samme afsnit
                found += 0.5
                score += 0.5 * w
        if score:
            score *= found / len(terms)  # flere af ordene → højere
            hits.append({"section": c["section"], "sub": c["sub"], "title": c["title"],
                         "section_title": c["section_title"], "snippet": _snippet(c["text"], terms),
                         "score": round(score, 3)})
    hits.sort(key=lambda h: -h["score"])
    return hits[:limit]


# ---------------------------------------------------------------------- AI-svar
INSTRUCTIONS = """Du er hjælpefunktionen "Spørg vejledningen" i AI Governance · AI Control Tower, et værktøj til
AI-governance i et dansk pensionsselskab (EU AI Act, DORA, GDPR, Solvens II m.m.).

Besvar brugerens spørgsmål ud fra brugervejledningen nedenfor – og kun den.
- Svar på dansk, kort og konkret (typisk 2-6 sætninger eller en kort punktliste). Brug knappernes navne, som de står i vejledningen.
- Står svaret ikke i vejledningen, så sig det tydeligt, og henvis til det nærmeste relevante afsnit eller til
  governance-teamet/Compliance. Gæt ikke, og giv ikke juridisk rådgivning ud over vejledningen.
- Du træffer ingen regulatorisk afgørelse om et konkret system – den laves af løsningens regler i Vurderingen.
- `sources` skal være id'erne (fra <section id="…">) på de afsnit, svaret bygger på, mest relevante først.
"""

ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string", "description": "Svaret på dansk (markdown tilladt: **fed**, punktlister)."},
        "sources": {"type": "array", "items": {"type": "string"}},
        "in_guide": {"type": "boolean", "description": "false hvis vejledningen ikke besvarer spørgsmålet."},
    },
    "required": ["answer", "sources", "in_guide"],
    "additionalProperties": False,
}


class GuideAssistant:
    """Claude-svar med vejledningen som eneste grundlag. Ingen systemdata sendes med."""

    def __init__(self, client: Any = None):
        from .intake.agent import make_client
        cfg = config.section("guide")
        self.model = cfg.get("model") or config.section("agent").get("model", "claude-opus-5-5")
        self.effort = cfg.get("effort", "low")  # korte opslagssvar
        self.client = client or make_client()

    def system(self) -> list[dict[str, Any]]:
        # Stabil præfiks → prompt caching af hele vejledningen
        """Systemprompten: faste instruktioner og hele vejledningen. Præfikset er stabilt, så det kan caches (prompt caching)."""
        return [{"type": "text", "text": INSTRUCTIONS},
                {"type": "text", "text": "<brugervejledning>\n" + full_text() + "\n</brugervejledning>",
                 "cache_control": {"type": "ephemeral"}}]

    def __call__(self, question: str) -> dict[str, Any]:
        import anthropic
        try:
            response = self.client.beta.messages.create(
                model=self.model,
                max_tokens=4000,
                system=self.system(),
                messages=[{"role": "user", "content": question}],
                thinking={"type": "adaptive"},
                output_config={"effort": self.effort, "format": {"type": "json_schema", "schema": ANSWER_SCHEMA}},
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        except anthropic.RateLimitError:
            return {"available": False, "reason": "Claude API er midlertidigt overbelastet – prøv igen om lidt."}
        except anthropic.APIStatusError as exc:
            return {"available": False, "reason": f"Claude API-fejl ({exc.status_code})."}
        except anthropic.APIConnectionError:
            return {"available": False, "reason": "Kan ikke forbinde til Claude API."}
        if response.stop_reason == "refusal":
            return {"available": False, "reason": "Spørgsmålet kan ikke besvares af AI – brug søgeresultaterne."}
        text = "".join(b.text for b in response.content if b.type == "text").strip()
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            data = {"answer": text, "sources": [], "in_guide": True}
        known = {s["id"] for s in sections()}
        return {"available": True, "answer": str(data.get("answer", "")).strip(),
                "sources": [s for s in data.get("sources", []) if s in known],
                "in_guide": bool(data.get("in_guide", True))}


def default_answerer() -> Any:
    """Opretter Claude-klienten først ved første spørgsmål; rejser AgentUnavailable uden API-adgang."""
    state: dict[str, Any] = {}

    def answer(question: str) -> dict[str, Any]:
        """Svar på et spørgsmål om vejledningen med Claude (kræver API-adgang). Assistenten oprettes ved første kald."""
        if "a" not in state:
            state["a"] = GuideAssistant()
        return state["a"](question)
    return answer

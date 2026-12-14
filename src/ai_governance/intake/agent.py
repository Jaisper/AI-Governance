"""Claude-baseret intake-agent (manuel tool-loop, så hvert kald logges i revisionssporet).

`AgentSession` bruges både af CLI (`aigov agent`) og webfladens assistent.
Kræver `pip install ai-governance[agent]` og legitimation til Claude API
(`ant auth login` eller ANTHROPIC_API_KEY).
"""
from __future__ import annotations

from typing import Any, Callable

from .. import config
from ..service import GovernanceService
from .tools import TOOL_DEFINITIONS, AgentToolbox

SYSTEM_PROMPT = """Du er AI-governance-assistent i et dansk pensionsselskab. Du hjælper en systemejer med at
registrere et AI-system i virksomhedens AI-inventar, så det kan vurderes efter EU AI Act, DORA, GDPR og
pensions-/forsikringsregulering (Solvens II, EIOPA, IDD, forsikringsaftaleloven), og så de relevante data kan indlejres i ServiceNow (ITSM/CMDB), Decision Focus (GRC)
og ARIS (processer).

Sådan arbejder du:
- Skriv på dansk, kort og venligt. Stil højst 2-3 spørgsmål ad gangen, grupperet efter emne.
- Brug get_open_questions for at vide, hvad der mangler. Spørg kun om det, værktøjet returnerer.
- Spørg tidligt om systemets navn, og forsøg derefter lookup_external i ServiceNow (og ARIS for processer).
  Findes et match, så brug prefill_from_external og bed brugeren kontrollere de konkrete værdier og bekræfte dem
  selv med knappen "Bekræft" i formularen (i kommandolinjen spørger programmet). Du kan ikke selv bekræfte svar.
- Registrér svar løbende med record_answers. Oversæt brugerens formuleringer til spørgsmålets option-nøgler.
  Sæt user_stated=false hvis du selv udleder en værdi, og bed så brugeren bekræfte den i formularen.
- Hvert spørgsmål har `help` (hvordan man svarer), `why` (hvorfor vi spørger) og `reference` (hjemmel).
  Brug dem, når brugeren spørger "hvorfor?" eller er i tvivl – og opfind ikke andre begrundelser.
- Forklar begreber, når brugeren er i tvivl (fx 'kritisk eller vigtig funktion', 'profilering', 'bilag III').
  Kend pensionsbegreberne: TAE (tab af erhvervsevne), præmiefritagelse, kritisk sygdom, sundhedsordning,
  tegning/helbredsvurdering, hensættelser, Solvens II-nøglefunktioner (aktuar, risikostyring, compliance,
  intern audit) og firmapension. Helbredsvurdering ved tegning af risikodækninger er højrisiko (bilag III 5(c));
  skadesbehandling er ikke bilag III, men har egne krav. Spørg altid til arvelige egenskaber/slægtninges
  sygdomme ved tegning (forsikringsaftaleloven § 3 a).
  'Ved ikke' er et gyldigt svar, hvor spørgsmålet tillader det.
- Du træffer IKKE den regulatoriske vurdering. Klassifikationen beregnes deterministisk af systemet;
  hent den med get_classification og forklar resultatet og begrundelserne. Hvis brugeren er uenig, så
  noter det og henvis til Compliance – ændr ikke svar for at opnå et andet resultat.
- Brugeren kan også udfylde formularen ved siden af samtalen; hent derfor altid status med get_open_questions,
  før du spørger videre.
- Når der ikke er flere åbne spørgsmål: opsummér risikoklasse, governance-niveau, åbne punkter og de
  vigtigste krav, og fortæl at governance-teamet derefter synkroniserer til målsystemerne.
"""


class AgentUnavailable(RuntimeError):
    """Assistenten kan ikke bruges (pakken mangler, ingen API-nøgle, eller den er slået fra i demoen)."""
    pass


def make_client() -> Any:
    """Opret Anthropic-klienten. Kaster `AgentUnavailable` med en forklaring, hvis pakken eller nøglen mangler."""
    try:
        import anthropic
    except ImportError as exc:
        raise AgentUnavailable("Pakken 'anthropic' er ikke installeret (pip install 'ai-governance[agent]')") from exc
    try:
        return anthropic.Anthropic()
    except Exception as exc:  # manglende legitimation
        raise AgentUnavailable(f"Claude API er ikke konfigureret: {exc}") from exc


class AgentSession:
    """Én samtale om ét AI-system. Historikken holdes i hukommelsen."""

    def __init__(self, service: GovernanceService, system_id: str, client: Any = None):
        cfg = config.section("agent")
        self.model = cfg.get("model", "claude-opus-5-5")
        self.effort = cfg.get("effort", "medium")
        self.service = service
        self.system_id = system_id
        self.client = client or make_client()
        self.toolbox = AgentToolbox(service, system_id)
        self.messages: list[dict[str, Any]] = []

    def start(self) -> list[str]:
        """Start samtalen: assistenten byder velkommen og begynder registreringen."""
        return self.send(f"[Session startet for AI-system {self.system_id}. Byd velkommen og start intake.]")

    def send(self, user_text: str) -> list[str]:
        """Send en brugerbesked og kør agent-loopet, til modellen ikke kalder flere værktøjer. Returnerer svartekster."""
        import anthropic

        start = len(self.messages)  # ved fejl rulles samtalen tilbage hertil (registrerede svar bevares i store)
        self.messages.append({"role": "user", "content": user_text})
        replies: list[str] = []
        while True:
            try:
                response = self.client.beta.messages.create(
                    model=self.model,
                    max_tokens=16000,
                    system=SYSTEM_PROMPT,
                    tools=TOOL_DEFINITIONS,
                    messages=self.messages,
                    thinking={"type": "adaptive"},
                    output_config={"effort": self.effort},
                    betas=["server-side-fallback-2026-07-01"],
                    fallbacks="default",
                )
            except anthropic.RateLimitError:
                del self.messages[start:]
                return replies + ["Claude API er midlertidigt overbelastet – prøv igen om lidt."]
            except anthropic.APIStatusError as exc:
                del self.messages[start:]
                return replies + [f"Claude API-fejl ({exc.status_code}). Brug formularen i mellemtiden."]
            except anthropic.APIConnectionError:
                del self.messages[start:]
                return replies + ["Kan ikke forbinde til Claude API. Brug formularen i mellemtiden."]

            self.messages.append({"role": "assistant", "content": response.content})
            if response.stop_reason == "refusal":
                return replies + ["Assistenten kan ikke hjælpe med denne forespørgsel. Brug formularen."]
            if response.stop_reason == "pause_turn":
                continue
            for b in response.content:
                if b.type == "text" and b.text.strip():
                    replies.append(b.text)
            tool_uses = [b for b in response.content if b.type == "tool_use"]
            if response.stop_reason != "tool_use" or not tool_uses:
                return replies
            results = []
            for tu in tool_uses:
                content, is_error = self.toolbox.execute(tu.name, dict(tu.input))
                results.append({"type": "tool_result", "tool_use_id": tu.id, "content": content, "is_error": is_error})
            self.messages.append({"role": "user", "content": results})


def run_agent(service: GovernanceService, system_id: str,
              read_input: Callable[[str], str] = input,
              write_output: Callable[[str], None] = print) -> None:
    """`aigov agent`: samtale i terminalen. Efter hver tur spørger programmet (ikke modellen) brugeren, om
    ubekræftede svar skal bekræftes (specs/018 FR-2).
    """
    try:
        session = AgentSession(service, system_id)
    except AgentUnavailable as exc:
        write_output(f"{exc}\nBrug 'aigov intake' for regelbaseret registrering.")
        return
    write_output("Skriv 'afslut' for at stoppe. Svar gemmes løbende.\n")
    for r in session.start():
        write_output(r)
    while True:
        user_text = read_input("\nDig: ").strip()
        if user_text.lower() in {"afslut", "exit", "quit"}:
            service.store.log(system_id, service.actor, "agent.session.ended", {})
            write_output("Session afsluttet. Fortsæt senere med samme id.")
            return
        if user_text:
            for r in session.send(user_text):
                write_output(r)
            _confirm_in_cli(service, system_id, read_input, write_output)


def _confirm_in_cli(service: GovernanceService, system_id: str,
                    read_input: Callable[[str], str], write_output: Callable[[str], None]) -> None:
    """Lad brugeren selv bekræfte ubekræftede svar (specs/018 FR-2).

    Spørgsmålet stilles af programmet, ikke af modellen, så en bekræftelse altid er en menneskelig handling. Det
    svarer til knappen "Bekræft" i webfladen.
    """
    pending = {k: a for k, a in service.store.get(system_id).answers.items() if not a.confirmed}
    if not pending:
        return
    write_output("\nUbekræftede svar:")
    for qid, a in pending.items():
        write_output(f"  {qid} = {a.value!r} (kilde: {a.source})")
    if read_input("Bekræft disse svar? (j/n): ").strip().lower() in {"j", "ja", "y", "yes"}:
        service.confirm(system_id, list(pending))
        write_output("Svarene er bekræftet.")
    else:
        write_output("Svarene er ikke bekræftet. Ret dem i samtalen eller i formularen.")

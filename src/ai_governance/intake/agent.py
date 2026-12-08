"""Claude-baseret intake-agent (manuel tool-loop, så hvert kald logges i revisionssporet).

Kræver `pip install ai-governance[agent]` og legitimation til Claude API
(`ant auth login` eller ANTHROPIC_API_KEY).
"""
from __future__ import annotations

from typing import Any, Callable

from .. import config
from ..service import GovernanceService
from .tools import TOOL_DEFINITIONS, AgentToolbox

SYSTEM_PROMPT = """Du er AI-governance-assistent i en dansk finansiel virksomhed. Du hjælper en systemejer med at
registrere et AI-system i virksomhedens AI-inventar, så det kan vurderes efter EU AI Act, DORA, GDPR og
finansiel sektorregulering, og så de relevante data kan indlejres i ServiceNow (ITSM/CMDB), Decision Focus (GRC)
og ARIS (processer).

Sådan arbejder du:
- Skriv på dansk, kort og venligt. Stil højst 2-3 spørgsmål ad gangen, grupperet efter emne.
- Brug get_open_questions for at vide, hvad der mangler. Spørg kun om det, værktøjet returnerer.
- Spørg tidligt om systemets navn, og forsøg derefter lookup_external i ServiceNow (og ARIS for processer).
  Findes et match, så brug prefill_from_external og bed brugeren bekræfte eller rette de konkrete værdier,
  før du kalder confirm_answers.
- Registrér svar løbende med record_answers. Oversæt brugerens formuleringer til spørgsmålets option-nøgler.
  Sæt user_stated=false hvis du selv udleder en værdi, og bed så brugeren bekræfte den.
- Forklar begreber, når brugeren er i tvivl (fx 'kritisk eller vigtig funktion', 'profilering', 'bilag III').
  'Ved ikke' er et gyldigt svar, hvor spørgsmålet tillader det.
- Du træffer IKKE den regulatoriske vurdering. Klassifikationen beregnes deterministisk af systemet;
  hent den med get_classification og forklar resultatet og begrundelserne. Hvis brugeren er uenig, så
  noter det og henvis til Compliance – ændr ikke svar for at opnå et andet resultat.
- Når der ikke er flere åbne spørgsmål: opsummér risikoklasse, governance-niveau, åbne punkter og de
  vigtigste krav, og fortæl at governance-teamet derefter synkroniserer til målsystemerne.
"""


def _make_client():
    try:
        import anthropic
    except ImportError as exc:  # pragma: no cover
        raise SystemExit("Pakken 'anthropic' mangler: pip install 'ai-governance[agent]'") from exc
    return anthropic.Anthropic()


def run_agent(service: GovernanceService, system_id: str,
              read_input: Callable[[str], str] = input,
              write_output: Callable[[str], None] = print,
              client: Any = None) -> None:
    import anthropic

    cfg = config.section("agent")
    model = cfg.get("model", "claude-opus-5-5")
    effort = cfg.get("effort", "medium")
    client = client or _make_client()
    toolbox = AgentToolbox(service, system_id)
    messages: list[dict[str, Any]] = [{
        "role": "user",
        "content": f"[Session startet for AI-system {system_id}. Byd velkommen og start intake.]",
    }]
    write_output("Skriv 'afslut' for at stoppe. Svar gemmes løbende.\n")

    while True:
        # Agent-loop: kør indtil modellen ikke længere kalder værktøjer
        while True:
            try:
                response = client.beta.messages.create(
                    model=model,
                    max_tokens=16000,
                    system=SYSTEM_PROMPT,
                    tools=TOOL_DEFINITIONS,
                    messages=messages,
                    thinking={"type": "adaptive"},
                    output_config={"effort": effort},
                    betas=["server-side-fallback-2026-07-01"],
                    fallbacks="default",
                )
            except anthropic.RateLimitError:
                write_output("[Claude API: rate limit – prøv igen om lidt]")
                return
            except anthropic.APIStatusError as exc:
                write_output(f"[Claude API-fejl {exc.status_code}: {exc.message}]")
                return
            except anthropic.APIConnectionError:
                write_output("[Kan ikke forbinde til Claude API – brug 'aigov intake' i stedet]")
                return

            messages.append({"role": "assistant", "content": response.content})
            if response.stop_reason == "refusal":
                write_output("[Forespørgslen blev afvist af modellen – fortsæt med 'aigov intake']")
                return
            if response.stop_reason == "pause_turn":
                continue
            tool_uses = [b for b in response.content if b.type == "tool_use"]
            for b in response.content:
                if b.type == "text" and b.text.strip():
                    write_output(b.text)
            if response.stop_reason != "tool_use" or not tool_uses:
                break
            results = []
            for tu in tool_uses:
                content, is_error = toolbox.execute(tu.name, dict(tu.input))
                results.append({"type": "tool_result", "tool_use_id": tu.id, "content": content, "is_error": is_error})
            messages.append({"role": "user", "content": results})

        user_text = read_input("\nDig: ").strip()
        if user_text.lower() in {"afslut", "exit", "quit"}:
            service.store.log(system_id, service.actor, "agent.session.ended", {})
            write_output("Session afsluttet. Fortsæt senere med samme id.")
            return
        messages.append({"role": "user", "content": user_text})

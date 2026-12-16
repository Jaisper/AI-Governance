# Roller og ansvar

| Rolle | Opgaver i løsningen |
|---|---|
| **Systemejer / forretning** | Registrerer systemet, afklarer åbne punkter, udarbejder dokumenter, opdaterer ved ændringer |
| **Compliance** | Gennemgår FRIA og øvrige dokumenter, vedligeholder krav og regler i vidensbasen |
| **Legal / Compliance** | Træffer beslutningen om art. 6(3)-undtagelsen (godkender eller afviser art. 6(4)-vurderingen), bekræfter eller afviser overgangsreglen (art. 111(2)), vurderer punkter markeret *Afventer juridisk vurdering* og krav markeret *Ikke verificeret*. Gennemgår afklaringen *Er det et AI-system?* og grundlagsnotatet sammen med DPO'en |
| **Den dataansvarlige** (ledelsen eller den, ledelsen har udpeget) | Træffer DPIA-beslutningen under lovens tærskel, vurderer om restrisikoen er høj (art. 36), og godkender DPIA'en |
| **DPO** | **Rådgiver** om DPIA'en og DPIA-beslutningen (art. 35(2), art. 39) – godkender ikke selv. Gennemgår art. 30-input, kundetekster og grundlagsnotatet |
| **HR** | Gennemgår medarbejderinformationen (samarbejdsudvalg og berørte medarbejdere) |
| **IT-risiko / DORA** | Kritikalitet, informationsregister, exitstrategi, leverandørstyring |
| **Aktuar-/risikostyringsfunktion** | Modeller, der påvirker hensættelser eller solvens (Solvens II). Gennemgår den tekniske dokumentation (bilag IV) for modeller, virksomheden selv udvikler |
| **Governance-team** | Overblik, synkronisering til målsystemer, periodisk gennemgang, AI-komité |
| **Vedligeholder (IT)** | Drift, integrationer, opdatering af vidensbasen sammen med Compliance |

Brugeren registreres som aktør i revisionssporet (via SSO i serverinstallationen). Beslutninger gemmes med
beslutningstager, dato, begrundelse, DPO'ens rådgivning og det grundlag, beslutningen bygger på.

Virksomhedens DPO'er angives af driften i `config/settings.yaml` under `roles.dpo` (login og navn). Så vælges DPO'en
fra en liste, og løsningen genkender DPO'en på både login og navn.

> Løsningen kontrollerer, at DPO'en ikke godkender sin egen DPIA, men har endnu ikke rollebaseret adgangsstyring.
> Hvem der må træffe beslutninger, styres derfor af organisationens egne procedurer.

## Hvem må ændre reglerne?
Krav, spørgsmål og regler ligger som data i vidensbasen og ændres af Compliance med review og tests – ikke i
brugerfladen. Se `docs/vedligehold.md`.

# 027 – Platformsdækning af fasttrackets øvrige krav

## Baggrund
En Copilot Studio-agent med »nej« til alle stopspørgsmål fik 11 åbne krav i Decision Focus og ServiceNow. Kravene gælder
juridisk, fordi agenten er et IT-aktiv (DORA), Microsoft er leverandør, og der behandles medarbejderdata (GDPR). Men
de opfyldes for platformen eller virksomheden, ikke for den enkelte agent. De åbne krav var derfor støj, som agentens
ejer ikke kunne løse. De skjulte også de krav, der betyder noget. Svaret er det samme for stort set alle
fasttrack-agenter.

## Krav
- **FR-1** Fasttrack-profilen `copilot_studio` dækker også disse krav via platformen eller virksomheden, hver med et
  lovgrundlag:
  - GDPR-ART28 (databehandleraftale);
  - DORA-ART5-6, -ART9, -ART10, -ART12, -ART17-19 og -ART24;
  - PEN-SII-GOV, AIA-ART4 og AIA-GPAI-DEPLOY.
- **FR-2** Referencerne angives i `config/settings.yaml` under `fasttrack.copilot_studio`, som for de eksisterende
  dækninger. Uden reference står kravet som »afventer platformen«.
- **FR-3** DORA-ART8 (registrering som IT-aktiv i CMDB) forbliver agentens eget krav. Agenten skal kunne findes og
  kobles til sin forretningsfunktion.
- **FR-4** Klassifikationen er uændret (golden master 0 afvigelser). Dækningen gælder kun, mens fasttracket er aktivt.

## Afgrænsning
Krav markeret som virksomhedskrav (fx DORA-ART5-6) behandles ikke anderledes for systemer i det normale forløb. Det kan
blive en senere spec. Compliance bør bekræfte listen, især DORA art. 8 og 9: agenter, der publiceres af medarbejdere,
er en ændring i tenanten.

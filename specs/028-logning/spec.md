# 028 – Driftslog og logning af udtræk

## Baggrund
Revisionssporet logger alle ændringer i governance-data. To ting manglede:

1. En **driftslog**: appen loggede kun webserverens advarsler. Fejl, afviste kald og svartider kunne ikke følges i
   SIEM (kap. 10, S10; DORA art. 10 om detektion).
2. **Udtræk af data**: download af dossier, DPIA, dokumenter og CSV-eksport blev ikke logget. Det er dér, data
   forlader løsningen.

## Krav
- **FR-1** Driftsloggen skriver én JSON-linje pr. hændelse til stderr: `app.started`, `http.request`,
  `http.rejected` og `http.error`. Felter: tidspunkt (UTC), niveau, metode, ruteskabelon, status, varighed og et
  forespørgsels-id.
- **FR-2** Driftsloggen indeholder ingen personoplysninger: ingen bruger, IP-adresse, konkret sti, query-parametre,
  indhold eller fejlbeskeder. Fejl logges kun med fejltypen.
- **FR-3** Hvert API-svar har headeren `X-Request-ID` med samme id som i driftsloggen, så SSO-proxyens adgangslog
  kan kobles til den.
- **FR-4** Niveau efter status: 2xx/3xx info, 4xx warning, 5xx error. Kun API-kald logges. Niveauet kan sættes med
  `AIGOV_LOG_LEVEL`. Uvicorns adgangslog slås fra.
- **FR-5** Udtræk via en download-rute (webflade og demo) eller kommandolinjen (`report`, `dpia`, `doc`, `register`,
  `export`) logges i revisionssporet som `data.exported` med bruger, rute eller kommando, fil og format.

## Afgrænsning
- Visning af skærmbilleder logges ikke i appen. Det dækkes af SSO-proxyens adgangslog.
- At sende loggene til SIEM og sætte de daglige job op (kap. 08 §5) er en driftsopgave hos IT.
- Opbevaringstiden for revisionssporet og adgangsloggen fastlægges af DPO'en (kap. 10, D4).

# Demo eller serverinstallation

## Demoen (GitHub Pages)
- Samme regler og vidensbase som serverinstallationen, men koden kører i din browser.
- Data gemmes kun lokalt i browseren. Der er indlæst eksempelsystemer.
- Integrationerne er simulerede, og **ServiceNow-opslag virker ikke**.
- **✦ Assistent** og AI-svar i "Spørg vejledningen" er slået fra – søgningen i vejledningen virker.
- Brug den til at prøve forløbet og vise løsningen, ikke til rigtige data.

## Serverinstallationen
- Fælles database med hash-kædet revisionsspor; brugeren kommer fra SSO.
- Rigtige integrationer til ServiceNow, Decision Focus og ARIS (synkronisering kræver bekræftelse).
- Claude-assistenten og AI-svar i vejledningen er tilgængelige, når API-adgang er konfigureret.

## Hvilke data sendes til Claude?
- **Assistenten** får spørgsmålene, dine svar og opslag for det system, du registrerer.
- **Spørg vejledningen** sender kun dit spørgsmål og vejledningens tekst – ingen systemdata. Skriv derfor ikke
  personoplysninger i spørgsmålet.

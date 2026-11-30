# MCP-server for en bilforhandler

En MCP-server (Model Context Protocol) som gir en språkmodell tilgang til data om 398 bilmodeller
(`data/Automobile.csv`), slik at en bilselger kan hente fram bilenes sterke sider i en salgssamtale.

Løsningen er bygget for å kjøre med en **lokal språkmodell** (Ollama). Da koster det ingenting per
spørsmål, og ingen data forlater forhandlerens maskin.

- **Server:** Python, pandas og det offisielle MCP-biblioteket (`mcp`)
- **Kjøring:** Docker, startes med `docker compose up`
- **Klienter:** en demo-klient uten språkmodell, en chat-klient mot lokal modell og en chat-klient mot Claude
- **Ekstraoppgave:** Exploratory Data Analysis i `eda/eda.ipynb`

## Kom i gang

Krav: Docker Desktop.

```bash
docker compose up --build
```

Serveren svarer nå på `http://localhost:8000/mcp`.

## Verktøy

| Verktøy | Hva det gjør |
|---|---|
| `most_fuel_efficient(x)` | De x bilene som bruker minst drivstoff |
| `most_horsepower(x)` | De x bilene med flest hestekrefter |
| `origin_statistics()` | Antall, andel og gjennomsnitt per opprinnelsesland |
| `better_than_expected(x)` | De x bilene som bruker minst drivstoff i forhold til det som er forventet for bilens vekt, hestekrefter og årsmodell (regresjon) |
| `search_cars(name)` | Søk etter biler på navn |
| `car_highlights(car_id)` | Sterke sider ved én bestemt bil |

De tre første er minimumskravene. De tre siste er lagt til fordi en selger trenger argumenter for
den bilen kunden faktisk ser på. `car_highlights` lister bare styrker som finnes i dataene.

## Bruke serveren

Start serveren først. Klientene kjøres med Python på egen maskin:

```bash
pip install -r requirements-dev.txt
```

**Demo-klient (uten språkmodell).** Lister verktøyene og kaller hvert av dem:

```bash
python client/demo_client.py
```

**Chat med lokal modell.** Krever [Ollama](https://ollama.com) og en modell som støtter verktøy:

```bash
ollama pull qwen3:4b
python client/chat_local.py
```

Modellen velger selv hvilke verktøy den vil bruke, og hvert kall til MCP-serveren skrives ut.
En annen modell velges med miljøvariabelen `OLLAMA_MODEL`.

**Chat med Claude.** Et alternativ til lokal modell. Krever en egen API-nøkkel fra Anthropic,
og spørsmål og verktøysvar sendes da til Anthropic:

```bash
export ANTHROPIC_API_KEY="din-nøkkel"   # Windows: $env:ANTHROPIC_API_KEY = "din-nøkkel"
python client/chat_claude.py
```

**Status:** serveren i Docker og demo-klienten er testet. `chat_local.py` er testet med `qwen3:4b`
og `chat_claude.py` med Claude, begge med enkle spørsmål på en Mac.

## Hvorfor lokal modell?

| | Lokal modell | Skytjeneste |
|---|---|---|
| Kostnad per spørsmål | Ingen | Betales per bruk |
| Data | Blir på maskinen | Sendes til leverandøren |
| Krav | Maskin med nok minne | Internett og avtale |
| Kvalitet | Lavere for små modeller | Høyere |

Arbeidsdelingen gjør at en liten modell kan være nok: alle beregninger skjer i serveren (pandas og
regresjon). Modellen trenger bare å velge riktig verktøy og formulere svaret. Fordi MCP er en standard,
kan modellen byttes uten at serveren endres.

## Exploratory Data Analysis

Se `eda/eda.ipynb`. Hovedfunn:

- 398 biler fra 1970-1982. `horsepower` mangler for 6 biler, og merkenavn har skrivefeil.
- Forbruk henger sterkt sammen med vekt, motorvolum, hestekrefter og antall sylindre.
- Forbruket faller over perioden, med et hopp i 1980.
- Regresjon (log-log med årsdummyer): vekt, hestekrefter og årsmodell forklarer ca. 90 % av variasjonen i forbruk.
  1 % høyere vekt henger sammen med ca. 0.74 % høyere forbruk.
- Amerikanske biler bruker ca. 41 % mer drivstoff enn europeiske. Kontrollert for vekt, kraft og årsmodell er
  forskjellen ca. 6 %. Det meste av forskjellen mellom land er altså bilstørrelse.

Regresjonen brukes i verktøyet `better_than_expected`, som finner biler som er gjerrige til sin størrelse å være.

## Prosjektstruktur

```
server/server.py          MCP-serveren og verktøyene
client/demo_client.py     klient uten språkmodell
client/chat_local.py      chat med lokal modell (Ollama)
client/chat_claude.py     chat med Claude (krever API-nøkkel)
data/Automobile.csv       datasettet (fra Kaggle)
eda/eda.ipynb             dataanalysen
Dockerfile, compose.yaml  kjøring i Docker
requirements.txt          pakker serveren trenger
requirements-dev.txt      pakker for klientene og EDA
```

## Valg og begrensninger

- **HTTP i stedet for stdio:** serveren kjører som en egen tjeneste i Docker.
- **Regresjonen er beskrivende, ikke kausal.** Den mangler drivstofftype, så dieselbiler kommer godt ut.
- **Dataene er over 40 år gamle.** Løsningen viser metoden, ikke et ferdig salgsverktøy.
- **Videre arbeid:** teste flere lokale modeller, standardisere merkenavn, automatiske tester og autentisering.

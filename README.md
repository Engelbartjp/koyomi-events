# KOYOMI 暦: Japan-Kalender für engelbart.digital/events

Daten und Pipeline für den zweisprachigen (JA/DE) Japan-Veranstaltungskalender mit Schwerpunkt Berlin.

## Wie es zusammenspielt

```
2. und 16.: Hauptlauf   3. bis 7. und 17. bis 21.: Folgeläufe, bis nichts mehr fällig ist   9. und 23.: Nachlauf
   │  geplante Aufgaben (Claude, Cloud), je höchstens 100 Webaufrufe, Anleitung in AGENT.md
   │  scripts/lauf.py: Start und Arbeitsliste, Zwischenspeichern, Prüfung, Push, Bericht an Gerd
   ▼
GitHub: data/events.json  ──►  calendar.craftkai.com/deutschland/ und engelbart.digital/events lesen live
   ▲
   │  täglich: Wächter (GitHub Actions) meldet Ausfälle als Issue
```

## Ordner

| Pfad | Inhalt |
|---|---|
| `data/events.json` | Alle Daten: Events, Wochen-Highlights, Radar (Termine folgen), Dauerorte |
| `data/archive/` | Abgelaufene Events, vom Agenten verschoben |
| `data/sources.json` | Quellenregister: jede Quelle mit Rhythmus und Datum der letzten Prüfung |
| `data/watchlist.json` | Stammliste: wiederkehrende Events, Messeauftritte, Künstler, Social-Konten; immer aufgelöst, Prüfung gestaffelt |
| `data/offen.json` | Offen-Liste: alles Ungeklärte, Pflege über `scripts/offen.py` |
| `data/laeufe.json` | Welcher Lauf begonnen und beendet wurde |
| `data/runs/` | Protokoll jedes Laufs (Abdeckung, Suchanfragen, Kandidaten, Verworfenes) |
| `scripts/validate.py` | Prüft Schema, Daten, Highlight-Regeln, verbotene Gedankenstriche |
| `scripts/check_map.py` | Prüft, ob jedes kommende Event eine Position auf der Karte (Reiter 地図) hat |
| `scripts/coverage.py` | Prüft, ob alle Quellen im Rhythmus geprüft und alle Stammlisten-Einträge aufgelöst sind, und enthält die Regeln, was wann fällig ist |
| `scripts/lauf.py` | Steuert einen Lauf: `start`, `liste`, `sichern`, `fertig`, `bericht` |
| `scripts/offen.py` | Pflegt die Offen-Liste |
| `scripts/waechter.py` | Wächter, läuft täglich über `.github/workflows/waechter.yml` |
| `scripts/page.template.html` | Vorlage der Seite |
| `scripts/regions.json` | Grenzen, Flüsse und Ortsteile der Regionalkarten (Hamburg, München, Düsseldorf, Rhein-Main, Dresden/Leipzig) |
| `scripts/geo/build_regions.py` | Erzeugt `regions.json` aus offenen Geodaten (Quellen und Lizenzen stehen im Skript) |
| `scripts/build_page.py` | Baut `site/events/index.html` (nur bei Änderungen am Layout nötig) |
| `site/events/index.html` | Fertige Seite zum Hochladen nach Cloudflare |
| `AGENT.md` | Anleitung für alle Läufe |

## Einmalige Einrichtung

1. Öffentliches Repository `koyomi-events` auf GitHub anlegen (öffentlich, damit die Seite die JSON ohne Login lesen kann).
2. Diesen Ordnerinhalt pushen.
3. `python3 scripts/build_page.py --github-user <dein-github-name>` ausführen.
4. `site/events/index.html` in die Website als `events/index.html` legen und das Cloudflare-Pages-Projekt
   `engelbart-digital` einmal neu hochladen. Danach braucht es für Datenänderungen kein Deployment mehr.

## Lokal prüfen

```
python3 scripts/validate.py
python3 scripts/coverage.py --due --today 2026-12-14   # was ist fällig
python3 -m http.server   # dann http://localhost:8000/site/events/?today=2026-12-14
```
Der Parameter `?today=` simuliert ein Datum.

## Stand der Seite (16.12.2026)

Die Vorlage `scripts/page.template.html` entspricht der Live-Seite auf engelbart.digital/events:

- Schriften lokal (`/fonts.css`, `/fonts-mincho.css`), kein Google Fonts (Datenschutz).
- Farben der Hauptseite (Indigo `#2148c0`, kühle Grautöne), Favicon `/favicon.svg` (Engel).
- Fußzeile mit Impressum, Datenschutz und プライバシーポリシー. Jede Seite braucht diese Links.
- Reiter 図 地図 / Karte: Deutschlandkarte (Städte, Großereignisse markiert), Balken nach Stadt,
  Liste der Großereignisse und Berlin-Karte mit Bezirksgrenzen, Spree, Havel und Seen.
  Koordinaten stecken in der Vorlage (`CITY_LL`, `BEZ_LL`, `BLN`); neue Städte brauchen `lat`/`lon` im Event.
  Regionalkarten: `#map/berlin`, `#map/hamburg`, `#map/muenchen`, `#map/duesseldorf`, `#map/rheinmain`,
  `#map/dresden-leipzig`. Städte landen über ihre Koordinaten automatisch in der passenden Region.
  Keine externen Kartendienste. Die Quellenangabe unter jeder Regionalkarte ist Lizenzpflicht.

Die Fonts und das Favicon liegen nur im Cloudflare-Projekt, nicht in diesem Repository.
Darum die fertige Seite nie allein hochladen, sondern immer als Teil des kompletten
Website-Pakets (aktuellen Live-Stand als Basis nehmen).

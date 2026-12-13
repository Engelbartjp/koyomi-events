# KOYOMI 暦: Japan-Kalender für engelbart.digital/events

Daten und Pipeline für den zweisprachigen (JA/DE) Japan-Veranstaltungskalender mit Schwerpunkt Berlin.

## Wie es zusammenspielt

```
Montag früh: geplante Aufgabe (Claude)
   │  recherchiert, pflegt data/events.json, wählt 3 Highlights, prüft mit validate.py
   ▼
GitHub: data/events.json  ──(push auf main)──►  raw.githubusercontent.com
                                                     │  (öffentlich, ohne Deployment)
                                                     ▼
Cloudflare Pages: engelbart.digital/events/index.html lädt die Daten live
                  (Fallback: eingebettete Kopie, falls GitHub nicht erreichbar)
```

## Ordner

| Pfad | Inhalt |
|---|---|
| `data/events.json` | Alle Daten: Events, Wochen-Highlights, Radar (Termine folgen), Dauerorte |
| `data/archive/` | Abgelaufene Events, vom Agenten verschoben |
| `scripts/validate.py` | Prüft Schema, Daten, Highlight-Regeln, verbotene Gedankenstriche |
| `scripts/page.template.html` | Vorlage der Seite |
| `scripts/build_page.py` | Baut `site/events/index.html` (nur bei Änderungen am Layout nötig) |
| `site/events/index.html` | Fertige Seite zum Hochladen nach Cloudflare |
| `AGENT.md` | Anleitung für den wöchentlichen Agenten |

## Einmalige Einrichtung

1. Öffentliches Repository `koyomi-events` auf GitHub anlegen (öffentlich, damit die Seite die JSON ohne Login lesen kann).
2. Diesen Ordnerinhalt pushen.
3. `python3 scripts/build_page.py --github-user <dein-github-name>` ausführen.
4. `site/events/index.html` in die Website als `events/index.html` legen und das Cloudflare-Pages-Projekt
   `engelbart-digital` einmal neu hochladen. Danach braucht es für Datenänderungen kein Deployment mehr.

## Lokal prüfen

```
python3 scripts/validate.py
python3 -m http.server   # dann http://localhost:8000/site/events/?today=2026-12-14
```
Der Parameter `?today=` simuliert ein Datum.

# KOYOMI 暦: Anleitung für den wöchentlichen Agenten

Du pflegst den Japan-Veranstaltungskalender für **engelbart.digital/events**.
Die Seite liest `data/events.json` live aus diesem Repository. Jede Änderung, die du
auf `main` pushst, ist ohne neues Deployment sofort online.

Lauf: jeden Montag früh (Europe/Berlin). "Diese Woche" = Montag bis Sonntag ab heute.

## Ablauf

1. **Repo holen und lesen**: `data/events.json`, diese Datei, `scripts/validate.py`.
2. **Aufräumen**
   - Events, deren `end` mehr als 30 Tage zurückliegt, nach `data/archive/<Jahr>.json`
     verschieben (Datei anlegen, falls nötig; gleiches Format, nur Liste `events`).
   - Highlight-Wochen älter als 8 Wochen löschen.
3. **Recherchieren** (Web-Suche und Abruf der Seiten). Ziel: Zeitraum heute bis 15 Monate voraus.
   Reihenfolge und Gewicht: zuerst Berlin, dann der Rest Deutschlands.
   - Berlin: visitberlin.de (Suche „Japan“, „japanisch“, „Anime“), berlin.de Veranstaltungen,
     museumsportal-berlin.de, jdzb.de (Veranstaltungen), djg-berlin.de (Monatsblatt „Kawaraban“, PDF),
     Botschaft von Japan (de.emb-japan.go.jp, Kultur), smb.museum (Museum für Asiatische Kunst,
     Raum 318), Samurai Museum, Babylon Kino (Reihen „Japan“, „Anime Berlin“), Berliner Festspiele
     (Focus Japan), Volksbühne, Festsaal Kreuzberg (Japanmarkt), Gärten der Welt, Messe Berlin,
     rausgegangen.de, kleine Studios, Läden und Restaurants mit Japan-Events.
   - Deutschland: visitduesseldorf.de (Japan-Tag, Little Tokyo), Generalkonsulate (Düsseldorf,
     Frankfurt, Hamburg, München), Japanisches Kulturinstitut Köln, JETRO Deutschland, JIHK,
     DJW (Deutsch-Japanischer Wirtschaftskreis), messen.de (Branche „Anime und Manga“),
     Nippon Connection, DoKomi, Connichi, AnimagiC, Museen mit Japan-Schwerpunkt
     (MK&G Hamburg, Museum Fünf Kontinente München, Museum für Ostasiatische Kunst Köln,
     Langen Foundation Neuss).
   - Große Messen nur aufnehmen, wenn es einen echten Japanbezug gibt (Japan-Pavillon,
     japanische Aussteller als Schwerpunkt, Sake auf der ProWein, B2B mit Japan-Relevanz).
4. **Pflegen**
   - Neue Events ergänzen, bestehende prüfen (Datum, Ort, Link). `last_checked` auf heute setzen.
   - Radar-Einträge (`radar`) in `events` verschieben, sobald ein Datum bestätigt ist.
   - Nichts erfinden. Jeder Eintrag braucht eine Quelle, die du in diesem Lauf oder früher
     gesehen hast. Unsicheres Datum: `date_status` = `tentative`, nur Monat bekannt: `month`,
     grober Zeitraum: `season` mit `season_label`. Ohne jede Datumsangabe: in `radar`.
5. **Wochen-Highlights** für den heutigen Montag (`highlights["YYYY-MM-DD"]`):
   - genau **1 Berlin-Event** (`berlin`) und **bis zu 2 Events außerhalb Berlins** (`germany`).
   - Alle drei müssen in dieser Woche tatsächlich stattfinden oder laufen.
   - Kriterien: hoher Japanbezug, Besonderheit, "nur diese Woche" oder "letzte Chance",
     Mischung der Kategorien. Kleine, überraschende Formate dürfen große schlagen.
   - Eine kurze `note` in Japanisch und Deutsch (ein Satz, Stimmung der Woche).
6. **Prüfen**: `python3 scripts/validate.py` muss mit `OK` enden. Fehler beheben, erneut prüfen.
7. **Veröffentlichen**: `meta.updated` (ISO-Zeit mit +01:00/+02:00), `meta.updated_by` = "weekly agent",
   `meta.next_update` = nächster Montag. Commit `KOYOMI KW <nr>: <kurze Zusammenfassung>` und Push auf `main`.
8. **Bericht** an Gerd (kurz, Deutsch): neue Events, geänderte Termine, die drei Highlights, offene Fragen.

## Datenregeln

- `id`: kebab-case, mit Jahr bei wiederkehrenden Events (`dokomi-2027`).
- `title`, `summary`, `time`, `price`, `note`: immer `{ "ja": ..., "de": ... }`.
  Japanisch natürlich und knapp (wie ein japanisches Stadtmagazin), Deutsch sachlich.
- **Keine Gedankenstriche** (– — ―) in Texten. Datumsbereiche schreibt die Seite selbst.
  Für Uhrzeiten `"12 bis 19 Uhr"` bzw. `"12:00〜19:00"`.
- `city`: exakt `"Berlin"` für Berlin (wichtig für die Highlight-Logik), sonst Stadtname.
- `category`: business, culture, art, film, stage, pop, food, market, nature, community.
- `scale`: major (große Messe/Festival), medium, small (kleine Formate, Studios, Lesungen).
- `japan`: 3 = Japan ist das Thema, 2 = deutlicher Japan-Anteil, 1 = Japan kommt vor.
- `url`: offizielle Seite des Veranstalters bevorzugen, sonst visitberlin/berlin.de/Tourismusportal.
- Zielgröße: laufend 25 bis 60 Events, davon möglichst die Hälfte in Berlin.

#!/usr/bin/env python3
"""Steuert einen Lauf: Lage feststellen, zwischendurch sicher speichern, am Ende genau berichten. Für Hauptlauf, Folgelauf und Nachlauf.

    python3 scripts/lauf.py start --art haupt|folge|nach     # zuerst: sagt, was zu tun ist (MODUS und Arbeitsliste)
    python3 scripts/lauf.py liste                            # Arbeitsliste neu, wenn schon etwas erledigt ist
    python3 scripts/lauf.py sichern "Ein Satz für Gerd"      # nach je etwa 25 Webaufrufen: prüfen, committen, pushen (--wer Gerd bei Eingaben der Redaktion)
    python3 scripts/lauf.py fertig "Ein Satz für Gerd" --webaufrufe N   # am Schluss: wie sichern, Lauf gilt als beendet, danach der Bericht
    python3 scripts/lauf.py bericht                          # was dieser Lauf verändert hat, Feld für Feld

data/laeufe.json hält fest, welcher Lauf begonnen und beendet wurde. Daran erkennen Folgelauf und Wächter Ausfälle und Abbrüche.
Rückgabe 0 = OK, 1 = Prüfung nicht bestanden (nichts veröffentlicht), 2 = Veröffentlichen gescheitert.
"""
import argparse, builtins, json, os, pathlib, subprocess, sys, time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import coverage, offen
R = pathlib.Path(__file__).resolve().parent.parent; L = R / "data/laeufe.json"; E = R / "data/events.json"; M = R / ".git/koyomi-lauf.json"
ART = {"haupt": "Hauptlauf", "folge": "Folgelauf", "nach": "Nachlauf"}; WENIG = 5; NAH = 7
FELD = {"title": "Titel", "start": "Beginn", "end": "Ende", "date_status": "Terminstatus", "time": "Uhrzeit", "city": "Stadt", "venue": "Ort", "address": "Adresse", "price": "Preis", "url": "Link", "status": "Hinweis", "summary": "Beschreibung"}
WERT = {"confirmed": "bestätigt", "tentative": "vorläufig", "month": "nur Monat", "season": "nur Zeitraum", "until": "läuft bis", "cancelled": "abgesagt", "postponed": "verschoben", "sold_out": "ausverkauft", "": "leer"}
git = lambda *x: subprocess.run(["git", "-C", str(R), *x], capture_output=True, text=True)
jetzt = lambda: datetime.now(ZoneInfo("Europe/Berlin"))
J = lambda p: json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
def print(*a, **k):
    """Wie sonst, nur stört eine gekürzte Ausgabe (head) den Lauf nicht."""
    try: builtins.print(*a, **k)
    except BrokenPipeError: sys.stdout = open(os.devnull, "w")
flach = lambda v: (v.get("de") or v.get("en") or v.get("ja") or "") if isinstance(v, dict) else ("" if v is None else str(v))


def runde(tag):
    """Beginn der laufenden Runde: der letzte 2. oder 16."""
    if tag.day >= 16: return tag.replace(day=16)
    if tag.day >= 2: return tag.replace(day=2)
    return (tag - timedelta(days=1)).replace(day=16)


def naechster_hauptlauf(tag):
    if tag.day < 2: return tag.replace(day=2)
    if tag.day < 16: return tag.replace(day=16)
    return (tag.replace(day=28) + timedelta(days=5)).replace(day=2)


def hauptlauf_fertig(tag):
    return any(l["art"] == "haupt" and l["status"] == "fertig" and date.fromisoformat(l["datum"]) >= runde(tag) for l in J(L)["laeufe"])


def arbeit(tag):
    q = J(R / "data/sources.json")["sources"]; w = J(R / "data/watchlist.json")["items"]; D = J(E)
    ev = {e["id"]: e for e in D["events"]}; ra = {r["id"]: r for r in D["radar"]}; t = date.fromisoformat
    quellen = sorted((s for s in q if coverage.source_due(s, tag)), key=lambda s: (s.get("last_checked") or "", s["block"], s["id"]))
    nah, spaeter = [], []
    for e in sorted(ev.values(), key=lambda e: e["start"]):
        if t(e["end"]) < tag: continue
        n = coverage.is_near(e, tag); lc = coverage.parse(e.get("last_checked"))
        if not lc or (tag - lc).days > (coverage.NEAR_CHECK_DAYS if n else coverage.EVENT_CHECK_DAYS): (nah if n else spaeter).append(e)
    stamm = []
    for i in w:
        k, _, ref = i["status"].partition(":"); lc = coverage.watch_last(i, ev, ra); vorbei = k == "event" and (ref not in ev or t(ev[ref]["end"]) < tag)
        if k == "open" or vorbei or not lc or (tag - lc).days > coverage.watch_limit(i, ev, tag): stamm.append((i, "nächste Ausgabe suchen" if vorbei else i["status"]))
    return {"nah": nah, "offen": offen.faellig(offen.aufraeumen(offen.lade(), tag), tag), "quellen": quellen, "stamm": stamm, "spaeter": spaeter}


def zahlen(a): return f"Termine nah {len(a['nah'])}, Offen-Liste fällig {len(a['offen'])}, Quellen {len(a['quellen'])}, Stammliste {len(a['stamm'])}, spätere Termine {len(a['spaeter'])}"


def drucke(a):
    print("\n1. TERMINE DER NÄCHSTEN VIER WOCHEN NACHPRÜFEN"); [print(f"  {e['id']} | {e['start']} bis {e['end']} | {flach(e['city'])} | geprüft {e.get('last_checked')} | {e['url']}") for e in a["nah"]]
    print("\n2. OFFEN-LISTE (höchstens 30 Webaufrufe je Lauf, Eiliges zuerst)"); [print("  " + offen.zeile(p)) for p in a["offen"]]
    print("\n3. QUELLEN, am längsten ungeprüfte zuerst"); [print(f"  {s['id']} | Block {s['block']} | geprüft {s.get('last_checked')} | {s['name']} | {s.get('url') or ''} | {s.get('query') or ''}") for s in a["quellen"]]
    print("\n4. STAMMLISTE"); [print(f"  {i['id']} | {i['name']} | {i.get('city') or ''} | {w}") for i, w in a["stamm"]]
    print("\n5. SPÄTERE TERMINE NACHPRÜFEN"); [print(f"  {e['id']} | {e['start']} | {flach(e['city'])} | geprüft {e.get('last_checked')} | {e['url']}") for e in a["spaeter"]]


def merke(art, status, **mehr):
    d = J(L); tag = jetzt().date().isoformat(); m = J(M) or {}
    l = next((l for l in d["laeufe"] if l.get("start") == m.get("start") and l["art"] == art and l["datum"] == m.get("tag", tag)), None)
    if not l: l = {"datum": m.get("tag", tag), "art": art, "start": m.get("start"), "begonnen": m.get("zeit", jetzt().isoformat(timespec="minutes")), "status": status}; d["laeufe"].insert(0, l)
    l.update(status=status, **mehr)
    if status == "fertig": l["beendet"] = jetzt().isoformat(timespec="minutes")
    d["laeufe"] = d["laeufe"][:60]; L.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def push():
    """Pushen mit Wiederholung. Hat inzwischen jemand anderes gepusht, wird aufgesetzt. Bei Konflikt bleibt alles lokal erhalten."""
    for n, pause in enumerate((0, 5, 20, 60)):
        time.sleep(pause); p = git("-c", "push.negotiate=true", "push", "origin", "HEAD:main")
        if p.returncode == 0: return ""
        f = git("fetch", "origin", "main")
        if f.returncode: continue
        if git("merge-base", "--is-ancestor", "origin/main", "HEAD").returncode:
            r = git("rebase", "origin/main")
            if r.returncode: git("rebase", "--abort"); return "KONFLIKT: Auf GitHub wurde dieselbe Stelle geändert. git fetch, Stand von origin/main übernehmen, eigene Änderungen erneut eintragen, dann noch einmal speichern."
            schlecht = kette("Abgleich nach gleichzeitiger Änderung", stempel=False)
            if schlecht: return "Nach dem Zusammenführen besteht die Prüfung nicht: " + schlecht
            git("add", "data", "AENDERUNGEN.md")
            if git("diff", "--cached", "--quiet").returncode: git("commit", "-m", "KOYOMI: Abgleich nach gleichzeitiger Änderung")
    return (p.stderr or p.stdout).strip()[-600:]


def kette(grund, stempel=True, wer="Agent"):
    """Alles, was vor einem Commit laufen muss, in fester Reihenfolge. Gibt den Fehlertext zurück oder nichts.
    Schlägt etwas fehl, bekommen die erzeugten Dateien ihren alten Stand zurück, damit nichts Falsches im Änderungsprotokoll landet."""
    erzeugt = {p: p.read_bytes() for p in (R / "data/aenderungen.json", R / "AENDERUNGEN.md", R / "data/alle_termine.csv", R / "data/geo/orte.json")}
    if stempel:
        raw = E.read_text(encoding="utf-8"); D = json.loads(raw); D["meta"].update(updated=jetzt().isoformat(timespec="seconds"), updated_by="biweekly agent", next_update=naechster_hauptlauf(jetzt().date()).isoformat())
        zweite = raw.split("\n", 2)[1]; E.write_text(json.dumps(D, ensure_ascii=False, indent=len(zweite) - len(zweite.lstrip())) + ("\n" if raw.endswith("\n") else ""), encoding="utf-8")
    offen.schreibe(offen.aufraeumen(offen.lade(), jetzt().date()))
    for s in (["redaktion.py"], ["orte.py"], ["protokoll.py", "--wer", wer, "--grund", grund], ["liste.py"], ["validate.py"], ["check_map.py"], ["coverage.py", "--schema-only"]):
        p = subprocess.run([sys.executable, str(R / "scripts" / s[0]), *s[1:]], cwd=R, capture_output=True, text=True); aus = p.stdout.strip().splitlines()
        if p.returncode or not aus or aus[-1] != "OK":
            for q, b in erzeugt.items(): q.write_bytes(b)
            return f"{s[0]}:\n" + "\n".join([z for z in aus if not z.startswith(("WARN", "INFO"))][-25:]) + p.stderr[-800:]
    return ""


def speichern(grund, titel, wer="Agent"):
    f = kette(grund, wer=wer)
    if f: print("NICHT VERÖFFENTLICHT, Prüfung nicht bestanden in", f, "\nFehler beheben und noch einmal aufrufen."); return 1
    fremd = [z[3:] for z in git("status", "--porcelain").stdout.splitlines() if not z[3:].startswith(("data/", "AENDERUNGEN.md"))]
    if fremd: print("HINWEIS: nicht mit gespeichert, weil außerhalb der Daten:", ", ".join(fremd))
    git("add", "data", "AENDERUNGEN.md")
    if git("diff", "--cached", "--quiet").returncode:
        c = git("commit", "-m", titel)
        if c.returncode: print("Commit gescheitert:", c.stderr or c.stdout); return 2
    p = push()
    if p: print("PUSH GESCHEITERT:", p); return 2
    print("Gespeichert und veröffentlicht:", git("log", "-1", "--format=%h %s").stdout.strip()); return 0


tagtext = lambda s: f"{int(s[8:10])}.{int(s[5:7])}.{s[:4]}" if s and len(s) == 10 else (s or "")
def wann(e): return {"month": f"{e['start'][5:7]}/{e['start'][:4]}, Tag offen", "season": flach(e.get("season_label")) or tagtext(e["start"])}.get(e.get("date_status")) or (tagtext(e["start"]) + (f" bis {tagtext(e['end'])}" if e.get("end") and e["end"] != e["start"] else ""))
def kopf(e): return f"{flach(e['title'])}, {wann(e)}, {flach(e['city'])}"


def bericht():
    m = J(M) or sys.exit("FEHLER: kein Lauf begonnen (lauf.py start)"); s = m["start"]; alt = json.loads(git("show", f"{s}:data/events.json").stdout); neu = J(E); heute = jetzt().date().isoformat()
    A, N = ({e["id"]: e for e in d["events"]} for d in (alt, neu)); RA, RN = ({r["id"]: r for r in d["radar"]} for d in (alt, neu)); archiv = {}
    for p in (R / "data/archive").glob("20*.json"): archiv.update({e["id"]: e for e in J(p).get("events", [])})
    aus = J(R / "data/redaktion.json")["ausgeblendet"]; z = {k: [] for k in ("Neu", "Verschoben", "Abgesagt", "Geändert", "Ausgeblendet", "Entfernt")}; abgelaufen = 0; bestaetigt = 0
    w = lambda k, v: (tagtext(flach(v)) if k in ("start", "end") else WERT.get(flach(v), flach(v))) or "leer"
    for i, e in sorted(N.items(), key=lambda x: x[1]["start"]):
        if i not in A: z["Neu"].append(f"{kopf(e)}{' (vorher im Radar)' if i in RA else ''}: {e['url']}"); continue
        o = A[i]; d = [k for k in FELD if flach(o.get(k)) != flach(e.get(k))]
        if o.get("last_checked") != e.get("last_checked"): bestaetigt += 1
        if not d: continue
        details = "; ".join("Beschreibung überarbeitet" if k == "summary" else f"{FELD[k]}: {w(k, o.get(k))} → {w(k, e.get(k))}" for k in d)
        art = "Abgesagt" if e.get("status") == "cancelled" and o.get("status") != "cancelled" else "Verschoben" if o.get("date_status") == "confirmed" and {"start", "end"} & set(d) else "Geändert"; z[art].append(f"{kopf(e)}: {details}")
    for i, e in A.items():
        if i in N: continue
        if i in aus: z["Ausgeblendet"].append(kopf(e))
        elif archiv.get(i, {}).get("status") == "cancelled": z["Abgesagt"].append(kopf(e))
        elif e["end"] < heute: abgelaufen += 1
        else: z["Entfernt"].append(kopf(e))
    print(f"BERICHT {ART[m['art']]} Deutschland, {tagtext(m['tag'])}")
    for k, v in z.items():
        if v: print(f"\n{k} ({len(v)})"); [print("-", x) for x in v]
    if not any(z.values()): print("\nKeine Änderung an den Terminen.")
    ra = [flach(RN[i]["title"]) for i in RN if i not in RA], [flach(RA[i]["title"]) + (" (jetzt im Kalender)" if i in N else "") for i in RA if i not in RN]
    if ra[0]: print("\nRadar neu:", "; ".join(ra[0]))
    if ra[1]: print("Radar weg:", "; ".join(ra[1]))
    hl = [k for k in sorted(neu["highlights"]) if k >= (date.today() - timedelta(days=7)).isoformat() and {x: y for x, y in neu["highlights"][k].items() if x != "note"} != {x: y for x, y in alt["highlights"].get(k, {}).items() if x != "note"}]
    for k in hl:
        h = neu["highlights"][k]; print(f"Empfehlungen Woche ab {tagtext(k)}:", "; ".join(kopf(N[i]) for i in [h.get("berlin"), *h.get("germany", [])] if i in N))
    q0 = {x["id"]: x for x in json.loads(git("show", f"{s}:data/sources.json").stdout)["sources"]}; q1 = J(R / "data/sources.json")["sources"]
    o = git("show", f"{s}:data/offen.json"); o0 = {p["id"] for p in offen.offene(json.loads(o.stdout))} if o.returncode == 0 else set(); od = offen.lade(); o1 = {p["id"] for p in offen.offene(od)}; a = arbeit(jetzt().date()); l = next((l for l in J(L)["laeufe"] if l.get("start") == s), {})
    print(f"\nGeprüft: {sum(1 for x in q1 if x.get('last_checked') != q0.get(x['id'], {}).get('last_checked'))} Quellen, {bestaetigt} bestehende Termine an der Quelle bestätigt. Webaufrufe: {l.get('webaufrufe', '?')} von 100. Kalender: {len(N)} Termine" + (f", {abgelaufen} abgelaufene archiviert" if abgelaufen else "") + ".")
    print(f"Offen-Liste: {len(o0 - o1)} geklärt, {len(o1 - o0)} neu, {len(o1)} offen. Noch fällig: {zahlen(a)}.")
    fr = [p for p in offen.offene(od) if p["art"] == "frage"]
    if fr: print("\nBraucht Gerd:"); [print("-", p["titel"] + ":", p.get("notiz", "")) for p in fr]


def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="was", required=True); x = sp.add_parser("start"); x.add_argument("--art", required=True, choices=ART); x.add_argument("--today", help="nur zum Testen, startet nichts"); x.add_argument("--trotzdem", action="store_true", help="auch wenn fast nichts fällig ist, zum Beispiel für Eingaben der Redaktion")
    x = sp.add_parser("liste"); x.add_argument("--today"); x = sp.add_parser("sichern"); x.add_argument("grund"); x.add_argument("--wer", default="Agent", choices=("Agent", "Gerd")); x = sp.add_parser("fertig"); x.add_argument("grund"); x.add_argument("--webaufrufe", type=int, required=True); sp.add_parser("bericht"); a = ap.parse_args()
    test = getattr(a, "today", None); tag = date.fromisoformat(test) if test else jetzt().date()
    if a.was == "bericht": bericht(); return 0
    if a.was == "liste": z = arbeit(tag); print(zahlen(z)); drucke(z); return 0
    if a.was == "start":
        if not test:
            if git("status", "--porcelain").stdout.strip(): print("FEHLER: Es gibt nicht gespeicherte Änderungen. Erst klären (git status)."); return 1
            f = git("fetch", "origin", "main"); g = git("merge", "--ff-only", "origin/main")
            if f.returncode or g.returncode: print("FEHLER beim Holen des aktuellen Stands:", (f.stderr + g.stderr)[-400:]); return 2
        z = arbeit(tag); letzter = (J(L)["laeufe"] or [{}])[0]; ok = hauptlauf_fertig(tag); summe = sum(map(len, z.values())); eilt = any(date.fromisoformat(e["start"]) <= tag + timedelta(days=NAH) for e in z["nah"]) or any(p["prio"] == 1 for p in z["offen"]) or letzter.get("status") == "laeuft"
        modus = "HAUPTLAUF" if a.art == "haupt" else "HAUPTLAUF NACHHOLEN" if not ok else "ENDE" if summe < WENIG and not eilt and not a.trotzdem else ART[a.art].upper()
        print(f"MODUS: {modus}\nHeute {tag}, Runde ab {runde(tag)}, Hauptlauf dieser Runde {'erledigt' if ok else 'FEHLT'}, nächster Hauptlauf {naechster_hauptlauf(tag)}")
        if letzter.get("status") == "laeuft": print(f"ACHTUNG: Der {ART[letzter['art']]} vom {letzter['datum']} wurde nicht beendet. Seine Zwischenstände sind gespeichert, der Rest steht unten.")
        print("Zu tun:", zahlen(z))
        if modus == "ENDE": print("Nichts Nennenswertes fällig. Nur noch nachsehen, ob es Eingaben der Redaktion gibt (dann start mit --trotzdem). Sonst ohne Webaufrufe, ohne Commit und ohne Nachricht beenden."); return 0
        if not test:
            M.write_text(json.dumps({"start": git("rev-parse", "HEAD").stdout.strip(), "art": "haupt" if "HAUPTLAUF" in modus else a.art, "tag": tag.isoformat(), "zeit": jetzt().isoformat(timespec="minutes")}), encoding="utf-8")
            merke(J(M)["art"], "laeuft"); git("add", "data/laeufe.json"); git("commit", "-m", f"KOYOMI {tag} {ART[J(M)['art']]}: Start"); p = push()
            if p: print("PUSH GESCHEITERT, noch vor der Recherche:", p); return 2
            print("Schreibzugriff geprüft, Lauf eingetragen.")
        drucke(z); return 0
    m = J(M) or sys.exit("FEHLER: kein Lauf begonnen (lauf.py start)")
    if a.was == "sichern": merke(m["art"], "laeuft", zwischenstaende=1 + next((l.get("zwischenstaende", 0) for l in J(L)["laeufe"] if l.get("start") == m["start"]), 0)); return speichern(a.grund, f"KOYOMI {m['tag']} {ART[m['art']]}, Zwischenstand: {a.grund}", a.wer)
    log = R / "data/runs" / f"{m['tag']}.md"
    if not log.exists(): print(f"FEHLER: Protokoll data/runs/{m['tag']}.md fehlt."); return 1
    vorher = L.read_text(encoding="utf-8"); merke(m["art"], "fertig", webaufrufe=a.webaufrufe); r = speichern(a.grund, f"KOYOMI {m['tag']} {ART[m['art']]}: {a.grund}")
    if r == 1: L.write_text(vorher, encoding="utf-8")
    if r == 0: print(); bericht()
    return r


if __name__ == "__main__":
    r = main()
    try: sys.stdout.flush()
    except BrokenPipeError: sys.stdout = open(os.devnull, "w")
    sys.exit(r)

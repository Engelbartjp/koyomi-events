#!/usr/bin/env python3
"""Zentrale Offen-Liste (data/offen.json): alles, was ein Lauf nicht klären konnte. Einziger Ort dafür, die Protokolle nennen nur noch Zahlen.

    python3 scripts/offen.py liste [--alle]                              # fällige Punkte, Eiliges zuerst
    python3 scripts/offen.py neu "Titel" --notiz "Was fehlt" [--url URL] [--art kandidat|angabe|quelle|suche|frage] [--prio 1|2|3] [--bis JJJJ-MM-TT]
    python3 scripts/offen.py versuch <id> "Was diesmal nicht ging"       # bleibt offen, Wiedervorlage: 3, dann 7, dann 14, dann 28 Tage
    python3 scripts/offen.py erledigt <id> "Ergebnis"                    # geklärt: aufgenommen als <id>, verworfen weil ..., bestätigt
    python3 scripts/offen.py pruefen                                     # OK, wenn nichts verschwunden ist (läuft in validate.py)

Ein Punkt verlässt die Liste nur über "erledigt". Punkte mit "bis" (Tag, nach dem sie sinnlos sind, meist der Termin) schließt das Skript danach
selbst mit dem Ergebnis "abgelaufen". Erledigtes bleibt 60 Tage stehen und wandert dann nach data/archive/offen.json.
prio: 1 eilig (Termin in den nächsten vier Wochen), 2 normal, 3 schwacher Bezug oder nur Portal. art "frage": kann nur Gerd klären, steht im Bericht.
Öffentliche Datei: keine Namen von Einsendern, keine Gründe aus der Redaktion.
"""
import argparse, json, pathlib, re, subprocess, sys, unicodedata
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
R = pathlib.Path(__file__).resolve().parent.parent; F = R / "data/offen.json"; A = R / "data/archive/offen.json"
ARTEN = ("kandidat", "angabe", "quelle", "suche", "frage"); PAUSE = (3, 7, 14, 28); STRICH = re.compile("[–—―]")
T = lambda s: date.fromisoformat(s) if s else None


def heute(): return datetime.now(ZoneInfo("Europe/Berlin")).date()
def lade(f=F): return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"punkte": []}
def schreibe(d, f=F): f.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
def offene(d): return [p for p in d["punkte"] if p["status"] == "offen"]
def faellig(d, tag): return sorted((p for p in offene(d) if (T(p.get("naechste")) or tag) <= tag), key=lambda p: (p["prio"], p.get("bis") or "9999", p["seit"], p["id"]))


def aufraeumen(d, tag):
    """Abgelaufenes schließen, Nahes eilig machen, altes Erledigtes ins Archiv."""
    for p in offene(d):
        b = T(p.get("bis"))
        if b and b < tag: p.update(status="erledigt", ergebnis="abgelaufen, nicht mehr geklärt", am=tag.isoformat())
        elif b and b <= tag + timedelta(days=28) and p["prio"] == 2: p["prio"] = 1
    alt = [p for p in d["punkte"] if p["status"] == "erledigt" and T(p["am"]) < tag - timedelta(days=60)]
    if alt:
        a = lade(A); da = {p["id"] for p in a["punkte"]}; a["punkte"] += [p for p in alt if p["id"] not in da]; schreibe(a, A)
        weg = {p["id"] for p in alt}; d["punkte"] = [p for p in d["punkte"] if p["id"] not in weg]
    return d


def kennung(titel, da):
    s = unicodedata.normalize("NFKD", titel.lower().replace("ß", "ss").replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")).encode("ascii", "ignore").decode()
    s = "-".join(re.findall(r"[a-z0-9]+", s)[:7]) or "punkt"; k, n = s, 2
    while k in da: k, n = f"{s}-{n}", n + 1
    return k


def pruefe(d):
    f, da = [], set()
    for p in d["punkte"]:
        i = p.get("id", "?")
        if i in da: f.append(f"{i}: doppelt")
        da.add(i)
        if p.get("status") not in ("offen", "erledigt"): f.append(f"{i}: status")
        if p.get("art") not in ARTEN: f.append(f"{i}: art")
        if p.get("prio") not in (1, 2, 3): f.append(f"{i}: prio")
        if p.get("status") == "erledigt" and not (p.get("ergebnis") and p.get("am")): f.append(f"{i}: erledigt ohne Ergebnis oder Datum")
        for k in ("seit", "bis", "naechste", "am"):
            try: T(p.get(k))
            except ValueError: f.append(f"{i}: {k} ist kein Datum")
        if any(STRICH.search(str(p.get(k) or "")) for k in ("titel", "notiz", "ergebnis")): f.append(f"{i}: Gedankenstrich im Text")
    q = subprocess.run(["git", "-C", str(R), "show", "HEAD:data/offen.json"], capture_output=True, text=True)
    if q.returncode == 0:
        archiv = {p["id"] for p in lade(A)["punkte"]}
        f += [f"{p['id']}: verschwunden, ohne erledigt zu sein" for p in json.loads(q.stdout)["punkte"] if p["id"] not in da and p["id"] not in archiv]
    return f


def zeile(p): return f"{p['id']} [prio {p['prio']}, {p['art']}" + (f", bis {p['bis']}" if p.get("bis") else "") + (f", {p['versuche']} Versuche" if p.get("versuche") else "") + f"] {p['titel']}: {p.get('notiz') or ''}" + (f" | zuletzt: {p['zuletzt']}" if p.get("zuletzt") else "") + (f" | {p['url']}" if p.get("url") else "")


def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="was", required=True)
    x = sp.add_parser("liste"); x.add_argument("--alle", action="store_true"); x.add_argument("--today")
    x = sp.add_parser("neu"); x.add_argument("titel"); x.add_argument("--notiz", required=True); x.add_argument("--url"); x.add_argument("--art", default="kandidat", choices=ARTEN); x.add_argument("--prio", type=int, default=2, choices=(1, 2, 3)); x.add_argument("--bis")
    for n in ("versuch", "erledigt"): x = sp.add_parser(n); x.add_argument("id"); x.add_argument("text")
    sp.add_parser("pruefen"); a = ap.parse_args(); d = lade(); tag = T(getattr(a, "today", None)) or heute()
    if a.was == "pruefen":
        f = pruefe(d); [print("FEHLER offen.json", z) for z in f]; print("OK" if not f else "FAILED"); return bool(f)
    if a.was == "liste":
        z = offene(d) if a.alle else faellig(aufraeumen(d, tag), tag); [print(zeile(p)) for p in z]; print(f"{len(z)} von {len(offene(d))} offenen Punkten" + ("" if a.alle else " fällig")); return 0
    if a.was == "neu":
        gleich = [p for p in offene(d) if a.url and p.get("url") == a.url and p["titel"] == a.titel]
        if gleich: print("schon da:", gleich[0]["id"]); return 0
        p = {"id": kennung(a.titel, {p["id"] for p in d["punkte"] + lade(A)["punkte"]}), "titel": a.titel, "notiz": a.notiz, "url": a.url, "art": a.art, "prio": a.prio, "seit": tag.isoformat(), "bis": a.bis, "versuche": 0, "naechste": None, "status": "offen"}
        d["punkte"].append({k: v for k, v in p.items() if v is not None}); print("neu:", p["id"])
    else:
        p = next((p for p in d["punkte"] if p["id"] == a.id), None) or sys.exit(f"FEHLER: {a.id} steht nicht in der Offen-Liste")
        if a.was == "erledigt": p.update(status="erledigt", ergebnis=a.text, am=tag.isoformat()); print("erledigt:", a.id)
        else:
            n = p.get("versuche", 0) + 1; p.update(versuche=n, zuletzt=f"{tag.isoformat()} {a.text}", naechste=(tag + timedelta(days=PAUSE[min(n, 4) - 1])).isoformat()); print(f"bleibt offen, Wiedervorlage {p['naechste']}")
    f = pruefe(d)
    if f: [print("FEHLER", z) for z in f]; return 1
    schreibe(d); return 0


if __name__ == "__main__": sys.exit(main())

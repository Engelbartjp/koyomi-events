#!/usr/bin/env python3
"""Prüft, ob jedes kommende Event auf der Karte (Reiter 地図) erscheint.

Die Seite kennt Koordinaten für Städte (CITY_LL) und Berliner Ortsteile (BEZ_LL)
aus scripts/page.template.html. Fehlt eine Stadt dort, braucht das Event die
Felder "lat" und "lon" (Zahlen, WGS84), sonst landet es nur unter 全国/Bundesweit.
    python3 scripts/check_map.py [--today JJJJ-MM-TT]
"""
import argparse, datetime, json, pathlib, re
ROOT = pathlib.Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(); ap.add_argument("--today", default=datetime.date.today().isoformat())
args = ap.parse_args()
tpl = (ROOT / "scripts" / "page.template.html").read_text(encoding="utf-8")
def table(name):
    m = re.search(r"var " + name + r"=(\{.*?\});\n", tpl)
    return json.loads(m.group(1)) if m else {}
cities, bez = table("CITY_LL"), table("BEZ_LL")
data = json.loads((ROOT / "data" / "events.json").read_text(encoding="utf-8"))
REG = json.loads((ROOT / "scripts" / "regions.json").read_text(encoding="utf-8"))
CITYREG = {"Hamburg": "hamburg", "München": "muenchen", "Düsseldorf": "duesseldorf"}
gaps = 0
for ev in data["events"]:
    if str(ev.get("end") or ev.get("start")) < args.today:
        continue
    c = ev.get("city", "")
    if c == "Deutschlandweit":
        continue
    if c not in cities and not (isinstance(ev.get("lat"), (int, float)) and isinstance(ev.get("lon"), (int, float))):
        gaps += 1
        print(f"GAP  {ev['id']}: Stadt '{c}' fehlt in der Karte, bitte lat/lon ergänzen")
    if c == "Berlin":
        d = ev.get("district") or ""
        inner = re.search(r"\(([^)]+)\)", d)
        if not (d in bez or (inner and inner.group(1) in bez) or any(k in d for k in bez)):
            print(f"INFO {ev['id']}: Berliner Ortsteil '{d}' unbekannt, Event erscheint nur in der Berlin-Liste")
    if c in CITYREG:
        d = ev.get("district") or ""
        if not any(k in d for k in REG[CITYREG[c]]["pl"]):
            print(f"INFO {ev['id']}: Ortsteil '{d}' ({c}) unbekannt oder leer, Event erscheint nur in der Liste der Regionalkarte")
print("OK" if gaps == 0 else f"{gaps} Event(s) ohne Kartenposition")

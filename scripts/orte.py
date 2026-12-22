#!/usr/bin/env python3
"""Pflegt data/geo/orte.json: Koordinaten je Adresse für die Straßenkarte (calendar.craftkai.com/strassenkarte/).

    python3 scripts/orte.py            # fehlende Adressen ergänzen (Mittelpunkt des Postleitzahlgebiets)
    python3 scripts/orte.py --offen    # Adressen nennen, die nur ungefähr verortet sind

Eintrag: "Adresse": [Breite, Länge, genau]. genau = 1: Koordinate der Adresse aus OpenStreetMap, 0: Mittelpunkt der Postleitzahl
(data/geo/plz.csv, WZB, Apache 2.0). Genaue Werte werden nie durch ungenaue ersetzt. Die Seite zeigt ungenaue Punkte als „Lage ungefähr“.
"""
import csv, json, pathlib, re, sys
R = pathlib.Path(__file__).resolve().parent.parent; F = R / "data/geo/orte.json"
plz = {z[0]: (float(z[1]), float(z[2])) for z in list(csv.reader(open(R / "data/geo/plz.csv")))[1:]}
O = json.loads(F.read_text(encoding="utf-8")) if F.exists() else {}
D = json.loads((R / "data/events.json").read_text(encoding="utf-8")); neu = 0; ohne = []
for e in D["events"] + D.get("permanent", []):
    a = e.get("address")
    if not a or a in O: continue
    m = re.search(r"\b(\d{5})\b", a)
    if m and m[1] in plz: O[a] = [round(plz[m[1]][0], 5), round(plz[m[1]][1], 5), 0]; neu += 1
    else: ohne.append(a)
F.write_text("{\n" + ",\n".join(f"{json.dumps(k, ensure_ascii=False)}: {json.dumps(O[k])}" for k in sorted(O)) + "\n}\n", encoding="utf-8")
print(f"{len(O)} Adressen, {sum(1 for v in O.values() if v[2])} genau, {neu} neu, {len(ohne)} ohne Postleitzahl"); print("OK")
if "--offen" in sys.argv: print("\n".join(k for k in sorted(O) if not O[k][2]))

#!/usr/bin/env python3
"""Täglicher Wächter (GitHub Actions, .github/workflows/waechter.yml). Meldet, wenn ein Update ausbleibt, abbricht oder die Seite nicht erreichbar ist.

    python3 scripts/waechter.py [--ohne-netz] [--jetzt JJJJ-MM-TTTHH:MM]     # druckt die Probleme, Rückgabe 1, wenn es welche gibt

Läuft unabhängig von Claude, damit auch ein Ausfall der geplanten Aufgaben auffällt.
"""
import argparse, json, pathlib, sys, time, urllib.request
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import lauf
ap = argparse.ArgumentParser(); ap.add_argument("--ohne-netz", action="store_true"); ap.add_argument("--jetzt"); a = ap.parse_args(); Z = ZoneInfo("Europe/Berlin")
jetzt = datetime.fromisoformat(a.jetzt).replace(tzinfo=Z) if a.jetzt else datetime.now(Z); tag = jetzt.date(); f = []; tt = lambda d: f"{d.day}.{d.month}.{d.year}"


def hole(url):
    for n in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "koyomi-waechter"}), timeout=30) as r: return r.read()
        except Exception as e: grund = e; time.sleep(5 * (n + 1))
    raise RuntimeError(grund)


r = lauf.runde(tag)
if not lauf.hauptlauf_fertig(tag) and tag > r: f.append(f"Deutschland: Der Hauptlauf vom {tt(r)} fehlt, und auch kein Folgelauf hat ihn nachgeholt.")
l = (lauf.J(lauf.L)["laeufe"] or [{}])[0]
if l.get("status") == "laeuft" and jetzt - datetime.fromisoformat(l["begonnen"]) > timedelta(hours=20): f.append(f"Deutschland: Der {lauf.ART[l['art']]} vom {tt(date.fromisoformat(l['datum']))} wurde nicht beendet. Zwischenstände sind gespeichert.")
if not a.ohne_netz:
    try:
        n = date.fromisoformat(json.loads(hole("https://raw.githubusercontent.com/Engelbartjp/kogei-koyomi/main/data/events.json"))["meta"]["next_update"])
        if tag > n: f.append(f"Japan: Das für den {tt(n)} geplante Update fehlt.")
    except Exception as e: f.append(f"Japan: Kalenderdaten nicht lesbar ({e}).")
    for name, u in (("Deutschland", "https://calendar.craftkai.com/deutschland/"), ("Japan", "https://calendar.craftkai.com/")):
        try: hole(u)
        except Exception as e: f.append(f"{name}: Die Seite {u} ist nicht erreichbar ({e}).")
print("\n".join("- " + x for x in f) if f else "Alles in Ordnung."); sys.exit(bool(f))

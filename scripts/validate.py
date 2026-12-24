#!/usr/bin/env python3
"""Validate data/events.json for the KOYOMI Japan event calendar.

Usage:  python3 scripts/validate.py [path/to/events.json]
Exit code 0 = ok, 1 = errors found. Only uses the standard library.
"""
import json
import re
import sys
from datetime import date

CATEGORIES = {"business", "culture", "art", "film", "stage", "pop", "food",
              "market", "nature", "community"}
SCALES = {"major", "medium", "small"}
DATE_STATUS = {"confirmed", "tentative", "month", "season", "until"}
DASHES = re.compile("[–—―]")  # en dash, em dash, horizontal bar
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")

errors, warnings = [], []


PORTALS = ("messen.de/", "tradefairdates.", "musicofourdesire.", "rausgegangen.", "eventbrite.", "allevents.in",
           "con-finder.", "nekodanshi.", "nerdvents.", "bandsintown.", "songkick.", "jrocknews.", "mvp.de/")


def err(msg):
    errors.append(msg)


def warn(msg):
    warnings.append(msg)


def parse_date(value, where):
    if not isinstance(value, str) or not ISO.match(value):
        err(f"{where}: date '{value}' is not YYYY-MM-DD")
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        err(f"{where}: invalid date '{value}'")
        return None


def check_text(obj, where, required=True):
    if obj is None:
        if required:
            err(f"{where}: missing")
        return
    if not isinstance(obj, dict):
        err(f"{where}: must be an object with 'ja', 'de' and 'en'")
        return
    for lang in ("ja", "de", "en"):
        text = obj.get(lang)
        if not text or not isinstance(text, str):
            err(f"{where}.{lang}: missing or empty")
        elif DASHES.search(text):
            err(f"{where}.{lang}: contains a dash character (– — ―); rephrase without it")


def check_url(url, where):
    if not isinstance(url, str) or not url.startswith("https://"):
        err(f"{where}: url must start with https://")


def main(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except Exception as exc:  # noqa: BLE001
        print(f"FATAL: cannot read JSON: {exc}")
        return 1

    for key in ("meta", "highlights", "events", "radar", "permanent"):
        if key not in data:
            err(f"top-level key '{key}' missing")

    meta = data.get("meta", {})
    if "updated" not in meta:
        err("meta.updated missing")

    ids = set()
    events_by_id = {}
    for i, ev in enumerate(data.get("events", [])):
        where = f"events[{i}] ({ev.get('id', '?')})"
        eid = ev.get("id")
        if not eid or not re.match(r"^[a-z0-9][a-z0-9-]*$", eid):
            err(f"{where}: id must be lowercase kebab-case")
        if eid in ids:
            err(f"{where}: duplicate id")
        ids.add(eid)
        events_by_id[eid] = ev
        check_text(ev.get("title"), f"{where}.title")
        check_text(ev.get("summary"), f"{where}.summary")
        for opt in ("time", "price", "season_label"):
            if opt in ev:
                check_text(ev[opt], f"{where}.{opt}")
        start = parse_date(ev.get("start"), f"{where}.start")
        end = parse_date(ev.get("end"), f"{where}.end")
        if start and end and end < start:
            err(f"{where}: end before start")
        if start and end and (end - start).days > 400:
            warn(f"{where}: runs longer than 400 days, consider 'permanent'")
        if ev.get("date_status") not in DATE_STATUS:
            err(f"{where}: date_status must be one of {sorted(DATE_STATUS)}")
        if ev.get("date_status") == "season" and "season_label" not in ev:
            err(f"{where}: season events need season_label")
        if ev.get("category") not in CATEGORIES:
            err(f"{where}: category must be one of {sorted(CATEGORIES)}")
        if ev.get("scale") not in SCALES:
            err(f"{where}: scale must be one of {sorted(SCALES)}")
        if ev.get("japan") not in (1, 2, 3):
            err(f"{where}: japan must be 1, 2 or 3")
        if not ev.get("city"):
            err(f"{where}: city missing")
        if not ev.get("venue"):
            err(f"{where}: venue missing")
        check_url(ev.get("url"), where)
        parse_date(ev.get("last_checked"), f"{where}.last_checked")
        for field in ("venue", "address", "city", "district", "organizer"):
            if isinstance(ev.get(field), str) and DASHES.search(ev[field]):
                err(f"{where}.{field}: contains a dash character")
        # optional fields
        if "parent" in ev and not (isinstance(ev["parent"], str) and ev["parent"]):
            err(f"{where}.parent: must be an event id")
        if "tags" in ev and not (isinstance(ev["tags"], list) and all(isinstance(t, str) for t in ev["tags"])):
            err(f"{where}.tags: must be a list of strings")
        if "sources" in ev:
            if not isinstance(ev["sources"], list):
                err(f"{where}.sources: must be a list of https URLs")
            else:
                for u in ev["sources"]:
                    check_url(u, f"{where}.sources")
        if ev.get("status") not in (None, "cancelled", "postponed", "sold_out"):
            err(f"{where}.status: must be cancelled, postponed or sold_out if set")

    for wk, hl in data.get("highlights", {}).items():
        where = f"highlights[{wk}]"
        d = parse_date(wk, where)
        if d and d.weekday() != 0:
            err(f"{where}: key must be a Monday")
        b = hl.get("berlin")
        g = hl.get("germany", [])
        if b and b not in events_by_id:
            err(f"{where}: berlin id '{b}' not in events")
        elif b and events_by_id[b].get("city") != "Berlin":
            err(f"{where}: berlin highlight '{b}' is not in Berlin")
        if not isinstance(g, list) or len(g) > 2:
            err(f"{where}: germany must be a list of at most 2 ids")
        for gid in g if isinstance(g, list) else []:
            if gid not in events_by_id:
                err(f"{where}: germany id '{gid}' not in events")
            elif events_by_id[gid].get("city") == "Berlin":
                err(f"{where}: germany highlight '{gid}' must be outside Berlin")
        if "note" in hl:
            check_text(hl["note"], f"{where}.note")
        # the highlight must actually take place in that week
        if d:
            from datetime import timedelta
            week_end = d + timedelta(days=6)
            for hid in ([b] if b else []) + (g if isinstance(g, list) else []):
                ev = events_by_id.get(hid)
                if not ev:
                    continue
                try:
                    s = date.fromisoformat(ev["start"])
                    e = date.fromisoformat(ev["end"])
                except Exception:  # noqa: BLE001
                    continue
                if e < d or s > week_end:
                    err(f"{where}: '{hid}' does not run in that week")

    for i, r in enumerate(data.get("radar", [])):
        where = f"radar[{i}] ({r.get('id', '?')})"
        if r.get("id") in ids:
            err(f"{where}: id also used in events")
        check_text(r.get("title"), f"{where}.title")
        check_text(r.get("hint"), f"{where}.hint")
        check_url(r.get("url"), where)
        if r.get("category") not in CATEGORIES:
            err(f"{where}: bad category")
        # Radar-Regeln 2 und 3 (AGENT.md, "Radar: fünf Regeln")
        if (r.get("japan") or 0) < 2:
            err(f"{where}: radar needs japan 2 or 3")
        if any(h in str(r.get("url", "")) for h in PORTALS):
            err(f"{where}: portal is not a valid radar source")

    for i, p in enumerate(data.get("permanent", [])):
        where = f"permanent[{i}] ({p.get('id', '?')})"
        check_text(p.get("title"), f"{where}.title")
        check_text(p.get("summary"), f"{where}.summary")
        check_url(p.get("url"), where)

    for ev in data.get("events", []):
        p = ev.get("parent")
        if p and p not in events_by_id:
            warn(f"events ({ev.get('id')}): parent '{p}' not in events (archived?)")

    n_ev = len(data.get("events", []))
    n_berlin = sum(1 for e in data.get("events", []) if e.get("city") == "Berlin")
    for w in warnings:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    print(f"{n_ev} events ({n_berlin} in Berlin), {len(data.get('radar', []))} radar, "
          f"{len(data.get('permanent', []))} permanent, {len(data.get('highlights', {}))} highlight weeks")
    print("OK" if not errors else f"FAILED with {len(errors)} error(s)")
    return 0 if not errors else 1


def redaktion_und_protokoll():
    """Eingriffe der Redaktion angewendet und jede Änderung dokumentiert? (scripts/redaktion.py, scripts/protokoll.py)"""
    import pathlib, subprocess, sys as _s
    q = pathlib.Path(__file__).resolve().parent; bad = 0
    for f in (["redaktion.py", "--pruefen"], ["protokoll.py", "--pruefen"], ["liste.py", "--pruefen"], ["offen.py", "pruefen"]):
        r = subprocess.run([_s.executable, str(q / f[0]), f[1]], capture_output=True, text=True)
        if r.returncode: print(r.stdout.strip() or r.stderr.strip()); bad += 1
    return bad


if __name__ == "__main__":
    if len(sys.argv) == 1 and redaktion_und_protokoll():
        print("FAILED: Redaktion, Protokoll, Terminliste oder Offen-Liste")
        sys.exit(1)
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "data/events.json"))

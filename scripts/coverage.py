#!/usr/bin/env python3
"""Coverage check for the KOYOMI agent. Which source, item and event is due is decided here and only here.

Makes sure nothing slips through: every source in data/sources.json was checked
within its cadence, every item in data/watchlist.json is resolved, and a run log
for the run date exists.

Usage:
    python3 scripts/coverage.py --today 2026-12-14     # full check before publishing
    python3 scripts/coverage.py --due --today 2026-12-14  # list what is due (start of run)
    python3 scripts/coverage.py --schema-only           # structure only (CI)
Exit code 0 = ok, 1 = gaps found. Standard library only.
"""
import argparse
import json
import pathlib
import re
import sys
from datetime import date, timedelta

ROOT = pathlib.Path(__file__).resolve().parent.parent
CADENCE_DAYS = {"weekly": 6, "biweekly": 13, "monthly": 27}
MONTHLY_DAY = {1: 2, 2: 9, 3: 16, 4: 23}  # monatliche Quellen: vier Gruppen, je Gruppe ein fester Tag im Monat, ab dem sie fällig sind
MONTHLY_MIN_GAP = 10                      # kurz vor ihrem Tag geprüft: erst im Monat darauf wieder
SOURCE_STATUS = {"new_found", "no_new", "unreachable", "moved"}
KINDS = {"festival", "convention", "konferenz", "messe", "messeauftritt", "markt",
         "reihe", "natur", "artist", "social", "sonstiges"}
ITEM_STATUS = re.compile(r"^(event|radar):[a-z0-9][a-z0-9-]*$|^none:.+$|^open$")
WATCH_DAYS = 14
WATCH_DAYS_SLOW = 27                      # Künstler und Conventions: alle vier Wochen
SLOW_KINDS = {"artist", "convention"}
NEAR_DAYS = 28                            # naher Termin: beginnt in den nächsten vier Wochen oder läuft
NEAR_CHECK_DAYS = 6                       # naher Termin: in jedem Lauf prüfen (auch bei Läufen außer der Reihe)
EVENT_CHECK_DAYS = 27                     # spätere Termine: einmal im Monat prüfen
DASHES = re.compile("[–—―]")


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def parse(d):
    try:
        return date.fromisoformat(d) if d else None
    except ValueError:
        return None


def is_near(ev, today):
    """Event is running or starts within NEAR_DAYS."""
    start, end = parse(ev.get("start")), parse(ev.get("end"))
    return bool(start and end and end >= today and start <= today + timedelta(days=NEAR_DAYS))


def source_due(s, today):
    """True if the source has to be checked. Monthly sources wait for the day of their group, so they do not all fall due at once."""
    lc = parse(s.get("last_checked"))
    if not lc:
        return True
    day = MONTHLY_DAY.get(s.get("gruppe")) if s.get("cadence") == "monthly" else None
    if not day:
        return (today - lc).days > CADENCE_DAYS.get(s.get("cadence"), 6)
    slot = today.replace(day=day)
    if slot > today:
        slot = (today.replace(day=1) - timedelta(days=1)).replace(day=day)
    return (slot - lc).days > MONTHLY_MIN_GAP


def watch_last(it, events, radar):
    """Checking the event or radar entry at its source counts for the watchlist item too."""
    kind, _, ref = str(it.get("status") or "").partition(":")
    linked = events.get(ref) if kind == "event" else radar.get(ref) if kind == "radar" else None
    dates = [d for d in (parse(it.get("last_checked")), parse((linked or {}).get("last_checked"))) if d]
    return max(dates) if dates else None


def watch_limit(it, events, today):
    kind, _, ref = str(it.get("status") or "").partition(":")
    ev = events.get(ref) if kind == "event" else None
    if ev and is_near(ev, today):
        return NEAR_CHECK_DAYS
    if it.get("kind") in SLOW_KINDS or (ev and ev.get("date_status") == "confirmed"):
        return WATCH_DAYS_SLOW            # bestätigter späterer Termin: läuft über die monatliche Terminprüfung mit
    return WATCH_DAYS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--today")
    ap.add_argument("--schema-only", action="store_true")
    ap.add_argument("--due", action="store_true")
    a = ap.parse_args()
    today = date.fromisoformat(a.today) if a.today else date.today()

    errors, gaps, notes = [], [], []
    sources = load(ROOT / "data" / "sources.json").get("sources", [])
    items = load(ROOT / "data" / "watchlist.json").get("items", [])
    data = load(ROOT / "data" / "events.json")
    events = {e["id"]: e for e in data.get("events", [])}
    radar = {r["id"]: r for r in data.get("radar", [])}
    archived = set()
    for p in (ROOT / "data" / "archive").glob("*.json"):
        archived |= {e["id"] for e in load(p).get("events", [])}

    # ---- sources
    for r in data.get("radar", []):  # Radar-Regel 5: Verfall vier Wochen vor dem üblichen Monat
        m = re.match(r"^(\d{4})-(\d\d)$", str(r.get("expected") or ""))
        if m and today >= date(int(m[1]), int(m[2]), 1) - timedelta(days=28):
            gaps.append(f"radar expired: {r['id']} (confirm the date or remove it)")
    seen = set()
    for s in sources:
        sid = s.get("id", "?")
        if sid in seen:
            errors.append(f"source {sid}: duplicate id")
        seen.add(sid)
        if s.get("cadence") not in CADENCE_DAYS:
            errors.append(f"source {sid}: cadence must be one of {sorted(CADENCE_DAYS)}")
        if not s.get("url") and not s.get("query"):
            errors.append(f"source {sid}: needs url or query")
        st = s.get("last_status")
        if st is not None and st not in SOURCE_STATUS:
            errors.append(f"source {sid}: last_status must be one of {sorted(SOURCE_STATUS)}")
        if s.get("last_checked") and not parse(s["last_checked"]):
            errors.append(f"source {sid}: last_checked not YYYY-MM-DD")
        if a.schema_only:
            continue
        if s.get("cadence") == "monthly" and s.get("gruppe") not in MONTHLY_DAY:
            errors.append(f"source {sid}: monthly sources need gruppe 1, 2, 3 or 4")
        if source_due(s, today):
            gaps.append(f"source due: {sid} ({s.get('cadence')}, last {s.get('last_checked')}) {s.get('name')}")
        if st == "unreachable" and s.get("unreachable_since"):
            us = parse(s["unreachable_since"])
            if us and (today - us).days >= 21:
                notes.append(f"source {sid} unreachable since {us}: find a replacement or new URL")

    # ---- watchlist
    seen = set()
    open_items = 0
    for it in items:
        iid = it.get("id", "?")
        if iid in seen:
            errors.append(f"watch {iid}: duplicate id")
        seen.add(iid)
        if it.get("kind") not in KINDS:
            errors.append(f"watch {iid}: kind must be one of {sorted(KINDS)}")
        status = it.get("status", "")
        if not ITEM_STATUS.match(status or ""):
            errors.append(f"watch {iid}: bad status '{status}'")
            continue
        for field in ("name", "note", "status"):
            if isinstance(it.get(field), str) and DASHES.search(it[field]):
                errors.append(f"watch {iid}.{field}: contains a dash character")
        if a.schema_only:
            continue
        kind, _, ref = status.partition(":")
        if status == "open":
            open_items += 1
            gaps.append(f"watch open: {iid} ({it.get('name')})")
        elif kind == "event":
            ev = events.get(ref)
            if not ev:
                if ref in archived:
                    gaps.append(f"watch {iid}: {ref} is archived, find the next edition (event or radar)")
                else:
                    errors.append(f"watch {iid}: event '{ref}' not found")
            else:
                end = parse(ev.get("end"))
                if end and end < today:
                    gaps.append(f"watch {iid}: {ref} is over, find the next edition (event or radar)")
        elif kind == "radar" and ref not in radar:
            if ref in events:
                gaps.append(f"watch {iid}: {ref} moved to events, set status event:{ref}")
            else:
                errors.append(f"watch {iid}: radar '{ref}' not found")
        lc = watch_last(it, events, radar)
        limit = watch_limit(it, events, today)
        if status != "open" and (not lc or (today - lc).days > limit):
            gaps.append(f"watch stale: {iid} (last {lc})")

    # ---- events: due for re-checking (work list only, does not block)
    due_events = []
    for ev in sorted(events.values(), key=lambda e: e.get("start") or ""):
        end, lc = parse(ev.get("end")), parse(ev.get("last_checked"))
        if not end or end < today:
            continue
        near = is_near(ev, today)
        if not lc or (today - lc).days > (NEAR_CHECK_DAYS if near else EVENT_CHECK_DAYS):
            due_events.append(f"{'nah' if near else 'später'}: {ev['id']} "
                              f"({ev.get('start')}, last {ev.get('last_checked')})")

    # ---- events: parent references
    for ev in events.values():
        p = ev.get("parent")
        if p and p not in events and p not in archived:
            errors.append(f"event {ev['id']}: parent '{p}' not found")

    # ---- run log
    if not a.schema_only and not a.due:
        log = ROOT / "data" / "runs" / f"{today.isoformat()}.md"
        if not log.exists():
            gaps.append(f"run log missing: data/runs/{today.isoformat()}.md")
        else:
            txt = log.read_text(encoding="utf-8")
            for head in ("## Abdeckung", "## Suchanfragen", "## Kandidaten", "## Verworfen"):
                if head not in txt:
                    gaps.append(f"run log: section '{head}' missing")
            if DASHES.search(txt):
                notes.append("run log contains dash characters (allowed in the log, but avoid them)")

    checked = sum(1 for s in sources if not source_due(s, today))
    for e in errors:
        print("ERROR", e)
    for g in gaps:
        print("GAP  ", g)
    if a.due:
        for ev in due_events:
            print("EVENT", ev)
    for n in notes:
        print("NOTE ", n)
    if a.schema_only:
        print(f"{len(sources)} sources, {len(items)} watchlist items")
        print("OK" if not errors else f"FAILED with {len(errors)} error(s)")
        return 0 if not errors else 1
    print(f"Quellen im Rhythmus geprüft: {checked}/{len(sources)}, "
          f"Stammliste offen: {open_items}/{len(items)}, Termine nachzuprüfen: {len(due_events)}, Lücken: {len(gaps)}")
    if a.due:
        return 0 if not errors else 1
    print("OK" if not errors and not gaps else f"FAILED with {len(errors)} error(s), {len(gaps)} gap(s)")
    return 0 if not errors and not gaps else 1


if __name__ == "__main__":
    sys.exit(main())

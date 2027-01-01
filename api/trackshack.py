"""runDisney finish times from Track Shack, the race timer. These are the site's own JSON endpoints, not a
published API, so any of it can change: every failure becomes a message, never a crash."""

import json
import os
import ssl
import urllib.parse
import urllib.request
from datetime import date

from utils import debug
from utils.race_results import WEEKENDS, result_key

SITE = "https://www.trackshackresults.com"
HEADERS = {"User-Agent": "results-lookup"}
TIMEOUT_S = 15
SYSTEM_CERTS = "/etc/ssl/cert.pem"  # a Mac's python.org Python doesn't read it by itself


def get(path, **query):
    """The JSON at one of the site's endpoints."""
    url = SITE + path + ("?" + urllib.parse.urlencode(query) if query else "")
    context = ssl.create_default_context()
    if os.path.exists(SYSTEM_CERTS):
        context.load_verify_locations(SYSTEM_CERTS)
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=TIMEOUT_S, context=context) as response:
        return json.load(response)


LABELS = {"Half Marathon": "Half marathon"}
KEYS = {"Half Marathon": "half"}


def _races(rows):
    """((key, label, date), ...) for one weekend's directory rows, in the order they're run. The key is the distance
    ("5k", "half"), with the date added if a weekend has the distance twice."""
    races, used = [], set()
    for row in sorted(rows, key=lambda r: str(r.get("date"))):
        try:
            day = date.fromisoformat(str(row["date"]))
        except (KeyError, ValueError):
            continue
        distance = str(row.get("distance") or "")
        if not distance or distance == "Distance pending":
            distance = str(row.get("name") or "Race")
        key = KEYS.get(distance) or "-".join(distance.casefold().split())
        if key in used:
            key = f"{key}-{day.isoformat()}"
        used.add(key)
        races.append((key, LABELS.get(distance, distance), day))
    return tuple(races)


def fetch_weekends():
    """Every weekend Track Shack lists, oldest first, as utils.race_results.WEEKENDS' entries. Raises OSError,
    ValueError, TypeError, KeyError or AttributeError when the site can't be read."""
    rows: dict[tuple, list] = {}
    for row in get("/api/directory"):
        rows.setdefault((row.get("weekendCode"), str(row.get("weekendYear"))), []).append(row)
    weekends = []
    for entry in get("/api/weekends"):
        code, year = str(entry["code"]), str(entry["year"])
        races = _races(rows.get((code, year), []))
        if races and year.isdigit():
            name = f"{str(entry['name']).removeprefix('WDW ')} {year}"
            ids = {str(r.get("date")): str(r["id"]) for r in rows[code, year] if r.get("id")}
            weekend = {"key": f"{code}-{year}", "code": code, "year": int(year), "name": name, "races": races}
            weekends.append(weekend | {"ids": ids})
    if not weekends:
        raise ValueError("no weekends listed")
    return tuple(sorted(weekends, key=lambda w: w["races"][0][2]))


def _race_ids(weekend):
    """{race date as "2027-01-07": Track Shack's id} for a weekend."""
    ids = {}
    for race in get("/api/directory", code=weekend["code"], year=weekend["year"]):
        same = race.get("weekendCode") == weekend["code"] and str(race.get("weekendYear")) == str(weekend["year"])
        if same and race.get("id") and race.get("date"):
            ids[str(race["date"])] = str(race["id"])
    return ids


def _matches(rows, name, bib):
    field, wanted = ("bib", bib) if bib else ("name", name.casefold())
    return [r for r in rows if isinstance(r, dict) and str(r.get(field, "")).casefold() == wanted]


def _due(data, weekend, today):
    """[(result key, what to call it, name, bib, race date)] for a weekend's ticked, run, unsaved races."""
    due = []
    for runner in data["runners"]:
        entry = runner["weekends"].get(weekend["key"])
        for race_key, label, day in weekend["races"]:
            key = result_key(runner["name"], weekend["key"], race_key)
            if not entry or race_key not in entry["races"] or key in data["results"]:
                continue
            what = f"{runner['name']}, {weekend['name']} {label}"
            if day <= today:  # a race still to come is ticked ahead of time: nothing to look up or say
                due.append((key, what, runner["name"], entry["bibs"].get(race_key, "").strip(), day.isoformat()))
    return due


def _result(row):
    """What's kept of a finisher's row: the times and places, with anything missing left empty."""
    splits = row.get("splits") if isinstance(row.get("splits"), list) else []
    return {
        "time": str(row["net"]),
        "clock": str(row.get("clock") or ""),
        "bib": str(row.get("bib") or ""),
        "place": row.get("place"),
        "division": str(row.get("division") or "").strip("* "),
        "division_place": row.get("divisionPlace"),
        "splits": [
            {"label": str(s["label"]), "time": str(s["time"])}
            for s in splits
            if isinstance(s, dict) and s.get("label") and s.get("time")
        ],
    }


def _finishers(race_id, known, division=""):
    """How many finished the race, or one division of it (None if that can't be read), asked once each: a name
    search's total only counts its own matches. known: {(race id, division): the answer} so far."""
    if (race_id, division) not in known:
        wanted = {"division": division} if division else {}
        try:
            total = get("/api/results/" + urllib.parse.quote(race_id), q="", page=1, **wanted)["total"]
            known[race_id, division] = total if isinstance(total, int) and total > 0 else None
        except (OSError, ValueError, KeyError, TypeError) as e:
            debug.warning(f"Race results: can't count the finishers: {e}")
            known[race_id, division] = None
    return known[race_id, division]


def _counts(race_id, division, known):
    """How many the two places are out of. division is the site's own spelling: its award divisions are
    wrapped in asterisks, and it counts nobody without them."""
    return {
        "finishers": _finishers(race_id, known),
        "division_finishers": _finishers(race_id, known, division) if division else None,
    }


def _people(rows):
    """Who matched, for the page to offer: those with a time and a bib to pick them by. Not saved."""
    return [
        {
            "bib": str(row["bib"]),
            "time": str(row["net"]),
            "division": str(row.get("division") or "").strip("* "),
            "city": str(row.get("city") or ""),
        }
        for row in rows
        if row.get("bib") and row.get("net")
    ]


def _look_up(race_id, name, bib, what, known):
    """(the runner's result or None, the message when there isn't one, who to pick from when several match)."""
    try:
        matches = _matches(get("/api/results/" + urllib.parse.quote(race_id), q=bib or name, page=1)["rows"], name, bib)
    except (OSError, ValueError, KeyError, TypeError) as e:
        debug.warning(f"Race results: can't read {what}: {e}")
        return None, f"{what}: couldn't read the results.", []
    if len(matches) > 1:
        debug.info(f"Race results: {len(matches)} runners match for {what}")
        return None, f"{what}: more than one runner matches, so pick yours below.", _people(matches)
    if not matches or not matches[0].get("net"):
        return None, f"{what}: no time found.", []
    row = matches[0]
    counts = _counts(race_id, str(row.get("division") or "").strip(), known)
    return _result(row) | counts, None, []


def fetch_results(data, today, weekends=WEEKENDS, choices=None):
    """Look up every ticked race that has been run and has no saved time. data is utils.race_results.load_results'.
    Returns ({result key: result} found now, [messages for the person]). choices, when given a dict, is filled with
    {result key: _people} for the races where several runners matched."""
    found: dict[str, dict] = {}
    messages: list[str] = []
    finishers: dict[tuple, int | None] = {}
    for weekend in weekends:
        due = _due(data, weekend, today)
        if not due:
            continue
        try:
            # The kept list has each race's id; only a race it lacks one for is worth downloading the directory again.
            ids = weekend.get("ids", {})
            if any(day not in ids for *_, day in due):
                ids = _race_ids(weekend)
        except (OSError, ValueError, AttributeError, TypeError) as e:
            debug.warning(f"Race results: can't list {weekend['name']}: {e}")
            messages.append(f"{weekend['name']}: couldn't reach Track Shack.")
            continue
        for key, what, name, bib, day in due:
            if day not in ids:
                messages.append(f"{what}: no results posted yet.")
                continue
            result, message, people = _look_up(ids[day], name, bib, what, finishers)
            if people and choices is not None:
                choices[key] = people
            if result:
                found[key] = result
            else:
                messages.append(message)
    return found, messages

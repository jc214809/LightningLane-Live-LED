"""runDisney finish times from Track Shack, the race timer. These are the site's own JSON endpoints, not a
published API, so any of it can change: every failure becomes a message, never a crash."""

import json
import os
import ssl
import urllib.parse
import urllib.request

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


def _due(data, weekend, today, messages):
    """[(result key, what to call it, name, bib, race date)] for a weekend's ticked, run, unsaved races."""
    due = []
    for runner in data["runners"]:
        entry = runner["weekends"].get(weekend["key"])
        for race_key, label, day in weekend["races"]:
            key = result_key(runner["name"], weekend["key"], race_key)
            if not entry or race_key not in entry["races"] or key in data["results"]:
                continue
            what = f"{runner['name']}, {weekend['name']} {label}"
            if day > today:
                messages.append(f"{what}: not run yet.")
            else:
                due.append((key, what, runner["name"], entry["bib"].strip(), day.isoformat()))
    return due


def _look_up(race_id, name, bib, what):
    """(the runner's result or None, the message when there isn't one)."""
    try:
        matches = _matches(get("/api/results/" + urllib.parse.quote(race_id), q=bib or name, page=1)["rows"], name, bib)
    except (OSError, ValueError, KeyError, TypeError) as e:
        debug.warning(f"Race results: can't read {what}: {e}")
        return None, f"{what}: couldn't read the results."
    if len(matches) > 1:
        return None, f"{what}: more than one runner matches, so enter their bib number."
    if not matches or not matches[0].get("net"):
        return None, f"{what}: no time found."
    row = matches[0]
    return {"time": str(row["net"]), "bib": str(row.get("bib", "")), "place": row.get("place")}, None


def fetch_results(data, today):
    """Look up every ticked race that has been run and has no saved time. data is utils.race_results.load_results'.
    Returns ({result key: result} found now, [messages for the person])."""
    found: dict[str, dict] = {}
    messages: list[str] = []
    for weekend in WEEKENDS:
        due = _due(data, weekend, today, messages)
        if not due:
            continue
        try:
            ids = _race_ids(weekend)
        except (OSError, ValueError, AttributeError, TypeError) as e:
            debug.warning(f"Race results: can't list {weekend['name']}: {e}")
            messages.append(f"{weekend['name']}: couldn't reach Track Shack.")
            continue
        for key, what, name, bib, day in due:
            if day not in ids:
                messages.append(f"{what}: no results posted yet.")
                continue
            result, message = _look_up(ids[day], name, bib, what)
            if result:
                found[key] = result
            else:
                messages.append(message)
    return found, messages

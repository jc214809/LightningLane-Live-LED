"""Race results the board was asked to follow: race_results.json beside config.json, written by the settings
page. It holds the runners, the races each one ran, the times found so far and how long to show them. Plain data,
so the settings service and the board can both read it; the lookup itself is api/trackshack.py.

    {"days": 7,
     "runners": [{"name": "First Last", "weekends": {"wd-2026": {"races": ["5k"], "bibs": {"5k": "123"}}}}],
     "results": {"first last|wd-2026|5k": {"time": "51:15", "clock": "53:02", "bib": "123", "place": 7,
                                         "division": "...", "division_place": 2,
                                         "splits": [{"label": "3 Mile", "time": "29:10"}]}}}
"""

import json
from datetime import date, datetime, timedelta

from utils import debug

RESULTS_FILE = "race_results.json"
WEEKENDS_FILE = "race_weekends.json"  # Track Shack's list, as api/trackshack.py last downloaded it
DEFAULT_DAYS = 7
MAX_DAYS = 365
CHECK_S = 900  # race day: how often the board looks for today's times
FROM_HOUR = 6  # nothing is posted before the first race starts

# The weekends to offer until Track Shack's list has been downloaded (load_weekends). Nothing needs adding here: the
# downloaded list replaces it. "code" and "year" are Track Shack's; a race is matched there by its date.
WEEKENDS = (
    {
        "key": "wd-2026",
        "code": "wd",
        "year": 2026,
        "name": "Wine & Dine 2026",
        "races": (
            ("5k", "5K", date(2026, 10, 23)),
            ("10k", "10K", date(2026, 10, 24)),
            ("half", "Half marathon", date(2026, 10, 25)),
        ),
    },
    {
        "key": "wdw-2027",
        "code": "wdw",
        "year": 2027,
        "name": "Marathon Weekend 2027",
        "races": (
            ("5k", "5K", date(2027, 1, 7)),
            ("10k", "10K", date(2027, 1, 8)),
            ("half", "Half marathon", date(2027, 1, 9)),
            ("marathon", "Marathon", date(2027, 1, 10)),
        ),
    },
)


def result_key(name, weekend_key, race_key):
    return f"{name.casefold()}|{weekend_key}|{race_key}"


def recent_results(data, weekends, today):
    """The saved results to put on the board: ticked races run in the last data["days"] days, oldest first, each as
    {"name", "weekend" (Track Shack's code), "weekend_name", "race", "label", "day", "result"}."""
    oldest = today - timedelta(days=data["days"])
    shown = []
    for weekend in weekends:
        for race_key, label, day in weekend["races"]:
            if not oldest <= day <= today:
                continue
            for runner in data["runners"]:
                entry = runner["weekends"].get(weekend["key"])
                result = data["results"].get(result_key(runner["name"], weekend["key"], race_key))
                if result and entry and race_key in entry["races"]:
                    item = {"name": runner["name"], "weekend": weekend["code"], "race": race_key, "label": label}
                    item["weekend_name"] = weekend["name"]
                    shown.append(item | {"day": day, "result": result})
    return sorted(shown, key=lambda item: item["day"])


def _ticked(data, weekends):
    """(the race's day, its weekend's name, its label, whether its time is saved) for every runner's ticked race."""
    for runner in data["runners"]:
        for weekend in weekends:
            entry = runner["weekends"].get(weekend["key"])
            for race_key, label, day in weekend["races"] if entry else ():
                if race_key in entry["races"]:
                    saved = result_key(runner["name"], weekend["key"], race_key) in data["results"]
                    yield day, weekend["name"], label, saved


def _checked_at(data, today):
    """ " Last checked 9:15 AM." for a check made today, else ""."""
    try:
        when = datetime.fromisoformat(data["checked"])
    except ValueError:
        return ""
    return f" Last checked {when:%I:%M %p}.".replace(" 0", " ") if when.date() == today else ""


def search_status(data, weekends, now):
    """(kind, sentence) saying what the race-day search is doing: kind is "searching", "done" or "idle"."""
    if not data["auto"]:
        return "idle", "Automatic search is off. Press Fetch times to look."
    races = list(_ticked(data, weekends))
    if not races:
        return "idle", "Tick a runner's race to have the board look for it."
    today = now.date()
    todays = [saved for day, _, _, saved in races if day == today]
    if todays and all(todays):
        return "done", "All of today's times are found."
    if todays:
        found = f"{sum(todays)} of {len(todays)} found today"
        if now.hour < FROM_HOUR:
            return "idle", f"Searching starts at {FROM_HOUR} AM today."
        return "searching", f"Searching: {found}.{_checked_at(data, today)}"
    upcoming = sorted((day, weekend, label) for day, weekend, label, saved in races if day > today and not saved)
    if upcoming:
        day, weekend, label = upcoming[0]
        return "idle", f"Next search: {day:%a %b} {day.day} from {FROM_HOUR} AM ({weekend} {label})."
    missing = sum(not saved for day, _, _, saved in races if day < today)
    if missing:
        word = "time is" if missing == 1 else "times are"
        return "idle", f"{missing} {word} still missing. Press Fetch times to look."
    return "done", "All races found."


def clean(data):
    """data as the file's keys, with anything malformed left out."""
    data = data if isinstance(data, dict) else {}
    days = data.get("days")
    if not isinstance(days, int) or isinstance(days, bool) or not 1 <= days <= MAX_DAYS:
        days = DEFAULT_DAYS
    runners = []
    for runner in data.get("runners") if isinstance(data.get("runners"), list) else []:
        if not isinstance(runner, dict) or not isinstance(runner.get("name"), str) or not runner["name"].strip():
            continue
        weekends = runner.get("weekends") if isinstance(runner.get("weekends"), dict) else {}
        kept = {}
        for key, entry in weekends.items():
            if isinstance(entry, dict) and isinstance(entry.get("races"), list):
                races = [r for r in entry["races"] if isinstance(r, str)]
                bibs = entry.get("bibs") if isinstance(entry.get("bibs"), dict) else {}
                kept[key] = {"races": races, "bibs": {r: str(b) for r, b in bibs.items() if b}}
        runners.append({"name": runner["name"].strip(), "weekends": kept})
    results = data.get("results") if isinstance(data.get("results"), dict) else {}
    results = {k: v for k, v in results.items() if isinstance(v, dict) and isinstance(v.get("time"), str)}
    notified = data.get("notified") if isinstance(data.get("notified"), list) else []
    return {
        "days": days,
        "runners": runners,
        "results": results,
        "notify": data.get("notify") is True,  # Pushover on race day, when several runners have a name
        "notified": [k for k in notified if isinstance(k, str)],  # the races already told about
        "auto": data.get("auto") is not False,  # the race-day search, on unless switched off
        "checked": data["checked"] if isinstance(data.get("checked"), str) else "",  # its last look
    }


def load_results(path=RESULTS_FILE):
    """The cleaned file; empty when it's missing, and empty with a warning when it can't be read."""
    try:
        with open(path, encoding="utf-8") as f:
            return clean(json.load(f))
    except FileNotFoundError:
        return clean({})
    except (OSError, ValueError) as e:
        debug.warning(f"Can't read {path}, using no runners: {e}")
        return clean({})


def _weekend_from(entry):
    races = tuple((str(key), str(label), date.fromisoformat(day)) for key, label, day in entry["races"])
    if not races:
        raise ValueError("no races")
    ids = {str(day): str(race_id) for day, race_id in entry.get("ids", {}).items()}
    return {k: str(entry[k]) for k in ("key", "code", "name")} | {
        "year": int(entry["year"]),
        "races": races,
        "ids": ids,
    }


def weekends_to_json(weekends):
    return [w | {"races": [[key, label, day.isoformat()] for key, label, day in w["races"]]} for w in weekends]


def load_weekends(path):
    """(the weekends, oldest first; when they were downloaded, in epoch seconds). The built-in two and 0 when there's
    no downloaded list, or it can't be read."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        weekends = tuple(_weekend_from(entry) for entry in data["weekends"])
        fetched = float(data["fetched"])
    except FileNotFoundError:
        return WEEKENDS, 0.0
    except (OSError, ValueError, KeyError, TypeError) as e:
        debug.warning(f"Can't read {path}, using the built-in weekends: {e}")
        return WEEKENDS, 0.0
    return (weekends, fetched) if weekends else (WEEKENDS, 0.0)

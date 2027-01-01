"""Race results the board was asked to follow: race_results.json beside config.json, written by the settings
page. It holds the runners, the races each one ran, the times found so far and how long to show them. Plain data,
so the settings service and the board can both read it; the lookup itself is api/trackshack.py.

    {"days": 7,
     "runners": [{"name": "First Last", "weekends": {"wd-2026": {"bib": "", "races": ["5k"]}}}],
     "results": {"first last|wd-2026|5k": {"time": "51:15", "bib": "123", "place": 7}}}
"""

import json
from datetime import date

from utils import debug

RESULTS_FILE = "race_results.json"
DEFAULT_DAYS = 7
MAX_DAYS = 365

# The weekends a runner can tick, newest first. "code" and "year" are Track Shack's; a race is matched there by
# its date. Add a weekend by adding an entry.
WEEKENDS = (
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
)


def result_key(name, weekend_key, race_key):
    return f"{name.casefold()}|{weekend_key}|{race_key}"


def clean(data):
    """data as the file's three keys, with anything malformed left out."""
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
                kept[key] = {"bib": str(entry.get("bib") or ""), "races": races}
        runners.append({"name": runner["name"].strip(), "weekends": kept})
    results = data.get("results") if isinstance(data.get("results"), dict) else {}
    results = {k: v for k, v in results.items() if isinstance(v, dict) and isinstance(v.get("time"), str)}
    return {"days": days, "runners": runners, "results": results}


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

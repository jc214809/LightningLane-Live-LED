"""The race results frame_hashes.py hashes: a full made-up result with each kind of art, and with none."""

from datetime import date

from display.race_results import race_screens

RACE_FIXTURES = {
    "half-penguins": ("wd", "half", "Half marathon"),
    "big-trio": ("wd", "10k", "10K"),
    "marathon": ("wdw", "marathon", "Marathon"),
    "marie": ("wd", "5k", "5K"),
    "pluto": ("wdw", "5k", "5K"),
    "no-art": ("pr", "10k", "10K"),
}
_RESULT = {
    "time": "3:06:35",
    "place": 7226,
    "finishers": 14620,
    "division": "WOMEN -- 35 THROUGH 39",
    "division_place": 819,
    "division_finishers": 1738,
    "splits": [{"label": "3 Mile", "time": "42:32"}, {"label": "7 Mile", "time": "1:37:58"}],
}


def fixture_screens(fixture, height):
    weekend, race, label = RACE_FIXTURES[fixture]
    item = {
        "name": "Alex",
        "weekend": weekend,
        "race": race,
        "label": label,
        "day": date(2026, 10, 25),
        "weekend_name": "Marathon Weekend 2027",
    }
    return race_screens(item | {"result": _RESULT}, height)

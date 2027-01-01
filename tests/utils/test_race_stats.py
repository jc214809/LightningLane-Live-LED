"""The sums behind the race results screens, and which saved results are recent enough to show."""

from datetime import date

import pytest

from utils import race_stats
from utils.race_results import WEEKENDS, clean, recent_results


@pytest.mark.parametrize(
    "text, expected", [("3:06:35", 11195), ("51:15", 3075), ("", None), ("DNF", None), (None, None)]
)
def test_seconds(text, expected):
    assert race_stats.seconds(text) == expected


def test_clock():
    assert race_stats.clock(11195) == "3:06:35"
    assert race_stats.clock(1902) == "31:42"


@pytest.mark.parametrize(
    "label, expected",
    [
        ("Half marathon", 13.1094),
        ("Marathon", 26.2188),
        ("10K", 6.21371),
        ("15K", 9.32057),
        ("7 Mile", 7),
        ("10-mile", 10),
        ("Fun Run", None),
    ],
)
def test_miles(label, expected):
    assert race_stats.miles(label) == (pytest.approx(expected, abs=0.001) if expected else None)


def test_stretches_are_the_gaps_between_running_totals():
    result = {"time": "3:06:35", "splits": [{"label": "3 Mile", "time": "42:32"}, {"label": "15K", "time": "2:10:31"}]}
    stretches = race_stats.stretches(result, race_stats.HALF_MILES)
    assert [name for _, _, name in stretches] == ["3M", "15K", "END"]
    assert stretches[0][1] == pytest.approx(2552 / 3)


def test_stretches_skip_splits_that_do_not_move_forward_or_cannot_be_read():
    result = {
        "time": "1:00:00",
        "splits": [{"label": "3 Mile", "time": "x"}, None, {"label": "20 Mile", "time": "5:00"}],
    }
    assert race_stats.stretches(result, 13.1) == []
    assert race_stats.stretches({"time": "1:00:00", "splits": "junk"}, 13.1) == []


def test_places_and_the_share_beaten():
    assert race_stats.place_of({"place": 1, "finishers": None}, "place", "finishers") == (1, None)
    assert race_stats.place_of({"place": "1st"}, "place", "finishers") is None
    assert race_stats.beaten_percent({"place": 7226, "finishers": 14620}) == 51
    assert race_stats.beaten_percent({"place": 1, "finishers": 13314}) == 99
    assert race_stats.beaten_percent({"place": 5}) is None


@pytest.mark.parametrize(
    "raw, shown",
    [
        ("WOMEN -- 35 THROUGH 39", "W 35-39"),
        ("****MEN -- OPEN****", "MEN OPEN"),
        ("DUO DIVISION", "DUO DIVISION"),
        (None, "DIVISION"),
    ],
)
def test_division_name(raw, shown):
    assert race_stats.division_name(raw) == shown


def test_only_ticked_results_run_in_the_last_days_are_shown():
    data = clean(
        {
            "days": 2,
            "runners": [{"name": "Alex", "weekends": {"wd-2026": {"races": ["5k", "half"]}}}],
            "results": {f"alex|wd-2026|{race}": {"time": "30:00"} for race in ("5k", "10k", "half")},
        }
    )
    shown = recent_results(data, WEEKENDS, date(2026, 10, 25))
    assert [item["race"] for item in shown] == ["5k", "half"]  # 10k isn't ticked
    assert [item["race"] for item in recent_results(data, WEEKENDS, date(2026, 10, 27))] == ["half"]
    assert recent_results(data, WEEKENDS, date(2026, 10, 22)) == []


def test_a_split_at_a_fraction_of_a_mile_keeps_its_name():
    result = {"time": "1:26:59", "splits": [{"label": "3.4 Mile", "time": "46:54"}]}
    assert [name for _, _, name in race_stats.stretches(result, 6.21371)] == ["3.4M", "END"]

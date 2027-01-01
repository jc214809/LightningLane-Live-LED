"""The race results screens: which ones a result gets, that nothing on them overlaps or leaves the board, and that
the board shows one recent result a loop."""

import itertools
import json
from datetime import date

import pytest

import display.race_results as screens
from display.animation.motion import COVER_S, WIPE_S
from display.capture import Capture
from display.race_art import RACE_ART, race_art, tall_race_art

RESULT = {
    "time": "3:06:35",
    "place": 7226,
    "finishers": 14620,
    "division": "WOMEN -- 35 THROUGH 39",
    "division_place": 819,
    "division_finishers": 1738,
    "splits": [
        {"label": "3 Mile", "time": "42:32"},
        {"label": "7 Mile", "time": "1:37:58"},
        {"label": "15K", "time": "2:10:31"},
    ],
}
# The widest of everything: a name of wide letters, five stretches, five-digit places, a long division, a long time.
WIDEST = RESULT | {
    "time": "12:59:59",
    "place": 88888,
    "finishers": 99999,
    "division": "WHEELCHAIR -- WOMEN HAND CYCLE",
    "division_place": 88888,
    "division_finishers": 99999,
    "splits": [{"label": f"{m} Mile", "time": f"{m}:00:00"} for m in (5, 10, 12)]
    + [{"label": "20 Mile", "time": "12:30:00"}],
}


def _item(result=RESULT, race="half", weekend="wd", name="Alex Smith", label="Half marathon"):
    return {"name": name, "weekend": weekend, "race": race, "label": label, "day": date(2026, 10, 25), "result": result}


ITEMS = [
    _item(),
    _item(weekend="pr"),  # no art
    _item(WIDEST, name="Wwwwwwww Mmmmmmmm Nnnnnnnn"),
    _item(WIDEST, race="marathon", weekend="wdw", label="Marathon"),
    *[
        _item(race=race, weekend="wdw", label=label)
        for race, label in (("5k", "5K"), ("10k", "10K"), ("half", "Half marathon"))
    ],
]


@pytest.mark.parametrize("height", [32, 64])
@pytest.mark.parametrize("item", ITEMS)
def test_nothing_on_a_screen_overlaps_or_leaves_the_board(item, height):
    for name, scene in screens.scenes(item, height):
        for frame in (0, 8, 16, 23, 34, 90):
            layers = scene(item, frame)
            for one, two in itertools.combinations(layers, 2):
                assert not one.keys() & two.keys(), f"{name} at frame {frame} overlaps"
            outside = [(x, y) for layer in layers for x, y in layer if not (0 <= x < 64 and 0 <= y < height)]
            assert not outside, f"{name} at frame {frame} leaves the board"


def test_the_screens_a_full_result_gets():
    assert [name for name, _ in screens.scenes(_item(), 64)] == ["race", "time", "places", "beat", "pace"]
    assert [name for name, _ in screens.scenes(_item(), 32)] == [
        "art",
        "runner",
        "time",
        "place0",
        "place1",
        "beat",
        "pace",
    ]


@pytest.mark.parametrize("height", [32, 64])
def test_a_bare_result_still_shows_the_race_and_the_time(height):
    item = _item({"time": "DNF?", "place": None, "splits": ["junk", {"label": "3 Mile"}]}, weekend="pr")
    names = [name for name, _ in screens.scenes(item, height)]
    assert names == (["race", "time"] if height == 64 else ["runner", "time"])
    for draw in screens.race_screens(item, height):
        assert draw(Capture(64, height), 3.0)


@pytest.mark.parametrize("weekend, race", RACE_ART)
def test_every_races_characters_fit_the_box(weekend, race):
    art = race_art(weekend, race)
    assert art and all(0 <= x < 64 and 0 <= y < 32 for x, y in art)


def test_another_races_characters_are_never_borrowed():
    assert race_art("pr", "half") is None
    assert race_art("wd", "marathon") is None
    assert race_art("wd", "half") != race_art("wdw", "half")


def test_the_10ks_big_trio_takes_the_dates_and_runners_room_on_64_rows_only():
    item = _item(race="10k", label="10K")
    layers = dict(screens.scenes(item, 64))["race"](item, 0)
    assert layers[-1] == tall_race_art("wd", "10k")
    assert min(y for _, y in layers[-1]) >= 14 and max(y for _, y in layers[-1]) <= 61
    assert all(0 <= x < 64 for x, _ in layers[-1])
    assert len(dict(screens.scenes(item, 32))["runner"](item, 10)) > 4  # the runner still crosses at 64x32


@pytest.mark.parametrize("height", [32, 64])
def test_every_screen_stays_three_seconds_after_its_animation(height):
    item = _item()
    for (name, scene), seconds in zip(screens.scenes(item, height), screens.screen_seconds(item, height), strict=True):
        shown = seconds - COVER_S - WIPE_S  # what's left once the screen is uncovered and starts to move
        assert shown >= screens.SCREEN_S - 1e-9
        settled = int((shown - screens.HOLD_S) * screens.FPS + 0.5)  # the last frame that may still be moving
        frames = [scene(item, f) for f in range(settled, settled + 60)]
        if name == "time":  # the medal's shine goes on: everything but the medal holds still
            frames = [[layer for i, layer in enumerate(f) if i != 4] for f in frames]
        if name == "beat":  # so does your dot's blink
            frames = [f[:-1] for f in frames]
        assert all(f == frames[0] for f in frames), name


def test_one_race_a_loop_with_everyone_who_ran_it(monkeypatch, tmp_path):
    runners = [("First One", ["5k"]), ("Second Two", ["5k", "10k"])]
    (tmp_path / "race_results.json").write_text(
        json.dumps(
            {
                "runners": [{"name": n, "weekends": {"wd-2026": {"races": races}}} for n, races in runners],
                "results": {f"{n.casefold()}|wd-2026|{race}": RESULT for n, races in runners for race in races},
            }
        )
    )
    shown, between = [], []
    monkeypatch.setattr(screens, "_turn", 0)
    monkeypatch.setattr(screens, "race_screens", lambda item, height: [f"{item['name']} {item['race']}"])
    monkeypatch.setattr(screens, "show_screen", lambda matrix, draw, hold_s: shown.append(draw))
    matrix = type("M", (), {"height": 32})()
    config = str(tmp_path / "config.json")
    loops = []
    for _ in range(3):
        shown.clear()
        assert screens.play_race_results(matrix, lambda: between.append(1), date(2026, 10, 26), config)
        loops.append(list(shown))
    assert loops == [["First One 5k", "Second Two 5k"], ["Second Two 10k"], ["First One 5k", "Second Two 5k"]]
    assert len(between) == 5
    assert not screens.play_race_results(matrix, lambda: None, date(2026, 12, 1), config)  # older than the days set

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
    item = {"name": name, "weekend": weekend, "race": race, "label": label, "day": date(2026, 10, 25), "result": result}
    return item | {"weekend_name": {"wd": "Wine & Dine 2026", "wdw": "Marathon Weekend 2027"}.get(weekend, "")}


ITEMS = [
    _item(),
    _item(weekend="pr"),  # no art
    _item(WIDEST, name="Wwwwwwww Mmmmmmmm Nnnnnnnn"),
    _item(WIDEST, race="marathon", weekend="wdw", label="Marathon"),
    *[
        _item(race=race, weekend=weekend, label=label)
        for weekend in ("wd", "wdw")
        for race, label in (("5k", "5K"), ("10k", "10K"), ("half", "Half marathon"))
    ],
    _item(WIDEST, race="5k", weekend="wd", name="Maximiliana Wetherington", label="5K"),
    _item(WIDEST, race="marathon", weekend="wdw", name="Maximiliana", label="Marathon"),
]


@pytest.mark.parametrize("height", [32, 64])
@pytest.mark.parametrize("item", ITEMS)
def test_nothing_on_a_screen_overlaps_or_leaves_the_board(item, height):
    for name, scene in screens.scenes(item, height):
        for frame in (0, 8, 16, 19, 21, 23, 25, 34, 45, 60, 90):
            layers = scene(item, frame)
            for one, two in itertools.combinations(layers, 2):
                assert not one.keys() & two.keys(), f"{name} at frame {frame} overlaps"
            outside = [(x, y) for layer in layers for x, y in layer if not (0 <= x < 64 and 0 <= y < height)]
            assert not outside, f"{name} at frame {frame} leaves the board"


@pytest.mark.parametrize("height", [32, 64])
def test_the_screens_a_full_result_gets(height):
    assert [name for name, _ in screens.scenes(_item(), height)] == ["open", "time", "place0", "place1", "pace"]


@pytest.mark.parametrize("height", [32, 64])
def test_a_bare_result_still_shows_the_race_and_the_time(height):
    item = _item({"time": "DNF?", "place": None, "splits": ["junk", {"label": "3 Mile"}]}, weekend="pr")
    assert [name for name, _ in screens.scenes(item, height)] == ["open", "time"]
    for draw in screens.race_screens(item, height):
        assert draw(Capture(64, height), 3.0)


@pytest.mark.parametrize(
    "weekend_name, shown",
    [
        ("Wine & Dine 2026", "WINE & DINE"),
        ("Marathon Weekend 2027", "MARATHON WKND"),
        ("Wine & Dine Weekend 2027", "WINE & DINE"),  # the short form is too wide with WKND
        ("A Very Long Half Marathon Weekend 2027", None),
        ("", None),
    ],
)
def test_the_weekend_is_one_line_or_left_off(weekend_name, shown):
    item = _item() | {"weekend_name": weekend_name}
    drawn = screens._weekend(item)
    assert drawn == (screens.text(shown, screens.TINY, screens.PINK) if shown else {})


@pytest.mark.parametrize("height", [32, 64])
@pytest.mark.parametrize("name", ["Joel", "Jennifer"])
@pytest.mark.parametrize("label", ["5K", "10K", "Half marathon", "Marathon"])
def test_the_header_never_cuts_an_ordinary_name(label, name, height):
    item = _item(name=name, label=label)
    words = screens._header_line(item, height >= 64, 0)
    assert words == screens._header_line(item, height >= 64, 25)  # together, not taking turns
    gold = {p for p, c in words.items() if c == screens.GOLD}
    assert max(x for x, _ in gold) + 1 >= screens.size(screens.text(name, screens.TINY, screens.GOLD))[0]
    assert max(x for x, _ in words) - min(x for x, _ in words) < screens.HEADER_W


def _colors(words):
    return set(words.values())


@pytest.mark.parametrize("height", [32, 64])
def test_a_long_name_takes_turns_with_the_race(height):
    item = _item(name="Christopher", label="Marathon")
    tall = height >= 64
    first = screens._header_line(item, tall, 0)
    assert _colors(first) == {screens.GOLD}
    assert (
        max(x for x, _ in first) - min(x for x, _ in first) + 1
        == screens.size(
            screens._long_name(item, (screens.SMALL, screens.TINY) if tall else (screens.TINY,), screens.HEADER_W)[0]
        )[0]
    )  # the whole name, uncut
    assert _colors(screens._header_line(item, tall, screens.TURN_FRAMES)) == {screens.ICE}
    assert screens._header_line(item, tall, 2 * screens.TURN_FRAMES) == first


@pytest.mark.parametrize("height", [32, 64])
def test_a_name_too_long_for_its_turn_scrolls_to_its_end(height):
    item = _item(name="Bartholomew-Maximilian", label="Marathon")
    tall = height >= 64
    name = screens.text(item["name"], screens.TINY, screens.GOLD)
    passing = screens.scroll_frames(name, screens.HEADER_W)
    left = (64 - screens.HEADER_W) // 2
    assert screens._header_line(item, tall, 0) == {
        (x + left, y): c for (x, y), c in name.items() if x < screens.HEADER_W
    }
    off = screens.size(name)[0] - screens.HEADER_W
    assert screens._header_line(item, tall, passing - 1) == {
        (x - off + left, y): c for (x, y), c in name.items() if x >= off
    }
    assert _colors(screens._header_line(item, tall, passing)) == {screens.ICE}
    for (screen, _), seconds in zip(screens.scenes(item, height), screens.screen_seconds(item, height), strict=True):
        if screen != "open":
            frames = int((seconds - COVER_S - WIPE_S) * screens.FPS + 0.5)
            assert frames >= passing + screens.TURN_FRAMES, f"{screen} is gone before the race has its turn"


@pytest.mark.parametrize("weekend", ["wd", "wdw"])
def test_jennifer_fits_beside_a_solo_character_without_scrolling(weekend):
    item = _item(name="Jennifer", weekend=weekend, race="5k", label="5K")
    assert screens._name_seconds("open", item, 32) == 0


@pytest.mark.parametrize("weekend, race", [("wd", "5k"), ("pr", "half")])
def test_the_opening_scrolls_a_name_its_space_is_too_small_for(weekend, race):
    item = _item(name="Bartholomew-Maximilian", weekend=weekend, race=race, label="5K")
    scene = dict(screens.scenes(item, 32))["open"]
    assert scene(item, 0) != scene(item, 30)
    assert screens.screen_seconds(item, 32)[0] >= screens._name_seconds("open", item, 32) > screens.SCREEN_S


@pytest.mark.parametrize("n, suffix", [(1, "ST"), (2, "ND"), (3, "RD"), (4, "TH"), (11, "TH"), (112, "TH"), (23, "RD")])
def test_places_get_the_right_suffix(n, suffix):
    assert screens._suffix(n) == suffix


@pytest.mark.parametrize(
    "weekend, race, height, kind",
    [
        ("wd", "5k", 32, "solo"),
        ("wdw", "5k", 32, "solo"),
        ("wd", "half", 32, "reveal"),
        ("pr", "half", 32, "card"),
        ("wd", "5k", 64, "art"),
        ("wdw", "5k", 64, "full"),
        ("pr", "half", 64, "card"),
    ],
)
def test_which_opening_a_race_gets(weekend, race, height, kind):
    assert screens._kind(_item(weekend=weekend, race=race, label="5K"), height) == kind


@pytest.mark.parametrize("height", [32, 64])
def test_plutos_art_keeps_every_row(height):
    item = _item(weekend="wdw", race="5k", label="5K")
    layers = dict(screens.scenes(item, height))["open"](item, 0)
    rows = {y for layer in layers for _, y in layer}
    assert rows >= set(range(height))


def test_the_ring_takes_the_characters_to_the_name():
    item = _item()
    scene = dict(screens.scenes(item, 32))["open"]
    assert scene(item, 0) == [race_art("wd", "half")]
    assert scene(item, 30) == screens._name_card(item, 32, 5)
    assert scene(item, 21) not in (scene(item, 0), scene(item, 30))


@pytest.mark.parametrize("height", [32, 64])
def test_the_night_keeps_clear_of_the_words(height):
    content = {(x, 20): (1, 2, 3) for x in range(64)}
    night = screens.backdrop(height, content, 0.5, ((32, 22, screens.PINK, 0.3),))
    assert len(night) == 64 * height
    near = [night[(x, y)] for x in range(64) for y in range(18, 23)]
    assert screens.PINK not in near and (255, 255, 255) not in near


@pytest.mark.parametrize("weekend, race", RACE_ART)
def test_every_races_characters_fit_the_box(weekend, race):
    art = race_art(weekend, race)
    assert art and all(0 <= x < 64 and 0 <= y < 32 for x, y in art)
    big = tall_race_art(weekend, race)
    if big:
        wide = max(x for x, _ in big) - min(x for x, _ in big) + 1
        high = max(y for _, y in big) - min(y for _, y in big) + 1
        assert wide <= 64 and high <= (64 if race == "5k" and weekend == "wdw" else 48)


def test_another_races_characters_are_never_borrowed():
    assert race_art("pr", "half") is None
    assert race_art("wd", "marathon") is None
    assert race_art("wd", "half") != race_art("wdw", "half")


@pytest.mark.parametrize("height", [32, 64])
def test_every_screen_stays_three_seconds_after_its_animation(height):
    item = _item()
    for (name, scene), seconds in zip(screens.scenes(item, height), screens.screen_seconds(item, height), strict=True):
        shown = seconds - COVER_S - WIPE_S  # what's left once the screen is uncovered and starts to move
        assert shown >= screens.SCREEN_S - 1e-9
        settled = int((shown - screens.HOLD_S) * screens.FPS + 0.5)  # the last frame that may still be moving
        frames = [scene(item, f) for f in range(settled, settled + 60)]
        if name == "time" and height == 64:  # the medal's shine goes on: everything but the medal holds still
            medal = screens._medal(0, 0, 0).keys()
            frames = [[layer for layer in f if len(layer) != len(medal)] for f in frames]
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

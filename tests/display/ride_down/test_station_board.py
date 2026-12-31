import pytest

from display.capture import Capture
from display.ride_down.station_board import DOWN_FLAP_RGB, SCREEN_S, shortened, station_board_screen


def shown(height, t, texts, name="Space Mountain", wait=65, park="Magic Kingdom"):
    """(still moving, the board's lines of letters top to bottom, the pixels)."""
    texts.clear()
    canvas = Capture(64, height)
    moving = station_board_screen({"name": name, "waitTime": wait}, park)(canvas, t)
    rows = {}
    for letter, x, y in texts:
        assert 0 <= x < 64 and 5 <= y < height, "every letter on the board"
        rows.setdefault(y, []).append(letter)
    return moving, ["".join(rows[y]) for y in sorted(rows)], canvas.px


def test_blank_flaps_rattle_then_settle_and_stop(height, texts):
    moving, lines, _ = shown(height, 0.1, texts)
    assert moving and lines == []
    moving, lines, _ = shown(height, 0.6, texts)
    assert moving and lines and "SPACEMOUNTAIN" not in "".join(lines)
    moving, lines, px = shown(height, 4, texts)
    assert not moving, "a settled board isn't redrawn"
    said = "".join(lines)
    assert "SPACE" in said and "MOUNTAIN" in said
    assert "DOWN" in said
    assert DOWN_FLAP_RGB in px.values()


def test_64x64_adds_the_park_and_last_wait(height, texts):
    if height != 64:
        pytest.skip("64x64 only")
    _, lines, _ = shown(64, 4, texts)
    assert lines[-2:] == ["MAGICKINGDOM", "LAST65MIN"]


def test_64x32_shows_the_whole_name_on_three_rows_then_only_down(height, texts):
    if height != 32:
        pytest.skip("64x32 only")
    moving, lines, _ = shown(32, 4, texts, "Star Wars: Rise of the Resistance", wait=95, park="Hollywood Studios")
    assert not moving, "three rows hold it: no page turning"
    assert lines == ["STARWARS:RISE", "OFTHE", "RESISTANCE", "DOWN"]


def test_a_long_name_turns_pages(height, texts):
    name = "Walt Disney World Railroad - Main Street, U.S.A."
    said = ""
    for t in (2.5, 5.5, 8.5):
        moving, lines, _ = shown(height, t, texts, name)
        assert moving and t < SCREEN_S
        said += "".join(lines)
    for word in name.upper().split():
        assert word in said


@pytest.mark.parametrize("name", ["Supercalifragilistic Ride", "A", ""])
def test_awkward_names_and_groups_still_fit(height, texts, name):
    _, lines, _ = shown(height, 5, texts, name, wait="Groups 105-110", park="Universal's Islands of Adventure")
    assert "DOWN" in "".join(lines)


def test_a_name_too_wide_for_the_flaps_loses_its_last_words():
    assert shortened("Hollywood Studios", 16) == "HOLLYWOOD"
    assert shortened("Magic Kingdom", 16) == "MAGIC KINGDOM"
    assert shortened("Supercalifragilistic", 16) == "SUPERCALIFRAGILI"

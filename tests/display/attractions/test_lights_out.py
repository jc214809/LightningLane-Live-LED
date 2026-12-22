import pytest

import display.attractions.attraction_info as attraction_info
import display.attractions.lights_out as lights_out
import display.display as board
from display import capture
from display.attractions.lights_out import (BACK_S, DARK_S, DIPS, LINE_S, PAGE_S, SCREEN_S, SHUT_OFF_S, last_wait_text,
                                            lights_out_screen)
from display.capture import Capture, _glyphs

LONG = "Star Wars: Rise of the Resistance"


class Font:
    """A real board font, measured from its BDF."""
    def __init__(self, path, height):
        self.path, self.height = path, height

    def CharacterWidth(self, code):
        return _glyphs(self.path)[code][0]


class Color:
    def __init__(self, r, g, b):
        self.red, self.green, self.blue = r, g, b


@pytest.fixture(params=[32, 64])
def height(request, monkeypatch):
    small, big = (Font(f"assets/fonts/patched/{f}.bdf", h) for f, h in (("4x6-legacy", 6), ("5x8", 8)))
    ride = small if request.param == 32 else big
    fonts = {"ride": ride, "waittime": ride, "title": small}
    graphics = type("G", (), {"Color": Color, "DrawText": staticmethod(capture.draw_text),
                              "DrawLine": staticmethod(capture.draw_line)})
    for module in (attraction_info, lights_out, board, capture):
        monkeypatch.setattr(module, "graphics", graphics)
    for module in (attraction_info, lights_out):
        monkeypatch.setattr(module, "loaded_fonts", fonts)
    monkeypatch.setattr(attraction_info, "color_dict", {k: Color(9, 9, 9) for k in ("white", "down", "wait")})
    monkeypatch.setattr(capture, "font_paths", {id(f): f.path for f in fonts.values()})
    return request.param


def shown(height, t, name="Space Mountain", wait=65, texts=None, monkeypatch=None, park="Magic Kingdom"):
    if texts is not None:
        monkeypatch.setattr(lights_out, "draw_text", lambda c, f, x, y, color, text, space: texts.append((text, x, y)))
    canvas = Capture(64, height)
    moving = lights_out_screen({"name": name, "waitTime": wait}, park)(canvas, t)
    assert moving is True, "DOWN pulses to the end"
    return canvas.px


def light(px):
    return sum(sum(rgb) for rgb in px.values())


def test_the_rides_own_screen_flickers_closes_to_a_line_and_goes_dark(height):
    steady = shown(height, 1.4)
    start, end, dim = DIPS[2]
    assert 0 < light(shown(height, (start + end) / 2)) < light(steady) * (dim + 0.05)
    assert light(shown(height, SHUT_OFF_S - 0.01)) == light(steady)
    halfway = shown(height, (SHUT_OFF_S + LINE_S) / 2)
    assert lights_out.LINE_RGB not in halfway.values(), "the line waits for the picture to close"
    assert {y for _, y in shown(height, LINE_S)} == {height // 2}
    assert shown(height, (DARK_S + BACK_S) / 2) == {}


def test_the_ride_its_park_down_and_the_last_wait_all_get_shown(height, monkeypatch):
    texts = []
    for page in range(4):
        shown(height, BACK_S + (page + 0.5) * PAGE_S, LONG, texts=texts, monkeypatch=monkeypatch)
    said = " ".join(text for text, _, _ in texts)
    for word in LONG.split() + ["DOWN", "Magic Kingdom", "Last wait 65 min"]:
        assert word in said
    assert BACK_S + 2 * PAGE_S < SCREEN_S, "time for the park and the wait on a 64x32 board"


def test_the_details_stay_on_the_board_and_clear_of_the_bar(height, monkeypatch):
    for page in range(4):
        texts = []
        shown(height, BACK_S + (page + 0.5) * PAGE_S, LONG, texts=texts, monkeypatch=monkeypatch)
        baselines = [y for _, _, y in texts]
        assert baselines == sorted(baselines) and baselines[0] >= 5 and baselines[-1] < height - 1


def test_a_line_too_wide_for_the_board_slides_to_its_end(height, monkeypatch):
    park = "Universal's Islands of Adventure"
    starts = []
    for t in (0.1, PAGE_S - 0.1):
        texts = []
        shown(height, BACK_S + t, texts=texts, monkeypatch=monkeypatch, park=park)
        starts += [x for text, x, _ in texts if text == park]
    width = board.get_text_width(lights_out.loaded_fonts["title"], park, lights_out.SPACE_PX)
    assert starts == [0, 64 - width]


def test_the_last_wait_reads_right_for_minutes_and_boarding_groups():
    assert last_wait_text(65) == "Last wait 65 min"
    assert last_wait_text("Groups 5-10") == "Last: Groups 5-10"

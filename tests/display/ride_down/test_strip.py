import pytest

from display.capture import Capture
from display.ride_down import STRIPS
from display.ride_down.strip import MAX_STEP_S, bar_rows
from tests.display.ride_down.strips import NEWS, Board


@pytest.fixture(params=sorted(STRIPS))
def strip(request, height):
    return STRIPS[request.param](NEWS, 64, height)


def ride_screen(height, first, last, bar=True):
    """A ride screen with a text pixel at rows `first` and `last`, and a wait bar with its forecast tick."""

    def draw(canvas, t):
        canvas.SetPixel(20, first, 9, 9, 9)
        canvas.SetPixel(20, last, 9, 9, 9)
        if bar:
            for row in range(bar_rows(height)):
                canvas.SetPixel(0, height - 1 - row, 7, 7, 7)
            canvas.SetPixel(30, height - 1 - bar_rows(height), 8, 8, 8)
        return False

    return draw


def shown(strip, draw, t, at=2.0):
    strip.t = at
    canvas = Capture(64, strip.height)
    moving = draw(canvas, t)
    return moving, canvas.px


def bar_of(px):
    return {at: rgb for at, rgb in px.items() if rgb in ((7, 7, 7), (8, 8, 8))}


def test_it_waits_out_an_interruption(strip, height, clock):
    strip.draw(Board(height))
    clock[0] += 18 * 60
    strip.draw(Board(height))
    assert strip.t == MAX_STEP_S


def test_text_that_is_clear_of_the_strip_and_the_bar_never_move(strip, height):
    draw = ride_screen(height, 2, strip.top - 2)
    plain = Capture(64, height)
    draw(plain, 0)
    moving, px = shown(strip, strip.above(draw), 0.0)
    assert moving is True, "the board has to keep drawing for the strip to move"
    assert px == plain.px


def test_text_in_the_way_slides_up_and_back_while_the_bar_stays(strip, height):
    first, last = 8, strip.top + 2
    plain = Capture(64, height)
    ride_screen(height, first, last)(plain, 0)
    draw = strip.above(ride_screen(height, first, last))

    def rows(at):
        px = shown(strip, draw, 0.0, at)[1]
        assert bar_of(px) == bar_of(plain.px)
        return sorted(y for (x, y), rgb in px.items() if rgb == (9, 9, 9))

    assert rows(0.0) == [first, last]
    assert rows(2.0) == [first - 4, strip.top - 2]
    assert rows(strip.duration - 0.001) == [first, last]


def test_text_too_tall_for_the_room_scrolls_clear_of_the_strip(strip, height):
    draw = strip.above(ride_screen(height, 0, height - 5))
    seen = set()
    for tenth in range(80):
        px = shown(strip, draw, 0.0, 1.0 + tenth / 10)[1]
        rows = [y for (x, y), rgb in px.items() if rgb == (9, 9, 9)]
        assert all(y < strip.top for y in rows)
        seen |= {(y == 0) for y in rows}
    assert seen == {True, False}


def test_the_ride_screen_is_its_own_again_once_the_strip_has_gone(strip, height):
    draw = strip.above(ride_screen(height, 8, height - 6))
    moving, px = shown(strip, draw, 1.0, strip.duration)
    assert moving is False
    assert px[(20, height - 6)] == (9, 9, 9)


@pytest.mark.parametrize("name", sorted(STRIPS))
def test_a_strip_carries_a_single_ride_when_no_full_screen_is_on(name, height, clock):
    strip = STRIPS[name](NEWS[:1], 64, height)
    drawn = set()
    while strip.t < strip.duration:
        clock[0] += MAX_STEP_S
        board = Board(height)
        strip.draw(board)
        drawn |= set(board.px)
    assert drawn and min(y for _, y in drawn) >= strip.top

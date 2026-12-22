import pytest

from display.capture import Capture
from display.ride_down import STRIPS
from display.ride_down.strip import MAX_STEP_S
from tests.display.ride_down.strips import NEWS, Board


@pytest.fixture(params=sorted(STRIPS))
def strip(request, height):
    return STRIPS[request.param](NEWS, 64, height)


def test_it_waits_out_an_interruption(strip, height, clock):
    strip.draw(Board(height))
    clock[0] += 18 * 60
    strip.draw(Board(height))
    assert strip.t == MAX_STEP_S


def test_rides_are_laid_out_above_the_strip_until_it_goes(strip, height, clock):
    heights = []

    def ride(canvas, t):
        heights.append(canvas.height)
        canvas.SetPixel(0, canvas.height - 1, 9, 9, 9)
        return False

    draw = strip.above(ride)
    canvas = Capture(64, height)
    assert draw(canvas, 0.0) is True, "the board has to keep drawing for the strip to move"
    assert list(canvas.px) == [(0, height - strip.rows - 1)]
    assert draw(Capture(64, height), 1.0) is True
    assert heights == [height - strip.rows], "a ride that has stopped moving isn't drawn again"
    strip.t = strip.duration
    assert draw(Capture(64, height), 2.0) is False
    assert heights[-1] == height

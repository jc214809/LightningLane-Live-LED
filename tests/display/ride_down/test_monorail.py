import pytest

from display.capture import Capture
from display.ride_down import monorail as module
from display.ride_down.monorail import BEAM, DOWN_COACH, MAX_STEP_S, Monorail

NEWS = [({"name": "Space Mountain", "waitTime": 65}, "Magic Kingdom"),
        ({"name": "Test Track", "waitTime": 40}, "EPCOT")]


class Board:
    """Keeps every pixel set, black ones too, unlike Capture."""
    def __init__(self, height):
        self.width, self.height, self.px = 64, height, {}

    def SetPixel(self, x, y, *rgb):
        self.px[(x, y)] = rgb


@pytest.fixture
def clock(monkeypatch):
    now = [100.0]
    monkeypatch.setattr(module.time, "monotonic", lambda: now[0])
    return now


def run(train, clock, seconds, height, step=0.1):
    """Draw the train for `seconds`; the last frame."""
    for _ in range(round(seconds / step)):
        clock[0] += step
        board = Board(height)
        train.draw(board)
    return board.px


def test_a_coach_for_each_fact_about_each_ride(height, monkeypatch, clock):
    words = []
    draw = module.capture.draw_text
    monkeypatch.setattr(module.capture, "draw_text", lambda c, f, x, y, color, text: (words.append(text), draw(c, f, x, y, color, text)))
    train = Monorail(NEWS, 64, height)
    assert " ".join(words) == ("Space Mountain DOWN Magic Kingdom Last wait 65 min "
                               "Test Track DOWN EPCOT Last wait 40 min")
    assert sum(DOWN_COACH in column.values() for column in train.columns) > 30


def test_the_whole_train_crosses_then_the_strip_goes(height, clock):
    train = Monorail(NEWS, 64, height)
    train.draw(Board(height))
    px = run(train, clock, 0.4 + 64 / 30 + 0.2, height)
    assert {y for _, y in px} == set(range(height - train.rows, height)), "it paints only its strip, all of it"
    assert len(px) == 64 * train.rows
    assert px[(0, height - 1)] == BEAM and px[(0, height - 3)] != (0, 0, 0)
    assert train.running
    assert run(train, clock, train.duration, height) == {}
    assert not train.running


def test_it_waits_out_an_interruption(height, clock):
    train = Monorail(NEWS, 64, height)
    train.draw(Board(height))
    clock[0] += 18 * 60
    train.draw(Board(height))
    assert train.t == MAX_STEP_S


def test_rides_are_laid_out_above_the_strip_until_it_goes(height, clock):
    train = Monorail(NEWS, 64, height)
    heights = []

    def ride(canvas, t):
        heights.append(canvas.height)
        canvas.SetPixel(0, canvas.height - 1, 9, 9, 9)
        return False

    draw = train.above(ride)
    canvas = Capture(64, height)
    assert draw(canvas, 0.0) is True, "the board has to keep drawing for the train to move"
    assert list(canvas.px) == [(0, height - train.rows - 1)]
    assert draw(Capture(64, height), 1.0) is True
    assert heights == [height - train.rows], "a ride that has stopped moving isn't drawn again"
    train.t = train.duration
    assert draw(Capture(64, height), 2.0) is False
    assert heights[-1] == height

from display import capture
from display.ride_down.monorail import BEAM, DOWN_COACH, Monorail
from tests.display.ride_down.strips import NEWS, Board, run


def test_a_coach_for_each_fact_about_each_ride(height, monkeypatch, clock):
    words = []
    draw = capture.draw_text
    monkeypatch.setattr(capture, "draw_text", lambda c, f, x, y, color, text: (words.append(text), draw(c, f, x, y, color, text)))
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

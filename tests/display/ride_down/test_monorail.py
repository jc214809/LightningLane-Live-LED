from display import capture
from display.ride_down.monorail import DOWN_COACH, GAP_PX, Monorail
from display.ride_down.strip import bar_rows
from tests.display.ride_down.strips import NEWS, Board, run


def test_a_coach_for_each_fact_about_each_ride(height, monkeypatch, clock):
    words = []
    draw = capture.draw_text
    monkeypatch.setattr(
        capture, "draw_text", lambda c, f, x, y, color, text: (words.append(text), draw(c, f, x, y, color, text))
    )
    train = Monorail(NEWS, 64, height)
    assert " ".join(words) == (
        "Space Mountain DOWN Magic Kingdom Last wait 65 min Test Track DOWN EPCOT Last wait 40 min"
    )
    assert sum(DOWN_COACH in column.values() for column in train.columns) > 30


def test_each_ride_has_its_own_train(height):
    train = Monorail(NEWS, 64, height)
    gap = "".join("." if not column else "#" for column in train.columns)
    assert [len(piece) for piece in gap.split("#") if piece] == [GAP_PX]


def test_the_train_drives_on_top_of_the_wait_bar_then_goes(height, clock):
    train = Monorail(NEWS, 64, height)
    train.draw(Board(height))
    px = run(train, clock, 64 / 30 + 0.2, height)
    assert max(y for _, y in px) == height - bar_rows(height) - 1, "the bar is left alone"
    assert min(y for _, y in px) == train.top
    assert len(px) < 64 * train.rows, "nothing is painted behind the train"
    assert run(train, clock, train.duration, height) == {}
    assert not train.running

from display.capture import Capture
from display.ride_down.news_desk import BODY_S, DARK_RED, DIPS, DOORS_S, LIFT_S, NAVY, RED, SCREEN_S, news_desk_screen


def shown(height, t, name="Space Mountain", wait=65):
    canvas = Capture(64, height)
    assert news_desk_screen({"name": name, "waitTime": wait}, "Magic Kingdom")(canvas, t) is True
    return canvas.px


def test_the_doors_shut_from_both_sides(height):
    assert shown(height, 0) == {}
    lit = {x for x, _ in shown(height, 0.05)}
    assert 0 in lit and 63 in lit and 32 not in lit
    assert len(shown(height, DOORS_S)) == 64 * height


def test_the_headline_dips_to_dark_red_never_to_white(height):
    for start, end in DIPS:
        px = shown(height, (start + end) / 2)
        assert px[(0, 0)] == DARK_RED
        assert sum(rgb == (255, 255, 255) for rgb in px.values()) < len(px) / 3
    assert shown(height, 1.2)[(0, 0)] == RED


def test_the_headline_lifts_off_the_body(height):
    middle = (0, height // 2 + 6)
    assert shown(height, LIFT_S - 0.01)[middle] == RED
    assert shown(height, BODY_S + 0.1)[middle] == NAVY


def test_down_holds_still_while_the_park_and_wait_run_past(height, texts):
    seen = {}
    for tenth in range(20, int(SCREEN_S * 10)):
        texts.clear()
        shown(height, tenth / 10, "Star Wars: Rise of the Resistance")
        for text, x, _ in texts:
            seen.setdefault(text, set()).add(x)
    assert seen["DOWN"] == {2}
    for text in ("Magic Kingdom", "Last wait 65 min"):
        assert min(seen[text]) <= 20 and len(seen[text]) > 20
    assert "Resistance" in " ".join(seen)

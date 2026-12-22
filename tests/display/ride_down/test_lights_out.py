from display.capture import Capture
from display.display import get_text_width
from display.ride_down import lights_out
from display.ride_down.common import PAGE_S, SPACE_PX, last_wait_text
from display.ride_down.lights_out import (BACK_S, DARK_S, DIPS, LINE_RGB, LINE_S, SCREEN_S, SHUT_OFF_S,
                                          lights_out_screen)

LONG = "Star Wars: Rise of the Resistance"


def shown(height, t, name="Space Mountain", park="Magic Kingdom"):
    canvas = Capture(64, height)
    assert lights_out_screen({"name": name, "waitTime": 65}, park)(canvas, t) is True, "DOWN pulses to the end"
    return canvas.px


def light(px):
    return sum(sum(rgb) for rgb in px.values())


def test_the_rides_own_screen_flickers_closes_to_a_line_and_goes_dark(height):
    steady = shown(height, 1.4)
    start, end, dim = DIPS[2]
    assert 0 < light(shown(height, (start + end) / 2)) < light(steady) * (dim + 0.05)
    assert light(shown(height, SHUT_OFF_S - 0.01)) == light(steady)
    halfway = shown(height, (SHUT_OFF_S + LINE_S) / 2)
    assert LINE_RGB not in halfway.values(), "the line waits for the picture to close"
    assert {y for _, y in shown(height, LINE_S)} == {height // 2}
    assert shown(height, (DARK_S + BACK_S) / 2) == {}


def test_the_ride_its_park_down_and_the_last_wait_all_get_shown(height, texts):
    for page in range(4):
        shown(height, BACK_S + (page + 0.5) * PAGE_S, LONG)
    said = " ".join(text for text, _, _ in texts)
    for word in LONG.split() + ["DOWN", "Magic Kingdom", "Last wait 65 min"]:
        assert word in said
    assert BACK_S + 2 * PAGE_S < SCREEN_S, "time for the park and the wait on a 64x32 board"


def test_the_details_stay_on_the_board_and_clear_of_the_bar(height, texts):
    for page in range(4):
        texts.clear()
        shown(height, BACK_S + (page + 0.5) * PAGE_S, LONG)
        baselines = [y for _, _, y in texts]
        assert baselines == sorted(baselines) and baselines[0] >= 5 and baselines[-1] < height - 1


def test_a_line_too_wide_for_the_board_slides_to_its_end(height, texts):
    park = "Universal's Islands of Adventure"
    for t in (0.1, PAGE_S - 0.1):
        shown(height, BACK_S + t, park=park)
    width = get_text_width(lights_out.loaded_fonts["title"], park, SPACE_PX)
    assert [x for text, x, _ in texts if text == park] == [0, 64 - width]


def test_the_last_wait_reads_right_for_minutes_and_boarding_groups():
    assert last_wait_text(65) == "Last wait 65 min"
    assert last_wait_text("Groups 5-10") == "Last: Groups 5-10"

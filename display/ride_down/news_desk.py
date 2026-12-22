"""
News desk: red doors slam shut on BREAKING NEWS, which flashes and lifts away to the ride's name over a
ticker, with a DOWN tag that never leaves and the park and last wait running past it.
"""

from display.attractions.attraction_info import SPACE_PX, pulse_level
from display.display import draw_text, get_text_width, loaded_fonts, plain_text
from display.motion import ease_out, progress, smooth
from display.ride_down.common import PAGE_S, centred, fill, last_wait_text, name_page, scaled
from driver import graphics

DOORS_S = 0.25
# The headline dips to dark red twice. Not to white: a whole white 64x64 panel is a jolt, to look at and for the supply.
DIPS = ((0.35, 0.45), (0.6, 0.7))
LIFT_S, BODY_S = 1.55, 1.9
TICKER_WAIT_S, TICKER_PX_PER_S = 0.8, 24
SCREEN_S = 11

RED, DARK_RED = (215, 0, 20), (110, 0, 8)
WHITE, NAVY = (255, 255, 255), (0, 6, 34)


def news_desk_screen(ride, park_name):
    """draw(canvas, t) for show_screen."""

    def draw(canvas, t):
        width, height = canvas.width, canvas.height
        if t < DOORS_S:
            door = round(ease_out(t / DOORS_S) * width / 2)
            fill(canvas, 0, 0, door, height, RED)
            fill(canvas, width - door, 0, width, height, RED)
            return True
        head = 13 if height >= 64 else 8
        if t >= LIFT_S:
            _body(canvas, ride, park_name, max(0.0, t - BODY_S), head)
        if t < BODY_S:
            _headline(canvas, t, head)
        else:
            fill(canvas, 0, 0, width, head, RED)
            centred(canvas, loaded_fonts["ride"], 10 if height >= 64 else 7, WHITE, "BREAKING NEWS")
        return True

    return draw


def _headline(canvas, t, head):
    """The red slab, all of the board until LIFT_S, then rising to leave just the header."""
    tall, height = canvas.height >= 64, canvas.height
    bottom = round(height - smooth(progress(t, LIFT_S, BODY_S)) * (height - head))
    dipped = any(start <= t < end for start, end in DIPS)
    fill(canvas, 0, 0, canvas.width, bottom, DARK_RED if dipped else RED)
    if t < LIFT_S:
        for text, y in (("BREAKING", 29 if tall else 14), ("NEWS", 45 if tall else 28)):
            centred(canvas, loaded_fonts["headline"], y, WHITE, text)
        if tall:
            fill(canvas, 4, 12, canvas.width - 4, 14, WHITE)
            fill(canvas, 4, 50, canvas.width - 4, 52, WHITE)


def _body(canvas, ride, park_name, t, head):
    tall, width, height = canvas.height >= 64, canvas.width, canvas.height
    font = loaded_fonts["ride"]
    foot, step = (11, 9) if tall else (8, 7)
    fill(canvas, 0, head, width, height - foot, NAVY)
    lines = name_page(font, ride["name"], width, 4 if tall else 2, int(t / PAGE_S))
    y = head + (height - foot - head - len(lines) * step + 1) // 2
    for line in lines:
        y += step
        centred(canvas, font, y - (2 if tall else 1), WHITE, line, t % PAGE_S)

    # The ticker, then the DOWN tag over its left end.
    fill(canvas, 0, height - foot, width, height, WHITE)
    baseline = height - (3 if tall else 1)
    tag = get_text_width(font, "DOWN") + 3
    story = [plain_text(park_name), last_wait_text(ride["waitTime"])]
    gap = 8
    lap = sum(get_text_width(font, part, SPACE_PX) + gap for part in story)
    x = tag + 3 - int(max(0.0, t - TICKER_WAIT_S) * TICKER_PX_PER_S) % lap
    while x < width:
        for part in story:
            draw_text(canvas, font, x, baseline, graphics.Color(*NAVY), part, SPACE_PX)
            x += get_text_width(font, part, SPACE_PX) + gap
    fill(canvas, 0, height - foot, tag, height, scaled(RED, pulse_level(t)))
    draw_text(canvas, font, 2, baseline, graphics.Color(*WHITE), "DOWN")

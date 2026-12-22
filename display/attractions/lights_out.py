"""
Lights out: the screen for a ride that has just gone down. The ride's own screen comes up with its last
wait, flickers, and shuts off to a line like an old TV; then its name comes back dim, with DOWN pulsing
red, its park and its last wait.
"""
import math

from display.attractions.attraction_info import SPACE_PX, draw_attraction_frame, draw_down_bar, pulse_level
from display.capture import capture_screen
from display.display import DOWN_RGB, draw_text, get_text_width, loaded_fonts, plain_text, wrap_text
from display.motion import progress, smooth
from display.pixels import paint
from driver import graphics

FLICKER_S = 1.5  # until here the ride's screen plays as usual
# (from, to, brightness) dips once it starts to fail; full brightness between them.
DIPS = ((1.5, 1.6, 0.3), (1.8, 1.88, 0.5), (2.1, 2.3, 0.12), (2.45, 2.55, 0.4))
SHUT_OFF_S = 2.65  # the picture closes to a line...
LINE_S = 2.9
DARK_S = 3.05  # ...the line shrinks away...
BACK_S = 3.2  # ...and the details fade in
FADE_S = 0.6
PAGE_S = 2.4  # how long each page of a long name, and on a 64x32 board the park then the wait, stays up
SCREEN_S = 11

NAME_RGB = (150, 150, 150)
DETAIL_RGB = (50, 110, 150)
LINE_RGB = (200, 210, 255)


def last_wait_text(wait):
    return f"Last wait {wait} min" if isinstance(wait, int) else f"Last: {wait}"


def lights_out_screen(ride, park_name):
    """draw(canvas, t) for show_screen; ride's waitTime is its last wait before it went down."""
    frozen = {}  # the ride's screen as it starts to flicker, captured once: it's dimmed pixel by pixel

    def draw(canvas, t):
        if t < FLICKER_S:
            draw_attraction_frame(canvas, ride, t)
        elif t < DARK_S:
            if not frozen:
                frozen.update(capture_screen(lambda shot, at: draw_attraction_frame(shot, ride, at),
                                             FLICKER_S, canvas.width, canvas.height))
            _failing(canvas, frozen, t)
        elif t >= BACK_S:
            _details(canvas, ride, park_name, t - BACK_S)
        return True

    return draw


def _failing(canvas, picture, t):
    middle = canvas.height / 2
    if t < SHUT_OFF_S:
        level = next((dim for start, end, dim in DIPS if start <= t < end), 1.0)
        paint(canvas, {at: _scaled(rgb, level) for at, rgb in picture.items()}, canvas.width, canvas.height)
        return
    lit = middle * (1 - progress(t, SHUT_OFF_S, LINE_S))
    paint(canvas, {at: rgb for at, rgb in picture.items() if abs(at[1] + 0.5 - middle) < lit},
          canvas.width, canvas.height)
    half = round((canvas.width / 2 - 2) * (1 - progress(t, LINE_S, DARK_S)))
    if lit < 2 and half:  # any sooner, it strikes through what's left of the picture
        y, x = canvas.height // 2, canvas.width // 2
        graphics.DrawLine(canvas, x - half, y, x + half - 1, y, graphics.Color(*LINE_RGB))


def _scaled(rgb, level):
    return tuple(int(c * level) for c in rgb)


def _details(canvas, ride, park_name, t):
    tall = canvas.height >= 64
    name_font, detail_font = loaded_fonts["ride"], loaded_fonts["title"]
    name_step, down_step, detail_step = (8, 10, 7) if tall else (7, 7, 7)
    page, page_t = int(t / PAGE_S), t % PAGE_S
    fade, pulse = smooth(t / FADE_S), pulse_level(t)

    lines = wrap_text(name_font, plain_text(ride["name"]), canvas.width, 0, SPACE_PX)
    room = 3 if tall else 2
    pages = [lines[i:i + room] for i in range(0, len(lines), room)]
    lines = pages[page % len(pages)]
    details = [plain_text(park_name), last_wait_text(ride["waitTime"])]
    if not tall:
        details = [details[page % 2]]

    bar_rows = 2 if tall else 1
    block = len(lines) * name_step + down_step + len(details) * detail_step
    y = max(0, (canvas.height - bar_rows - block + 1) // 2)
    for line in lines:
        y += name_step
        _line(canvas, name_font, y - 1, _scaled(NAME_RGB, fade), line, page_t)
    down = _scaled(DOWN_RGB, fade * pulse)
    _line(canvas, name_font, y + down_step - (2 if tall else 1), down, "DOWN", page_t)
    y += down_step
    for line in details:
        y += detail_step
        _line(canvas, detail_font, y - 1, _scaled(DETAIL_RGB, fade), line, page_t)
    draw_down_bar(canvas, graphics.Color(*down))


def _line(canvas, font, y, rgb, text, page_t):
    """One centred line; one too wide for the board slides from its start to its end over the page."""
    over = get_text_width(font, text, SPACE_PX) - canvas.width
    x = -math.floor(over / 2) if over <= 0 else -round(over * smooth(progress(page_t, 0.6, PAGE_S - 0.6)))
    draw_text(canvas, font, x, y, graphics.Color(*rgb), text, SPACE_PX)

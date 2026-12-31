"""What the ride-down screens share: filled blocks, centred and sliding lines, and a long name's pages."""

import math

from display import capture
from display.attractions.attraction_info import SPACE_PX
from display.display import draw_text, get_text_width, plain_text, wrap_text
from display.motion import progress, smooth
from driver import graphics

PAGE_S = 2.4  # how long each page of a long name stays up


def last_wait_text(wait):
    return f"Last wait {wait} min" if isinstance(wait, int) else f"Last: {wait}"


def scaled(rgb, level):
    return tuple(int(c * level) for c in rgb)


def fill(canvas, x0, y0, x1, y1, rgb):
    """Columns x0 to x1 and rows y0 to y1, the ends left out, clipped to the board. Drawn as lines, which
    rgbmatrix does in C: a whole board of SetPixels is slow on a Pi Zero."""
    x0, x1 = max(0, x0), min(canvas.width, x1)
    if x0 >= x1:
        return
    color = graphics.Color(*rgb)
    for y in range(max(0, y0), min(canvas.height, y1)):
        graphics.DrawLine(canvas, x0, y, x1 - 1, y, color)


def shot_fill(shot, x0, y0, x1, y1, rgb):
    """fill, onto a display.capture.Capture: for pictures made ahead of time."""
    for y in range(y0, y1):
        for x in range(x0, x1):
            shot.SetPixel(x, y, *rgb)


def shot_text(shot, font, x, y, rgb, text):
    """A line of text with the ride screens' narrow spaces, onto a Capture."""
    for word in text.split(" "):
        capture.draw_text(shot, font, x, y, graphics.Color(*rgb), word)
        x += get_text_width(font, word) + SPACE_PX


def name_page(font, name, width, room, page):
    """The lines of a ride's name up on this page: all of them if they fit in `room`, else that many at a time."""
    lines = wrap_text(font, plain_text(name), width, 0, SPACE_PX)
    pages = [lines[i : i + room] for i in range(0, len(lines), room)]
    return pages[page % len(pages)] if pages else []


def centred(canvas, font, y, rgb, text, page_t=0.0):
    """One centred line, y its baseline; one too wide for the board slides from its start to its end over the page."""
    over = get_text_width(font, text, SPACE_PX) - canvas.width
    x = -math.floor(over / 2) if over <= 0 else -round(over * smooth(progress(page_t, 0.6, PAGE_S - 0.6)))
    draw_text(canvas, font, x, y, graphics.Color(*rgb), text, SPACE_PX)

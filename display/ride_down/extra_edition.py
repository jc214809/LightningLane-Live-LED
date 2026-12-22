"""
Extra edition: a newspaper spins in from the distance, lands with the ride as its headline, and a red DOWN
stamp thumps onto it. Then it turns to its park and last wait, and back.
"""
import math

from PIL import Image

from display.attractions.attraction_info import SPACE_PX
from display.capture import Capture
from display.display import get_text_width, loaded_fonts, plain_text, wrap_text
from display.motion import progress
from display.pixels import rotate_cells
from display.ride_down.common import PAGE_S, last_wait_text, shot_fill, shot_text

SPIN_S, TURNS = 1.5, 3
STAMP_S, THUMP_S, JOLT_S = 2.3, 0.2, 0.1
STAMP_FROM = 2.2  # how many times its size the stamp comes down from
STAMP_TILT = -9  # degrees, on a 64x64 board; a 64x32 one has no room to tilt it
SCREEN_S = 12

PAPER, INK, PRINT, STAMP = (222, 206, 164), (18, 14, 10), (150, 136, 104), (205, 0, 10)


def extra_edition_screen(ride, park_name):
    """draw(canvas, t) for show_screen. The paper is a few pictures, made when first needed and put up with
    SetImage; Pillow turns the spinning one, which would be slow pixel by pixel on a Pi Zero."""
    pictures = {}

    def picture(name, make, *args):
        if name not in pictures:
            pictures[name] = make(*args)
        return pictures[name]

    def draw(canvas, t):
        width, height = canvas.width, canvas.height
        pages = picture("pages", _pages, ride, park_name, width, height)
        if t < SPIN_S:
            front = picture(("page", 0), _page, pages[0], width, height)
            p = t / SPIN_S
            if p > 0:
                canvas.SetImage(_spun(front, max(0.06, p ** 1.6), -360 * TURNS * (1 - p)), 0, 0)
            return True
        index = int((t - SPIN_S) / PAGE_S) % len(pages)
        page = picture(("page", index), _page, pages[index], width, height)
        if t < STAMP_S:
            canvas.SetImage(page, 0, 0)
            return True
        stamp, centre = picture("stamp", _stamp, width, height)
        if t < STAMP_S + THUMP_S:
            size = STAMP_FROM - (STAMP_FROM - 1) * progress(t, STAMP_S, STAMP_S + THUMP_S)
            canvas.SetImage(_stamped(page, stamp, centre, size), 0, 0)
            return True
        landed = picture(("stamped", index), _stamped, page, stamp, centre, 1.0)
        canvas.SetImage(landed, 0, 1 if t < STAMP_S + THUMP_S + JOLT_S else 0)
        return True

    return draw


def _headline_box(height):
    """(line height, lines, top row, bottom row) of the headline."""
    return (8, 3, 16, 41) if height >= 64 else (7, 2, 8, 22)


def _pages(ride, park_name, width, height):
    """What each page's headline says, as (font key, lines): the ride, over several pages if it's long, then
    its park and last wait, together if there's room."""
    _, room, _, _ = _headline_box(height)

    def wrapped(key, text):
        return wrap_text(loaded_fonts[key], plain_text(text), width - 3, 0, SPACE_PX)

    def split(key, lines):
        return [(key, lines[i:i + room]) for i in range(0, len(lines), room)]

    # "title" is the small font on both boards.
    park, wait = wrapped("title", park_name), wrapped("title", last_wait_text(ride["waitTime"]))
    details = split("title", park + wait) if len(park + wait) <= room else split("title", park) + split("title", wait)
    return split("ride", wrapped("ride", ride["name"])) + details


def _image(shot):
    image = Image.new("RGB", (shot.width, shot.height))
    for at, rgb in shot.px.items():
        image.putpixel(at, rgb)
    return image


def _centred(shot, font, y, rgb, text):
    shot_text(shot, font, (shot.width - get_text_width(font, text, SPACE_PX) + 1) // 2, y, rgb, text)


def _page(content, width, height):
    """The front page without its stamp."""
    shot = Capture(width, height)
    shot_fill(shot, 1, 0, width - 1, height, PAPER)
    if height >= 64:
        _centred(shot, loaded_fonts["headline"], 11, INK, "EXTRA!")
        shot_fill(shot, 3, 13, width - 3, 14, INK)
        shot_fill(shot, 3, 15, width - 3, 16, PRINT)
        for i, y in enumerate(range(45, 62, 3)):  # two columns of small print, ragged at the right
            shot_fill(shot, 4, y, 30 - i * 5 % 7, y + 1, PRINT)
            shot_fill(shot, 34, y, 60 - i * 3 % 8, y + 1, PRINT)
    else:
        shot_fill(shot, 1, 0, width - 1, 8, INK)
        _centred(shot, loaded_fonts["ride"], 7, PAPER, "* EXTRA! *")
    key, lines = content
    step, _, top, bottom = _headline_box(height)
    y = top + (bottom - top - len(lines) * step + 1) // 2
    for line in lines:
        y += step
        _centred(shot, loaded_fonts[key], y - 1, INK, line)
    return _image(shot)


def _spun(page, scale, degrees):
    """page about its middle, `scale` its size and turned, on black."""
    a = math.radians(degrees)
    co, si = math.cos(a) / scale, math.sin(a) / scale
    cx, cy = page.width / 2, page.height / 2
    # Pillow's affine is the inverse: where on the page each pixel of the board comes from.
    return page.transform(page.size, Image.AFFINE,
                          (co, si, cx - co * cx - si * cy, -si, co, cy + si * cx - co * cy), Image.NEAREST)


def _stamp(width, height):
    """(the DOWN stamp as an RGBA picture, where its middle goes on the page)."""
    tall, font = height >= 64, loaded_fonts["stamp"]
    text_w, high = get_text_width(font, "DOWN"), 17 if tall else 10
    shot = Capture(text_w + 6, high)
    shot_fill(shot, 0, 0, shot.width, high, STAMP)
    shot_text(shot, font, 3, high - (4 if tall else 2), PAPER, "DOWN")
    cells = rotate_cells(shot.px, (shot.width / 2, high / 2), STAMP_TILT if tall else 0)
    x0, y0 = min(x for x, _ in cells), min(y for _, y in cells)
    image = Image.new("RGBA", (max(x for x, _ in cells) - x0 + 1, max(y for _, y in cells) - y0 + 1))
    for (x, y), rgb in cells.items():
        image.putpixel((x - x0, y - y0), (*rgb, 255))
    return image, (width // 2, 53 if tall else 27)


def _stamped(page, stamp, centre, size):
    if size != 1.0:
        stamp = stamp.resize((round(stamp.width * size), round(stamp.height * size)), Image.NEAREST)
    image = page.copy()
    image.paste(stamp, (centre[0] - stamp.width // 2, centre[1] - stamp.height // 2), stamp)
    return image

"""
What the race results screens are drawn with: text as a {(x, y): rgb} of its own ink, the layout that spaces it,
and the fireworks night behind it.
"""

import math
import random
from functools import cache

from display.landmarks.marathon import MID_FONT, TINY_FONT
from display.landmarks.wine_and_dine import BIG_FONT, _text_pixels

WIDE_FONT = ("assets/fonts/patched/5x7.bdf", 6)
TINY, SMALL, MID, BIG = TINY_FONT, WIDE_FONT, MID_FONT, BIG_FONT

WHITE, GOLD, ICE, PINK, TEAL = (255, 255, 255), (255, 196, 30), (150, 205, 255), (255, 90, 170), (0, 190, 180)
SOFT, DIM_BAR, PINK_DIM = (175, 165, 215), (55, 45, 90), (120, 30, 90)
DARK_EDGE = (6, 4, 22)
SKY_TOP, SKY_BOTTOM = (0, 0, 18), (38, 10, 70)
STAR_COLORS = ((90, 90, 140), (150, 150, 200), WHITE)


def _glyph(advance, rows):
    return (advance, len(rows), 0, 0, [row.ljust(8, "0") for row in rows], len(rows[0]))


# The 4x6 font's M, N and W all read as an H on the LEDs, and its zero as an 8.
GLYPHS = {
    ord("M"): _glyph(6, ("10001", "11011", "10101", "10001", "10001")),
    ord("N"): _glyph(5, ("1001", "1101", "1011", "1001", "1001")),
    ord("W"): _glyph(6, ("10001", "10001", "10101", "11011", "10001")),
    ord("0"): _glyph(4, ("010", "101", "101", "101", "010")),
}


def _ink(words, font, rgb):
    return _text_pixels(font, words, 32, 0, rgb, shadow=False, own_glyphs=GLYPHS if font is TINY else None)


@cache
def _cap_top(font):
    """The rows a font leaves empty above its capitals and digits."""
    return min(y for _, y in _ink("0", font, WHITE))


def text(words, font, rgb):
    """The words' ink with its left edge at 0 and the capitals' tops at 0; characters the fonts lack are left out."""
    words = "".join(ch for ch in words.upper() if " " <= ch <= "~")
    ink = _ink(words, font, rgb) if words else {}
    if not ink:
        return {}
    left, top = min(x for x, _ in ink), _cap_top(font)
    return {(x - left, y - top): c for (x, y), c in ink.items()}


def size(pixels):
    """(width, height) of pixels that start at 0, 0."""
    if not pixels:
        return 0, 0
    return max(x for x, _ in pixels) + 1, max(y for _, y in pixels) + 1


def fitting(words, fonts, rgb, width=64):
    """The first of the words, in the biggest of the fonts, that fits in width; else the last of both, cut short."""
    for font in fonts:
        for choice in words:
            drawn = text(choice, font, rgb)
            if size(drawn)[0] <= width:
                return drawn
    cut = words[-1]
    while cut and size(text(cut, fonts[-1], rgb))[0] > width:
        cut = cut[:-1].rstrip()
    return text(cut, fonts[-1], rgb)


SCROLL_HOLD = 10  # frames a scrolling name rests at each end; it moves a pixel a frame between


def scroll_frames(pixels, width):
    """The frames one pass of scroll() takes: 0 for pixels that fit in width and so stay put."""
    over_by = size(pixels)[0] - width
    return 2 * SCROLL_HOLD + over_by if over_by > 0 else 0


def scroll(pixels, width, frame):
    """The width-wide window on pixels too wide for it: rest, move to the end, rest, start again."""
    over_by = size(pixels)[0] - width
    off = min(over_by, max(0, frame % scroll_frames(pixels, width) - SCROLL_HOLD))
    return {(x - off, y): c for (x, y), c in pixels.items() if 0 <= x - off < width}


def at(pixels, x, y):
    return {(px + x, py + y): c for (px, py), c in pixels.items()}


def centred(pixels, y):
    return at(pixels, (64 - size(pixels)[0]) // 2, y)


def row(parts, gap):
    """Pieces side by side, tops level."""
    out, x = {}, 0
    for part in parts:
        out.update(at(part, x, 0))
        x += size(part)[0] + gap
    return out


def clock(shown, font, rgb):
    """A time. The big font gets narrow colons, so an hour-long one keeps its margins."""
    if font is not BIG:
        return text(shown, font, rgb)
    parts: list = []
    x, out = 0, {}
    for ch in shown:
        if ch == ":":
            out.update({(x + i, y): rgb for i in (0, 1) for y in (3, 4, 8, 9)})
            x += 4
            continue
        parts = text(ch, font, rgb)
        out.update(at(parts, x, 0))
        x += size(parts)[0] + 2
    return out


def ordinal(value, suffix, big, small, rgb):
    """A place with its suffix raised. The comma is drawn here, a small tailed dot on the digits' baseline."""
    height = size(text("0", big, rgb))[1]
    parts = []
    for n, group in enumerate(f"{value:,}".split(",")):
        if n:
            parts.append({p: rgb for p in ((0, height - 2), (1, height - 2), (1, height - 1), (0, height))})
        parts.append(text(group, big, rgb))
    parts.append(text(suffix, small, rgb))
    return row(parts, 2 if big is BIG else 1)


def stack(pieces, top, bottom):
    """Each piece centred, with the spare rows shared equally above, between and below."""
    spare = (bottom - top + 1) - sum(size(p)[1] for p in pieces)
    count = len(pieces) + 1
    gaps = [spare // count] * count
    extra = spare % count
    outer = [0, count - 1] if extra % 2 == 0 else [count - 1]
    for i in (outer + list(range(1, count - 1)))[:extra]:
        gaps[i] += 1
    layers, y = [], top
    for piece, gap in zip(pieces, gaps, strict=False):
        y += gap
        layers.append(centred(piece, y))
        y += size(piece)[1]
    return layers


def over(layers, words, height):
    """words on top of the layers under them, with a one pixel dark edge so they still read over art."""
    edge = {(x + i, y + j): DARK_EDGE for x, y in words for i in (-1, 0, 1) for j in (-1, 0, 1)}
    covered = edge.keys() | words.keys()
    under = [{p: c for p, c in layer.items() if p not in covered} for layer in layers]
    return [*under, {p: c for p, c in edge.items() if p not in words and 0 <= p[0] < 64 and 0 <= p[1] < height}, words]


def sparkle_rule(y, sparkle_y):
    """The header's gold rule, fading at its ends, and a four-point sparkle in each corner."""
    rule = {}
    for x in range(8, 56):
        k = 1 - abs(x - 31.5) / 24
        rule[(x, y)] = (int(60 + 195 * k), int(30 + 170 * k), int(90 - 40 * k))
    points = ((0, 0, WHITE), (1, 0, PINK), (-1, 0, PINK), (0, 1, PINK), (0, -1, PINK))
    tips = ((2, 0, PINK_DIM), (-2, 0, PINK_DIM), (0, 2, PINK_DIM), (0, -2, PINK_DIM))
    sparkles = {(x + dx, sparkle_y + dy): c for x in (3, 60) for dx, dy, c in points + tips}
    return [rule, sparkles]


def _burst(cx, cy, rgb, radius):
    return {
        (cx + round(d * math.cos(math.radians(a))), cy + round(d * math.sin(math.radians(a)))): rgb
        for a in range(0, 360, 45)
        for d in (radius - 2, radius)
    }


@cache
def _sky(height):
    pixels = {}
    for y in range(height):
        k = y / max(1, height - 1)
        rgb = tuple(round(a + (b - a) * k) for a, b in zip(SKY_TOP, SKY_BOTTOM, strict=True))
        pixels.update({(x, y): rgb for x in range(64)})
    return pixels


@cache
def _stars(height):
    r = random.Random(3)
    return tuple(
        (r.randrange(64), r.randrange(height), r.choice(STAR_COLORS)) for _ in range(14 if height >= 64 else 7)
    )


def backdrop(height, content, t, bursts=()):
    """The night behind a screen at t seconds: sky, twinkling stars, and the bursts (x, y, colour, when) going off.
    Stars and bursts keep two clear pixels from the content, so nothing touches the words."""

    def clear(x, y):
        return all((x + i, y + j) not in content for i in range(-2, 3) for j in range(-2, 3))

    pixels = dict(_sky(height))
    for n, (x, y, rgb) in enumerate(_stars(height)):
        if clear(x, y):
            pixels[(x, y)] = WHITE if (t + n * 0.37) % 2 < 0.3 else rgb
    for cx, cy, rgb, when in bursts:
        if 0 <= t - when < 0.7:
            for (x, y), c in _burst(cx, cy, rgb, 2 + int((t - when) * 6)).items():
                if 0 <= x < 64 and 0 <= y < height and clear(x, y):
                    pixels[(x, y)] = c
    return pixels

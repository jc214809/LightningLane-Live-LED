"""
Station board: split flaps rattle through random letters and settle, left to right and row by row, into
the ride, DOWN, the last wait and the park. A long name turns its pages the same way.
"""

import random
from typing import NamedTuple

from display.display import draw_text, get_text_width, loaded_fonts, plain_text, wrap_text
from display.ride_down.common import fill
from driver import graphics

START_S = 0.3  # blank flaps first
RATTLE_S, PER_LETTER_S = 0.25, 0.05
FLIPS_PER_S = 12
NAME_PAGE_S = 3.0
SCREEN_S = 10
LETTERS = "ABCDEFGHIJKLMNOPRSTUW0123456789"

FLAP_RGB, HINGE_RGB, DOWN_FLAP_RGB = (26, 27, 34), (0, 0, 0), (190, 0, 10)
CREAM, AMBER, WHITE = (255, 232, 180), (255, 176, 0), (255, 255, 255)


class Row(NamedTuple):
    text: str
    font: str  # its key in loaded_fonts
    rgb: tuple
    rows: int  # the flaps' height, the gap under them included
    starts: float  # when they start to rattle


def shortened(text, columns):
    """text in capitals, less its last words until it fits in `columns` ("HOLLYWOOD STUDIOS" is 17), cut if one
    word is still too long."""
    words = plain_text(text).upper().split()
    while len(words) > 1 and len(" ".join(words)) > columns:
        words.pop()
    return " ".join(words)[:columns]


def station_board_screen(ride, park_name):
    """draw(canvas, t) for show_screen."""

    def draw(canvas, t):
        rows, last_change = _rows(canvas, ride, park_name, t)
        y = 2 if canvas.height >= 64 else 0
        for index, row in enumerate(rows):
            _draw_row(canvas, row, index, y, t)
            y += row.rows
        return t < last_change

    return draw


def _rows(canvas, ride, park_name, t):
    """The board's rows at t, and when its last flap settles (never, while a long name turns pages)."""
    tall, wait = canvas.height >= 64, ride["waitTime"]
    small = canvas.width // 4
    name_font, columns = ("ride", canvas.width // 5) if tall else ("flap", small)
    name = plain_text(ride["name"]).upper()
    if max((len(word) for word in name.split()), default=0) > columns:
        name_font, columns = "flap", small  # a word too long for the big flaps
    font = loaded_fonts[name_font]
    lines = [line[:columns] for line in wrap_text(font, name, columns * get_text_width(font, "A"), 0)]
    room = 3 if tall else 2
    pages = [lines[i : i + room] for i in range(0, len(lines), room)] or [[]]
    page = int(max(0.0, t - START_S) / NAME_PAGE_S) if len(pages) > 1 else 0
    shown = pages[page % len(pages)]
    starts = START_S + page * NAME_PAGE_S
    rows = [
        Row(text, name_font, CREAM, 10 if tall else 8, starts + 0.1 * i)
        for i, text in enumerate(shown + [""] * (room - len(shown)))
    ]
    minutes = isinstance(wait, int)
    if tall:
        rows += [
            Row("DOWN", "ride", WHITE, 12, START_S + 0.4),
            Row(shortened(park_name, small), "flap", AMBER, 9, START_S + 0.6),
            Row(f"LAST {wait} MIN" if minutes else shortened(wait, small), "flap", AMBER, 9, START_S + 0.8),
        ]
    else:
        rows += [
            Row(
                f"DOWN  LAST {wait}M" if minutes else f"DOWN {shortened(wait, small - 5)}",
                "flap",
                WHITE,
                8,
                START_S + 0.4,
            ),
            Row(shortened(park_name, small), "flap", AMBER, 8, START_S + 0.6),
        ]
    settled = max(row.starts for row in rows) + RATTLE_S + small * PER_LETTER_S
    return rows, float("inf") if len(pages) > 1 else settled


def _draw_row(canvas, row, index, y, t):
    font = loaded_fonts[row.font]
    cell = get_text_width(font, "A")
    columns = canvas.width // cell
    text, x0 = row.text.center(columns), (canvas.width - columns * cell) // 2
    settled = min(columns, int((t - row.starts - RATTLE_S) / PER_LETTER_S) + 1) if t >= row.starts + RATTLE_S else 0
    bottom, middle = y + row.rows - 1, y + row.rows // 2 - 1
    fill(canvas, x0, y, x0 + columns * cell, bottom, FLAP_RGB)
    down = text.find("DOWN") if row.rgb == WHITE else -1
    if down >= 0:
        fill(canvas, x0 + max(0, down - 1) * cell, y, x0 + min(settled, down + 5) * cell, bottom, DOWN_FLAP_RGB)
    if t < row.starts:
        return
    rattling = random.Random(int(t * FLIPS_PER_S) * 97 + index)  # the same letters for a whole flip
    line = text[:settled] + "".join(rattling.choice(LETTERS) for _ in range(columns - settled))
    baseline = bottom - (2 if row.rows > 9 else 1)
    for i, letter in enumerate(line):
        if letter != " ":
            draw_text(canvas, font, x0 + i * cell, baseline, graphics.Color(*row.rgb), letter)
    fill(canvas, x0 + settled * cell, middle, x0 + columns * cell, middle + 1, HINGE_RGB)

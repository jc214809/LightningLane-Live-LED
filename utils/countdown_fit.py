"""
Whether a trip's name fits on the countdown screen, by the rule display/countdown draws with, so the settings page
(which doesn't load the display code) can show what the board will. Widths come from the board's own BDF fonts.
"""

import functools
import os

from utils import debug

FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fonts", "patched")
# The countdown_label font by board height (display.display.fonts) and the castle beside the words on 32 rows.
LABEL_FONTS = {32: "4x6-legacy.bdf", 64: "5x8.bdf"}
CASTLE_W = 23


@functools.cache
def _advances(path):
    """{codepoint: how far it moves the pen} from a BDF file."""
    widths, code = {}, None
    with open(path, encoding="latin-1") as f:
        for line in f:
            key, _, rest = line.strip().partition(" ")
            if key == "ENCODING":
                code = int(rest.split()[0])
            elif key == "DWIDTH" and code is not None:
                widths[code] = int(rest.split()[0])
    return widths


def board_lines(lines, cols, rows):
    """countdown_message's label lines as a cols x rows board draws them: a name too wide gives way to "DISNEY"."""
    height = 64 if rows >= 64 else 32
    try:
        widths = _advances(os.path.join(FONTS, LABEL_FONTS[height]))
    except (OSError, ValueError) as e:
        debug.warning(f"Countdown preview: can't read the board's font ({e}); showing the name as it is.")
        return lines
    space = max(2, widths.get(ord(" "), 0) // 2)
    room = cols if height == 64 else cols - CASTLE_W - 1
    if len(lines) > 1 and any(sum(space if ch == " " else widths.get(ord(ch), 0) for ch in x) > room for x in lines):
        return (*lines[:-1], "DISNEY")
    return lines

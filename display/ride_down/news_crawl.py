"""
News crawl: a sports-style ticker along the bottom, a section in each park's colour. The park's name fills it,
shrinks to its initials at the left, and that park's news scrolls through beside them.
"""

from display.attractions.attraction_info import SPACE_PX
from display.capture import Capture
from display.display import get_text_width, loaded_fonts, plain_text
from display.motion import ramp, smooth
from display.ride_down.common import last_wait_text, shot_fill, shot_text
from display.ride_down.strip import Strip, columns_of

SPEED_PX_PER_S = 30
INTRO_S, SHRINK_S = 0.8, 0.35
STORY_GAP_PX = 10
TAG_PAD_PX = 3
WHITE, DOWN_RGB = (255, 255, 255), (225, 0, 0)
# A park's initials and colour, by a word of its name. The colours all let the red DOWN block show.
PARKS = {
    "Magic Kingdom": ("MK", (0, 70, 220)),
    "EPCOT": ("EP", (90, 20, 170)),
    "Hollywood": ("HS", (150, 80, 0)),
    "Animal Kingdom": ("AK", (0, 70, 110)),
}
OTHER_RGB = (60, 70, 90)


def park_style(park_name):
    """(initials, colour) for a park's section."""
    for word, style in PARKS.items():
        if word.lower() in park_name.lower():
            return style
    return "".join(w[0] for w in park_name.split())[:2].upper(), OTHER_RGB


class NewsCrawl(Strip):
    def __init__(self, news, width, height):
        rows = 13 if height >= 64 else 9
        self.width = width
        parks = {}
        for ride, park_name in news:
            parks.setdefault(plain_text(park_name), []).append(ride)
        self.sections, total = [], 0.0
        for park_name, rides in parks.items():
            section = _Section(park_name, rides, width, rows)
            section.starts = total
            total += section.lasts
            self.sections.append(section)
        super().__init__(width, height, rows, total)

    def column(self, x):
        section = [s for s in self.sections if s.starts <= self.t][-1]
        t = self.t - section.starts
        # The white line along the top, then the park's colour all the way across.
        lit = {0: WHITE, **{row: section.rgb for row in range(1, self.rows)}}
        if t < INTRO_S:
            return {**lit, **section.title[x]}
        edge = round(self.width + (section.tag_w - self.width) * smooth(ramp(t, INTRO_S, SHRINK_S)))
        if x < edge:
            return {**lit, **(section.tag[x] if edge == section.tag_w else {})}
        at = x - self.width + int((t - INTRO_S - SHRINK_S) * SPEED_PX_PER_S)
        if t >= INTRO_S + SHRINK_S and x > section.tag_w and 0 <= at < len(section.message):
            lit.update(section.message[at])
        return lit


class _Section:
    """One park's part of the ticker: its full-width title, its tag and its news, as columns."""

    def __init__(self, park_name, rides, width, rows):
        font = loaded_fonts["ride"]
        baseline = rows - (3 if rows > 9 else 1)
        initials, self.rgb = park_style(park_name)

        def wide(text):
            return get_text_width(font, text, SPACE_PX)

        def block(label, block_w, rgb):
            shot = Capture(width, rows)
            shot_fill(shot, 0, 1, block_w, rows, rgb)
            shot_text(shot, font, (block_w - wide(label) + 1) // 2, baseline, WHITE, label)
            return columns_of(shot)

        title = park_name if wide(park_name) <= width else park_name.split()[0]
        self.title = block(title, width, self.rgb)
        self.tag_w = wide(initials) + TAG_PAD_PX
        self.tag = block(initials, self.tag_w, tuple(c // 2 for c in self.rgb))

        stories = [(f"{plain_text(r['name'])} is ", "DOWN", f". {last_wait_text(r['waitTime'])}.") for r in rides]
        length = sum(wide("".join(s)) for s in stories) + STORY_GAP_PX * (len(stories) - 1)
        message, x = Capture(length, rows), 0
        for lead, down, tail in stories:
            shot_text(message, font, x, baseline, WHITE, lead)
            x += wide(lead)
            shot_fill(message, max(0, x - 1), 1, x + wide(down) + 1, rows, DOWN_RGB)
            shot_text(message, font, x, baseline, WHITE, down)
            x += wide(down)
            shot_text(message, font, x, baseline, WHITE, tail)
            x += wide(tail) + STORY_GAP_PX
        self.message = columns_of(message)
        self.starts = 0.0
        self.lasts = INTRO_S + SHRINK_S + (width - self.tag_w + length) / SPEED_PX_PER_S

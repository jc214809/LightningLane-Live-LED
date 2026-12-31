"""
A strip along the bottom of the board for several rides going down at once, while the ride screens carry on
behind it. The ride's wait bar stays where it is; only its text moves, and only if the strip would cover it.
Monorail and NewsCrawl are the two.
"""

import time

from display.attractions.attraction_info import scroll_offset
from display.capture import capture_screen
from display.pixels import paint

# The longest step the strip takes between two frames: it waits out a fireworks show rather than missing it.
MAX_STEP_S = 0.25
RIDE_FPS = 15  # how often a ride screen that's moving is redrawn behind the strip (it's drawn in Python)
TEXT_PX_PER_S = 16  # how fast the ride's text gets out of the way, and comes back


def bar_rows(height):
    """Rows the wait bar takes at the bottom of a ride screen (attraction_info.draw_wait_bar)."""
    return 2 if height >= 64 else 1


class Strip:
    """Made from (news, width, height), news being [(ride, park name)] as updater.ride_news.rides_down gives it.
    It runs for `running_s`; its clock is the frames it's drawn in. It is `rows` tall and ends `foot` rows above
    the bottom of the board. A subclass gives column(x): column x of the strip now, as {row: rgb} from its top
    row; the rest is BACKGROUND, or left as the ride screen has it when that is None."""

    BACKGROUND = (0, 0, 0)

    def __init__(self, width, height, rows, running_s, foot=0):
        self.width, self.height, self.rows = width, height, rows
        self.top = height - foot - rows
        self.duration = running_s
        self.t = 0.0
        self._last = None

    @property
    def running(self):
        return self.t < self.duration

    def column(self, x):
        raise NotImplementedError

    def draw(self, canvas):
        """The strip, over whatever the canvas has there; moves it on."""
        now = time.monotonic()
        if self._last is not None:
            self.t += min(now - self._last, MAX_STEP_S)
        self._last = now
        if not self.running:
            return
        for x in range(self.width):
            column = self.column(x)
            for row in range(self.rows):
                rgb = column.get(row, self.BACKGROUND)
                if rgb:
                    canvas.SetPixel(x, self.top + row, *rgb)

    def above(self, draw_ride):
        """draw_ride with its text kept clear of the strip while it runs, then as it is."""
        kept = {}

        def draw(canvas, t):
            if not self.running:
                return draw_ride(canvas, t)
            step = int(t * RIDE_FPS)
            if kept.get("step") != step and kept.get("moving", True):

                def note_moving(shot, at):
                    kept["moving"] = draw_ride(shot, at)

                # Captured: rgbmatrix's own text only goes on its own canvas, which can't be read back to move it.
                kept["picture"] = capture_screen(note_moving, step / RIDE_FPS, self.width, self.height)
                kept["step"] = step
            paint(canvas, self._cleared(kept["picture"]), self.width, self.height)
            return True

        return draw

    def _cleared(self, picture):
        """The ride screen's pixels with its text moved up out of the strip's way. Text too tall for the room
        that's left scrolls in it."""
        # The wait bar, when there is one, starts at column 0 of the bottom row: it and its forecast tick stay.
        foot = self.height - (bar_rows(self.height) + 1 if (0, self.height - 1) in picture else 0)
        text = {at: rgb for at, rgb in picture.items() if at[1] < foot}
        if not text:
            return picture
        first, end = min(y for _, y in text), max(y for _, y in text) + 1
        need = end - (self.top - 1)  # a blank row between the text and the strip
        if need <= 0:
            return picture
        shift = max(0, min(need, int(self.t * TEXT_PX_PER_S), int((self.duration - self.t) * TEXT_PX_PER_S)))
        floor = foot
        if need > first and shift >= first:
            shift = first + scroll_offset(max(0.0, self.t - first / TEXT_PX_PER_S), need - first)
            floor = self.top  # nothing shows through the gaps in the strip
        moved = {at: rgb for at, rgb in picture.items() if at[1] >= foot}
        moved.update({(x, y - shift): rgb for (x, y), rgb in text.items() if 0 <= y - shift < floor})
        return moved


def columns_of(shot):
    """A Capture as a list of its columns, {row: rgb} each."""
    columns = [{} for _ in range(shot.width)]
    for (x, y), rgb in shot.px.items():
        columns[x][y] = rgb
    return columns

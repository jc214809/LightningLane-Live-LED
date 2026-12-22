"""
A strip along the bottom of the board for several rides going down at once, while the ride screens carry on
in the rows above it. Monorail and NewsCrawl are the two.
"""

import time

from display.capture import capture_screen
from display.motion import ease_out, ramp
from display.pixels import paint

RISE_S = 0.4
# The longest step the strip takes between two frames: it waits out a fireworks show rather than missing it.
MAX_STEP_S = 0.25
RIDE_FPS = 15  # how often a ride screen that's moving is redrawn above the strip (it's drawn in Python)


class Strip:
    """Made from (news, width, height), news being [(ride, park name)] as updater.ride_news.rides_down gives it.
    It rises, runs for `running_s` and sinks; its clock is the frames it's drawn in. A subclass gives column(x):
    column x of the strip now, as {row: rgb} from its top row; the rest is BACKGROUND."""

    BACKGROUND = (0, 0, 0)

    def __init__(self, width, height, rows, running_s):
        self.width, self.height, self.rows = width, height, rows
        self.duration = RISE_S + running_s + RISE_S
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
        up = ease_out(ramp(self.t, 0, RISE_S)) - ease_out(ramp(self.t, self.duration - RISE_S, RISE_S))
        top = self.height - round(self.rows * up)
        for x in range(self.width):
            column = self.column(x)
            for row in range(self.height - top):
                canvas.SetPixel(x, top + row, *column.get(row, self.BACKGROUND))

    def above(self, draw_ride):
        """draw_ride laid out in the rows above the strip while it runs, then on the whole board."""
        kept = {}

        def draw(canvas, t):
            if not self.running:
                return draw_ride(canvas, t)
            step = int(t * RIDE_FPS)
            if kept.get("step") != step and kept.get("moving", True):

                def note_moving(shot, at):
                    kept["moving"] = draw_ride(shot, at)

                # Captured: rgbmatrix's own text only goes on its own canvas, which can't be made shorter.
                kept["picture"] = capture_screen(note_moving, step / RIDE_FPS, self.width, self.height - self.rows)
                kept["step"] = step
            paint(canvas, kept["picture"], self.width, self.height - self.rows)
            return True

        return draw


def columns_of(shot):
    """A Capture as a list of its columns, {row: rgb} each."""
    columns = [{} for _ in range(shot.width)]
    for (x, y), rgb in shot.px.items():
        columns[x][y] = rgb
    return columns

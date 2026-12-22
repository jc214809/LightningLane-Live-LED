"""
Monorail: for several rides going down at once. One train glides along the bottom of the board, a coach
each for the ride, DOWN, its park and its last wait, while the ride screens carry on in the rows above.
"""
import time

from display import capture
from display.attractions.attraction_info import SPACE_PX
from display.capture import Capture, capture_screen
from display.display import get_text_width, loaded_fonts, plain_text
from display.motion import ease_out, ramp
from display.pixels import paint
from display.ride_down.common import last_wait_text
from driver import graphics

SPEED_PX_PER_S = 30
RISE_S = 0.4
NOSE_PX, COUPLING_PX, PAD_PX = 14, 2, 4
# The longest step the train takes between two frames: it waits out a fireworks show rather than missing it.
MAX_STEP_S = 0.25
RIDE_FPS = 15  # how often a ride screen that's moving is redrawn above the train (it's drawn in Python)

BODY, STRIPE, DOWN_COACH = (225, 230, 240), (0, 90, 230), (210, 0, 15)
WINDOW, COUPLING, BEAM = (20, 40, 80), (70, 74, 84), (120, 125, 135)
TEXT, DOWN_TEXT = (0, 20, 70), (255, 255, 255)


class Monorail:
    """news: [(ride, park name)], as updater.ride_news.rides_down gives them. Its clock is the frames it's drawn in."""

    def __init__(self, news, width, height):
        self.width, self.height = width, height
        self.rows = 14 if height >= 64 else 10
        self.columns = _train(news, self.rows - 2)
        self._crossing_s = (width + len(self.columns)) / SPEED_PX_PER_S
        self.duration = RISE_S + self._crossing_s + RISE_S
        self.t = 0.0
        self._last = None

    @property
    def running(self):
        return self.t < self.duration

    def draw(self, canvas):
        """The strip along the bottom, over whatever the canvas has there; moves the train on."""
        now = time.monotonic()
        if self._last is not None:
            self.t += min(now - self._last, MAX_STEP_S)
        self._last = now
        if not self.running:
            return
        up = ease_out(ramp(self.t, 0, RISE_S)) - ease_out(ramp(self.t, self.duration - RISE_S, RISE_S))
        top = self.height - round(self.rows * up)
        front = self.width - int((self.t - RISE_S) * SPEED_PX_PER_S)
        for x in range(self.width):
            column = self.columns[x - front] if 0 <= x - front < len(self.columns) else {}
            for row in range(self.height - top):
                rgb = BEAM if row == self.rows - 1 else column.get(row - 1, (0, 0, 0))
                canvas.SetPixel(x, top + row, *rgb)

    def above(self, draw_ride):
        """draw_ride laid out in the rows above the strip while the train runs, then on the whole board."""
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


def _train(news, tall):
    """The whole train as columns, {row: rgb} each, `tall` rows high."""
    font = loaded_fonts["ride"]
    coaches = []
    for ride, park_name in news:
        coaches += [(plain_text(ride["name"]), False), ("DOWN", True), (plain_text(park_name), False),
                    (last_wait_text(ride["waitTime"]), False)]
    widths = [get_text_width(font, text, SPACE_PX) + 2 * PAD_PX for text, _ in coaches]
    train = Capture(2 * NOSE_PX + sum(widths) + COUPLING_PX * (len(coaches) - 1), tall)

    def block(x0, x1, y0, y1, rgb):
        for x in range(x0, x1):
            for y in range(y0, y1):
                train.SetPixel(x, y, *rgb)

    for i in range(NOSE_PX):
        slope = round((1 - i / (NOSE_PX - 1)) ** 2 * (tall - 3))
        for x in (i, train.width - 1 - i):
            block(x, x + 1, slope, tall - 1, BODY)
            block(x, x + 1, tall - 1, tall, STRIPE)
            if 5 <= i <= 10:
                block(x, x + 1, slope + 1, tall // 2 + 1, WINDOW)
    x = NOSE_PX
    for (text, down), coach in zip(coaches, widths):
        if x > NOSE_PX:
            block(x, x + COUPLING_PX, 2, tall - 1, COUPLING)
            x += COUPLING_PX
        block(x, x + coach, 0, tall - 1, DOWN_COACH if down else BODY)
        block(x, x + coach, tall - 1, tall, STRIPE)
        at = x + PAD_PX
        for word in text.split(" "):
            capture.draw_text(train, font, at, tall - (3 if tall > 9 else 2),
                              graphics.Color(*(DOWN_TEXT if down else TEXT)), word)
            at += get_text_width(font, word) + SPACE_PX
        x += coach
    columns = [{} for _ in range(train.width)]
    for (x, y), rgb in train.px.items():
        columns[x][y] = rgb
    return columns

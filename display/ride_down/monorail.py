"""
Monorail: a train for every ride that went down drives along the top of the wait bar, a coach each for the
ride, DOWN, its park and its last wait.
"""

from display.attractions.attraction_info import SPACE_PX
from display.capture import Capture
from display.display import get_text_width, loaded_fonts, plain_text
from display.ride_down.common import last_wait_text, shot_fill, shot_text
from display.ride_down.strip import Strip, bar_rows, columns_of

SPEED_PX_PER_S = 30
NOSE_PX, COUPLING_PX, PAD_PX = 14, 2, 4
GAP_PX = 28  # bare track between one ride's train and the next

BODY, STRIPE, DOWN_COACH = (225, 230, 240), (0, 90, 230), (210, 0, 15)
WINDOW, COUPLING = (20, 40, 80), (70, 74, 84)
TEXT, DOWN_TEXT = (0, 20, 70), (255, 255, 255)


class Monorail(Strip):
    BACKGROUND = None  # only the train is drawn: the ride screen shows round it

    def __init__(self, news, width, height):
        rows = 12 if height >= 64 else 8
        self.columns = []
        for item in news:
            self.columns += ([{}] * GAP_PX if self.columns else []) + _train(*item, rows)
        super().__init__(width, height, rows, (width + len(self.columns)) / SPEED_PX_PER_S, foot=bar_rows(height))

    def column(self, x):
        at = x - self.width + int(self.t * SPEED_PX_PER_S)
        return self.columns[at] if 0 <= at < len(self.columns) else {}


def _train(ride, park_name, tall):
    """One ride's train as columns, {row: rgb} each, `tall` rows high."""
    font = loaded_fonts["ride"]
    coaches = [
        (plain_text(ride["name"]), False),
        ("DOWN", True),
        (plain_text(park_name), False),
        (last_wait_text(ride["waitTime"]), False),
    ]
    widths = [get_text_width(font, text, SPACE_PX) + 2 * PAD_PX for text, _ in coaches]
    train = Capture(2 * NOSE_PX + sum(widths) + COUPLING_PX * (len(coaches) - 1), tall)

    def block(x0, x1, y0, y1, rgb):
        shot_fill(train, x0, y0, x1, y1, rgb)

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
        shot_text(train, font, x + PAD_PX, tall - (3 if tall > 9 else 2), DOWN_TEXT if down else TEXT, text)
        x += coach
    return columns_of(train)

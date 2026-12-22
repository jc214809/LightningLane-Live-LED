"""
News crawl: a red strip rises along the bottom, flashes BREAKING NEWS, then each ride's story scrolls through once.
"""

from display.attractions.attraction_info import SPACE_PX
from display.capture import Capture
from display.display import get_text_width, loaded_fonts, plain_text
from display.ride_down.common import last_wait_text, shot_text
from display.ride_down.strip import RISE_S, Strip, columns_of

SPEED_PX_PER_S = 32
LABEL_S, FLASH_S, FLASH_ON_S = 1.5, 0.5, 0.36
STORY_GAP_PX = 16
RED, WHITE = (215, 0, 20), (255, 255, 255)


def story(ride, park_name):
    return f"{plain_text(ride['name'])} is DOWN at {plain_text(park_name)}. {last_wait_text(ride['waitTime'])}."


class NewsCrawl(Strip):
    BACKGROUND = RED

    def __init__(self, news, width, height):
        rows = 13 if height >= 64 else 9
        font, baseline = loaded_fonts["ride"], rows - (3 if height >= 64 else 1)
        stories = [story(*item) for item in news]
        widths = [get_text_width(font, text, SPACE_PX) for text in stories]
        crawl = Capture(sum(widths) + STORY_GAP_PX * (len(stories) - 1), rows)
        x = 0
        for text, wide in zip(stories, widths):
            shot_text(crawl, font, x, baseline, WHITE, text)
            x += wide + STORY_GAP_PX
        label = Capture(width, rows)
        title = "BREAKING NEWS"
        shot_text(label, font, (width - get_text_width(font, title, SPACE_PX) + 1) // 2, baseline, WHITE, title)
        self.columns, self.label = columns_of(crawl), columns_of(label)
        super().__init__(width, height, rows, LABEL_S + (width + crawl.width) / SPEED_PX_PER_S)

    def column(self, x):
        t = self.t - RISE_S
        if t < LABEL_S:
            lit = self.label[x] if t % FLASH_S < FLASH_ON_S else {}
        else:
            at = x - self.width + int((t - LABEL_S) * SPEED_PX_PER_S)
            lit = self.columns[at] if 0 <= at < len(self.columns) else {}
        return {0: WHITE, **lit}

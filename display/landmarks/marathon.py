"""
Walt Disney World Marathon Weekend 2027: one landmark per race, for its race day
(utils/special_events.py DATED_LANDMARKS). They all play the same way: the characters, a hop, then one
of three transitions, picked at random each showing, to a card with the race's details.

  peek   they peek in from the sides, come together, then part like curtains over the card
  shine  a glint sweeps across them, then the screen flips over like a playing card
  run    they jog in place, then run off and pull the card in behind them

The art is in marathon_art_32.py and marathon_art_64.py.
"""

from display.landmarks import marathon_art_32, marathon_art_64
from display.landmarks.scene import Landmark
from display.landmarks.wine_and_dine import BIG_FONT, SMALL_FONT, _text_pixels
from display.pixels import art_pixels

MID_FONT = ("assets/fonts/patched/7x13B.bdf", 11)
TINY_FONT = ("assets/fonts/patched/4x6.bdf", 5)

WHITE, GOLD, ICE = (255, 255, 255), (255, 200, 40), (150, 200, 255)
BLACK = (0, 0, 0)


def _glyph(advance, rows):
    """A replacement letter in capture's glyph form, sitting on the baseline."""
    return (advance, len(rows), 0, 0, [row.ljust(8, "0") for row in rows], len(rows[0]))


# The fonts' own small N reads as an M on the LEDs.
OWN_GLYPHS = {
    TINY_FONT: {ord("N"): _glyph(5, ("1001", "1101", "1011", "1001", "1001"))},
    SMALL_FONT: {ord("N"): _glyph(6, ("10001", "11001", "10101", "10011", "10001", "10001"))},
}

TRANSITION_NAMES = ("peek", "shine", "run")
FPS = 10  # the scene's steps a second
PEEK_IN = (26, 20, 16, 16, 16, 16, 16, 16, 20, 26, 26, 26, 16, 8, 3, 0)  # how far out they are
HOP = {32: (-1, -2, -2, -1, 0), 64: (-1, -3, -4, -2, 0)}
GLINT = {32: range(-6, 100, 6), 64: range(-6, 132, 8)}
GLINT_W = 5
SQUASH_OUT, SQUASH_IN = (0.85, 0.6, 0.35, 0.1), (0.1, 0.35, 0.6, 0.85)
PART_STEPS, RUN_STEPS = 12, 18


def _ease(k):
    return k * k * (3 - 2 * k)


class MarathonLandmark(Landmark):
    """The shared scene. A subclass names its art (RACE) and gives its card's lines."""

    SCREEN_S = 10.0
    ABSTRACT = True  # only the races below are landmarks (tools/frame_hashes.py skips this one)
    RACE = ""
    # {board height: ((font, text, top row, rgb), ...)}, each line centred
    CARD = {}

    def build(self):
        size = 64 if self.height >= 64 else 32
        art = (marathon_art_64 if size == 64 else marathon_art_32).ART[self.RACE]
        colors = {**art["colors"], "K": BLACK}
        self.size = size
        self.parts = [dict(art_pixels(rows, x, y, colors)) for x, y, rows in art["parts"]]
        self.sky = {(x, y): art["sky"] for x in range(self.width) for y in range(self.height)}
        self.card = dict(self.sky)
        for font, text, top, rgb in self.CARD[size]:
            pixels = _text_pixels(font, text, self.width / 2, top, rgb, own_glyphs=OWN_GLYPHS.get(font))
            self.card.update(pixels)
        self.how = self.rng.choice(TRANSITION_NAMES)
        self.steps = getattr(self, f"_{self.how}")()

    # Each step is a function returning that moment's pixels; the card holds after the last.

    def _picture(self, offsets=None, base=None):
        """The characters, each shifted by its (dx, dy), over `base` (the plain background)."""
        out = dict(self.sky if base is None else base)
        for part, (dx, dy) in zip(self.parts, offsets or [(0, 0)] * len(self.parts), strict=True):
            for (x, y), rgb in part.items():
                self.put(out, x + dx, y + dy, rgb)
        return out

    def _apart(self, distance):
        """Offsets that move a pair out to both sides; a character on its own goes left."""
        if len(self.parts) == 1:
            return [(-distance, 0)]
        return [(-distance, 0), (distance, 0)]

    def hop_offsets(self, part):
        """The part's hop, row by row: as high as there's room above it. One that already touches
        the top still hops a row, losing that row for a moment."""
        room = max(1, min(y for _, y in part))
        return [max(d, -room) for d in HOP[self.size]]

    def _bounce(self):
        """Each character hops in turn, twice round."""
        steps = []
        for _ in range(2):
            for who, part in enumerate(self.parts):
                for dy in self.hop_offsets(part):
                    offsets = [(0, dy if i == who else 0) for i in range(len(self.parts))]
                    steps.append(lambda offsets=offsets: self._picture(offsets))
        return steps

    def _hold(self, count):
        return [self._picture] * count

    def _peek(self):
        enter = [[(dx if len(self.parts) > 1 else -dx, dy) for dx, dy in self._apart(d)] for d in PEEK_IN]
        # A character on its own peeks in from the right.
        steps = [lambda: dict(self.sky)] * 5
        steps += [lambda offsets=offsets: self._picture(offsets) for offsets in enter]
        steps += self._bounce() + self._hold(6)
        for i in range(1, PART_STEPS + 1):
            d = round(64 * _ease(i / PART_STEPS))
            steps.append(lambda d=d: self._picture(self._apart(d), base=self.card))
        return steps

    def _shine(self):
        steps = self._hold(5) + self._bounce() + self._hold(2)
        steps += [lambda s=s: self._glint(s) for s in GLINT[self.size]]
        steps += self._hold(3)
        steps += [lambda w=w: self._squash(self._picture(), w) for w in SQUASH_OUT]
        steps += [lambda w=w: self._squash(self.card, w) for w in SQUASH_IN]
        return steps

    def _run(self):
        steps = self._hold(8) + self._bounce() + self._hold(4)
        return steps + [lambda i=i: self._run_off(i) for i in range(1, RUN_STEPS + 1)]

    def _glint(self, at):
        """The picture with a bright diagonal band starting at column+row `at`."""
        out = self._picture()
        for part in self.parts:
            for (x, y), rgb in part.items():
                if rgb != BLACK and 0 <= x + y - at < GLINT_W:
                    out[(x, y)] = tuple(min(255, v + 150) for v in rgb)
        return out

    def _squash(self, picture, width):
        """`picture` narrowed around the middle to `width` of the board: one side of the flip."""
        out = dict(self.sky)
        middle = (self.width - 1) / 2
        for x in range(self.width):
            if abs(x - middle) <= width * self.width / 2:
                source = min(self.width - 1, max(0, round(middle + (x - middle) / width)))
                for y in range(self.height):
                    out[(x, y)] = picture[(source, y)]
        return out

    def _run_off(self, i):
        """Step i of running off to the right, the card showing behind them."""
        d = round(66 * _ease(i / RUN_STEPS))
        base = dict(self.sky)
        base.update({(x, y): rgb for (x, y), rgb in self.card.items() if x < d - 2})
        return self._picture([(d, -((i + 2 * j) % 4 < 2)) for j in range(len(self.parts))], base=base)

    def frame(self, t):
        step = int(t * FPS)
        return self.steps[step]() if step < len(self.steps) else dict(self.card)


def _race_card(date, name, start):
    """The card of a one-day race: its date, its name and when it starts."""
    return {
        32: (
            (TINY_FONT, date, 1, WHITE),
            (BIG_FONT if len(name) < 4 else MID_FONT, name, 8, GOLD),
            (TINY_FONT, f"START {start}", 25, ICE),
        ),
        64: (
            (SMALL_FONT, date, 6, WHITE),
            (BIG_FONT if len(name) < 4 else MID_FONT, name, 23, GOLD),
            (SMALL_FONT, "START", 46, ICE),
            (SMALL_FONT, start, 55, ICE),
        ),
    }


def _challenge_card(days, name, miles):
    """The card of a challenge, which is run over several days."""
    return {
        32: (
            (TINY_FONT, days, 1, WHITE),
            (SMALL_FONT, name, 8, GOLD),
            (SMALL_FONT, "CHALLENGE", 16, GOLD),
            (TINY_FONT, f"{miles} MILES", 24, ICE),
        ),
        64: (
            (SMALL_FONT, days, 6, WHITE),
            (MID_FONT, name, 19, GOLD),
            (SMALL_FONT, "CHALLENGE", 34, GOLD),
            (SMALL_FONT, f"{miles} MILES", 50, ICE),
        ),
    }


class Pluto5KLandmark(MarathonLandmark):
    RACE = "pluto"
    CARD = _race_card("THU JAN 7", "5K", "4:30 AM")


class ChipAndDale10KLandmark(MarathonLandmark):
    RACE = "chipdale"
    CARD = _race_card("FRI JAN 8", "10K", "5:00 AM")


class DonaldAndDaisyHalfLandmark(MarathonLandmark):
    RACE = "half"
    CARD = {
        32: (
            (TINY_FONT, "SAT JAN 9", 1, WHITE),
            (SMALL_FONT, "HALF", 8, GOLD),
            (SMALL_FONT, "MARATHON", 16, GOLD),
            (TINY_FONT, "START 5:00 AM", 24, ICE),
        ),
        64: (
            (SMALL_FONT, "SAT JAN 9", 6, WHITE),
            (MID_FONT, "HALF", 18, GOLD),
            (MID_FONT, "MARATHON", 32, GOLD),
            (SMALL_FONT, "START", 46, ICE),
            (SMALL_FONT, "5:00 AM", 55, ICE),
        ),
    }


class MickeyAndMinnieMarathonLandmark(MarathonLandmark):
    RACE = "marathon"
    CARD = _race_card("SUN JAN 10", "MARATHON", "4:30 AM")


class GoofyChallengeLandmark(MarathonLandmark):
    RACE = "goofy"
    CARD = _challenge_card("SAT + SUN", "GOOFY", "39.3")


class DopeyChallengeLandmark(MarathonLandmark):
    RACE = "dopey"
    CARD = _challenge_card("THU - SUN", "DOPEY", "48.6")

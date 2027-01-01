"""
The race results screens: one runner's race at a time, each screen under a header saying who and which race.

A scene is a list of layers, each a {(x, y): rgb} of one thing (header, medal, a line of text), so the tests can
prove that no two overlap at either board size. race_screens() lists the screens a result has the data for.
"""

import os
from datetime import date

from display.animation import show_screen
from display.animation.motion import COVER_S, WIPE_S
from display.landmarks.marathon import MID_FONT, TINY_FONT
from display.landmarks.wine_and_dine import _text_pixels
from display.motion import ease_out, ramp
from display.pixels import art_pixels
from display.race_art import race_art, tall_race_art
from utils import debug, heartbeat, race_stats
from utils.config import CONFIG_FILE
from utils.race_results import RESULTS_FILE, WEEKENDS_FILE, load_results, load_weekends, recent_results

WHITE, GOLD, ICE, BLUE = (255, 255, 255), (255, 200, 40), (150, 200, 255), (90, 210, 255)
RED, GREEN, DIM, SKIN = (230, 20, 20), (60, 220, 90), (60, 60, 75), (255, 220, 180)
FPS = 10
SCREEN_S = 3.5  # the least a screen is shown
HOLD_S = 3.0  # and the least it stays once its animation is over
# When each screen's animation is over, in seconds; "pace" depends on its bars (_settled). The runner has left the
# board by 2.6; the medal's shine and your blinking dot go on for as long as the screen does.
SETTLE_S = {"race": 2.6, "art": 0, "runner": 2.6, "time": 2.0, "places": 1.5, "place0": 1.5, "place1": 1.5, "beat": 2.2}


def _glyph(advance, rows):
    return (advance, len(rows), 0, 0, [row.ljust(8, "0") for row in rows], len(rows[0]))


# The 4x6 font's M, N and W all read as an H on the LEDs, and its zero as an 8.
GLYPHS = {
    ord("M"): _glyph(6, ("10001", "11011", "10101", "10001", "10001")),
    ord("N"): _glyph(5, ("1001", "1101", "1011", "1001", "1001")),
    ord("W"): _glyph(6, ("10001", "10001", "10101", "11011", "10001")),
    ord("0"): _glyph(4, ("010", "101", "101", "101", "010")),
}
RUNNER = (
    ("..CC.", "..CCC", "..WW.", ".RRR.", "W.RRW", "..RR.", ".B..B", "B...."),
    ("..CC.", "..CCC", "..WW.", "..RR.", ".WRR.", "..RRW", "..BB.", "..B.B"),
)
RUNNER_COLORS = {"C": (255, 215, 0), "W": SKIN, "R": RED, "B": ICE}


def _width(text):
    glyphs = [GLYPHS.get(ord(ch)) for ch in text]
    return sum(g[0] if g else 4 for g in glyphs) - 1


def fit(text, width=64):
    """text cut to what fits in width pixels; characters the font lacks are left out."""
    text = "".join(ch for ch in text.upper() if " " <= ch <= "~")
    while text and _width(text) > width:
        text = text[:-1].rstrip()
    return text


def _text(text, center_x, top, rgb):
    return _text_pixels(TINY_FONT, fit(text), center_x, top, rgb, shadow=False, own_glyphs=GLYPHS)


def _big(text, center_x, top, rgb):
    return _text_pixels(MID_FONT, text, center_x, top, rgb, shadow=False)


def _rect(x, y, width, height, rgb):
    return {(x + i, y + j): rgb for i in range(width) for j in range(height)}


def _ease(frame, frames, delay=0):
    return ease_out(ramp(frame, delay, frames))


def _art(item):
    return race_art(item["weekend"], item["race"])


def _header(item, height):
    """The name and the race over a gold rule, and the checkered finish line along the bottom."""
    title = _text(item["name"] if _width(item["name"].upper()) <= 64 else item["name"].split()[0], 32, 0, WHITE)
    rows = 2 if height >= 64 else 1
    checker = {(x, height - rows + y): WHITE for x in range(64) for y in range(rows) if (x + y) % 2 == 0}
    return [title, _text(item["label"], 32, 6, ICE), _rect(0, 12, 64, 1, GOLD), checker]


def _runner(frame, top, scale):
    """The little runner crossing the board."""
    runner = dict(art_pixels(RUNNER[(frame // 2) % 2], frame * 3 - 6 * scale, top, RUNNER_COLORS, scale))
    return {p: c for p, c in runner.items() if 0 <= p[0] < 64}


def _date(item):
    return f"{item['day']:%a %b} {item['day'].day}"


def _race_64(item, frame):
    big = tall_race_art(item["weekend"], item["race"])
    if big:
        return [*_header(item, 64), big]
    art = _art(item)
    layers = _header(item, 64)
    if art:
        layers.append({(x, y + 14): c for (x, y), c in art.items()})
        return [*layers, _text(_date(item), 32, 48, WHITE), _runner(frame, 54, 1)]
    return [*layers, _text(_date(item), 32, 20, WHITE), _runner(frame, 40, 2)]


def _art_32(item, frame):
    return [_art(item) or {}]


def _runner_32(item, frame):
    return [*_header(item, 32), _runner(frame, 15, 2)]


def _medal(x, y, frame):
    """A plain finisher's medal, 12 wide: a short ribbon over a disc that a band of light crosses."""
    ribbon = {}
    for r in range(4):
        for i in range(3):
            ribbon[(x + 1 + r // 2 + i, y + r)] = RED
            ribbon[(x + 10 - r // 2 - i, y + r)] = (30, 80, 220)
    disc = {}
    band = (frame % 14) * 3 - 6
    for dy in range(12):
        for dx in range(12):
            from_middle = (dx - 5.5) ** 2 + (dy - 5.5) ** 2
            if from_middle <= 36:
                rgb = (180, 130, 0) if from_middle > 20 else GOLD
                if abs(dx - 5.5) + abs(dy - 5.5) <= 3:
                    rgb = WHITE
                if 0 <= dx + dy - band < 4:
                    rgb = (min(255, rgb[0] + 110), min(255, rgb[1] + 110), min(255, rgb[2] + 110))
                disc[(x + dx, y + 4 + dy)] = rgb
    return ribbon | disc


def _time(item, frame, height):
    result = item["result"]
    total = race_stats.seconds(result.get("time"))
    shown = race_stats.clock(round(total * _ease(frame, 20))) if total else str(result.get("time"))
    per_mile = race_stats.pace(result, race_stats.miles(item["label"]))
    each = f"{race_stats.clock(round(per_mile))}/MI" if per_mile and frame >= 20 else ""
    layers = _header(item, height)
    if height >= 64:
        return [*layers, _medal(26, 16, frame), _big(shown, 32, 37, GOLD), _text(each, 32, 52, BLUE)]
    # Beside the medal while the time leaves room for it; a longer one takes the middle.
    medal = _medal(0, 14, frame) if len(str(result.get("time"))) <= 7 else {}
    center = 38 if medal else 32
    return [*layers, medal, _big(shown, center, 12, GOLD), _text(each, center, 25, BLUE)]


def _place_rows(item):
    """[(heading, "819 OF 1,738", share of the field beaten or None, bar colour)] for the places known."""
    result = item["result"]
    rows = []
    for heading, place_key, field_key, colour in (
        (race_stats.division_name(result.get("division")), "division_place", "division_finishers", GOLD),
        ("OVERALL", "place", "finishers", GREEN),
    ):
        known = race_stats.place_of(result, place_key, field_key)
        if known:
            place, field = known
            words = f"{place:,} OF {field:,}" if field else f"PLACE {place:,}"
            rows.append((heading, words, 1 - (place - 1) / field if field else None, colour))
    return rows


def _place(row, top, words_at, bar_at, bar_rows, frame):
    heading, words, share, colour = row
    layers = [_text(heading, 32, top, ICE), _text(words, 32, words_at, WHITE)]
    if share is not None:
        lit = round(60 * share * _ease(frame, 15))
        layers.append(_rect(2, bar_at, 60, bar_rows, DIM) | _rect(2, bar_at, lit, bar_rows, colour))
    return layers


def _places_64(item, frame):
    layers = _header(item, 64)
    for i, row in enumerate(_place_rows(item)):
        top = 16 + i * 23
        layers += _place(row, top, top + 7, top + 14, 5, frame)
    return layers


def _place_32(index):
    def scene(item, frame):
        return [*_header(item, 32), *_place(_place_rows(item)[index], 14, 20, 26, 3, frame)]

    return scene


def _beat(item, frame, height):
    """A hundred runners lighting up from the back of the field, then yours blinking."""
    percent = race_stats.beaten_percent(item["result"])
    lit = round(percent * _ease(frame, 22))
    top, step, rows = (27, 7, 5) if height >= 64 else (20, 2, 1)
    dots = {}
    for n in range(100):
        colour = GREEN if n >= 100 - lit else DIM
        if n == 99 - percent and frame >= 22 and (frame < 23 or frame % 6 < 4):
            colour = RED
        dots.update(_rect(3 + (n % 20) * 3, top + (n // 20) * step, 2, rows, colour))
    heading = _text(f"BEAT {lit}%", 32, 16 if height >= 64 else 14, GOLD)
    return [*_header(item, height), heading, dots]


def _pace(item, frame, height):
    """A bar a stretch between splits, taller is faster. The scale is at least two minutes a mile, so a few seconds'
    difference looks like a few seconds, and wider when the race slowed by more, so no two paces are clipped alike."""
    stretches = race_stats.stretches(item["result"], race_stats.miles(item["label"]))[-5:]
    fastest = min(speed for _, speed, _ in stretches)
    base, tallest, label_top = (53, 30, 55) if height >= 64 else (24, 10, 25)
    pitch = 60 // len(stretches)
    spread = max(120, (max(speed for _, speed, _ in stretches) - fastest) * 1.25)
    layers = _header(item, height)
    for i, (end, speed, name) in enumerate(stretches):
        grown = _ease(frame, 10, i * 4)
        tall = round(tallest * (1 - (speed - fastest) / spread) * grown)
        x = 2 + i * pitch
        colour = GREEN if speed == fastest else GOLD
        # Five bars leave room for the mile only.
        label = name if len(stretches) < 5 else str(int(end))
        layers.append(_rect(x, base - tall, pitch - 2, tall, colour))
        layers.append(_text(label, x + (pitch - 2) / 2, label_top, WHITE))
    if height >= 64 and frame >= 22:
        layers.append(_text(f"BEST {race_stats.clock(round(fastest))}/MI", 32, 16, GREEN))
    return layers


def scenes(item, height):
    """[(name, scene(item, frame) -> layers)] for the screens this result has the data for, in order."""
    result = item["result"]
    tall = height >= 64
    found = []
    if tall:
        found.append(("race", _race_64))
    else:
        if _art(item):
            found.append(("art", _art_32))
        found.append(("runner", _runner_32))
    found.append(("time", lambda item, frame: _time(item, frame, height)))
    places = _place_rows(item)
    if places and tall:
        found.append(("places", _places_64))
    elif places:
        found += [(f"place{i}", _place_32(i)) for i in range(len(places))]
    if race_stats.beaten_percent(result) is not None:
        found.append(("beat", lambda item, frame: _beat(item, frame, height)))
    if race_stats.stretches(result, race_stats.miles(item["label"])):
        found.append(("pace", lambda item, frame: _pace(item, frame, height)))
    return found


def _settled(name, item):
    if name != "pace":
        return SETTLE_S[name]
    bars = len(race_stats.stretches(item["result"], race_stats.miles(item["label"]))[-5:])
    return max((bars - 1) * 4 + 10, 22) / FPS  # each bar starts 4 frames after the last; the best pace joins at 22


def screen_seconds(item, height):
    """How long each of race_screens() is shown, in the same order. show_screen's time includes the wipe that clears
    the last screen and uncovers this one, and a scene's animation only starts after it, so that is added."""
    wipe = COVER_S + WIPE_S
    return [wipe + max(SCREEN_S, _settled(name, item) + HOLD_S) for name, _ in scenes(item, height)]


def _screen(scene, item):
    def draw(canvas, t):
        for layer in scene(item, int(t * FPS)):
            for (x, y), rgb in layer.items():
                if 0 <= x < canvas.width and 0 <= y < canvas.height:
                    canvas.SetPixel(x, y, *rgb)
        return True

    return draw


def race_screens(item, height):
    """The draw(canvas, t) of each of a result's screens (utils.race_results.recent_results' item)."""
    return [_screen(scene, item) for _, scene in scenes(item, height)]


_turn = 0  # which recent race is next: one a loop, taking turns


def _by_race(items):
    """items grouped into races, each a list of the runners who ran it, in the order they come."""
    races: dict = {}
    for item in items:
        races.setdefault((item["day"], item["weekend"], item["race"]), []).append(item)
    return list(races.values())


def play_race_results(matrix, between, today=None, config_path=CONFIG_FILE):
    """Show one recent race, the next in turn, with every runner who ran it, calling between() before each screen.
    Returns True if one was shown. The file is read each time, so a result just found or fetched needs no restart."""
    global _turn
    folder = os.path.dirname(os.path.abspath(config_path))
    weekends = load_weekends(os.path.join(folder, WEEKENDS_FILE))[0]
    races = _by_race(recent_results(load_results(os.path.join(folder, RESULTS_FILE)), weekends, today or date.today()))
    if not races:
        return False
    runners = races[_turn % len(races)]
    _turn += 1
    debug.info(
        f"Race results: {runners[0]['label']}, {len(runners)} runner(s) "
        f"({(_turn - 1) % len(races) + 1} of {len(races)} races)."
    )
    for item in runners:
        for draw, seconds in zip(race_screens(item, matrix.height), screen_seconds(item, matrix.height)):
            between()
            show_screen(matrix, draw, seconds)
            heartbeat.beat()
    return True

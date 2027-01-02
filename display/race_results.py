"""
The race results screens: one runner's race at a time, on a fireworks night, each under a "Starlight" header
saying who and which race.

A scene is a list of layers, each a {(x, y): rgb} of one thing (a character, a line of text), so the tests can
prove that no two overlap at either board size. The night behind them (race_paint.backdrop) is not a layer.
race_screens() lists the screens a result has the data for.
"""

import math
import os
import re
from datetime import date

from display.animation import show_screen
from display.animation.motion import COVER_S, WIPE_S
from display.motion import ease_out, ramp
from display.race_art import CHARCOAL, FULL_HEIGHT, SOLO, race_art, tall_race_art
from display.race_paint import (
    BIG,
    DIM_BAR,
    GOLD,
    ICE,
    MID,
    PINK,
    SMALL,
    SOFT,
    TEAL,
    TINY,
    WHITE,
    at,
    backdrop,
    centred,
    clock,
    fitting,
    ordinal,
    over,
    row,
    scroll,
    scroll_frames,
    size,
    sparkle_rule,
    stack,
    text,
)
from utils import debug, heartbeat, race_stats
from utils.config import CONFIG_FILE
from utils.race_results import RESULTS_FILE, WEEKENDS_FILE, load_results, load_weekends, recent_results

RED, BLUE = (230, 20, 20), (30, 80, 220)
FPS = 10
SCREEN_S = 3.5  # the least a screen is shown
HOLD_S = 3.0  # and the least it stays once its animation is over
# When each screen's animation is over, in seconds; "reveal" is the 64x32 opening that bursts from the characters
# into the name, and "pace" draws its line. The medal's shine goes on for as long as the screen does.
SETTLE_S = {"open": 2.0, "reveal": 2.5, "time": 2.0, "place0": 1.8, "place1": 1.8, "pace": 2.1}
REVEAL_S = 1.8  # how long the characters hold before the name bursts over them
REVEAL_FRAMES = 25  # by when the ring has passed and a name card's scroll starts
HEADER_W = 52  # between the sparkles
TURN_FRAMES = 20  # how long the name, then the race, has the header when they can't share it
CARD_W = 62  # the name card's width, a margin each side
SHORT_RACES = {"HALF MARATHON": "HALF", "MARATHON": "26.2"}
OPEN_BURSTS = ((7, 25, PINK, 0.3), (56, 30, TEAL, 1.2), (8, 52, GOLD, 2.1), (56, 54, PINK, 3.0))
FULL_BURSTS = ((5, 30, PINK, 0.3), (58, 40, TEAL, 1.2), (5, 52, GOLD, 2.1), (58, 54, PINK, 3.0))
CARD_BURSTS = ((5, 8, PINK, 2.6), (58, 15, TEAL, 3.0), (56, 5, GOLD, 3.4), (6, 17, PINK, 3.8))


def _ease(frame, frames, delay=0):
    return ease_out(ramp(frame, delay, frames))


def _names(item):
    """The runner's name, then their first name alone."""
    name = item["name"].strip()
    return [name, name.split()[0]] if name else [""]


def _race_words(item):
    """The race as the header says it, longest first: a long one has a short form, so the name isn't cut."""
    label = item["label"].upper()
    return [label, SHORT_RACES[label]] if label in SHORT_RACES else [label]


def _weekend(item):
    """The weekend's name on one line without its year ("MARATHON WKND"), or {} when it can't be made to fit."""
    name = re.sub(r"\b20\d\d\b", "", str(item.get("weekend_name", ""))).upper()
    short = " ".join(name.replace("WEEKEND", "WKND").split())
    for words in (short, short.removesuffix(" WKND")):
        drawn = text(words, TINY, PINK)
        if size(drawn)[0] <= 64:
            return drawn
    return {}


def _shared_line(item, tall):
    """The name in gold and the race in ice side by side between the sparkles, or None when they don't both fit."""
    for font in (SMALL, TINY) if tall else (TINY,):
        for name in _names(item):
            for race in _race_words(item):
                line = row([text(name, font, GOLD), text(race, font, ICE)], 4)
                if size(line)[0] <= HEADER_W:
                    return line
    return None


def _long_name(item, fonts, width):
    """(the name as drawn in a space width wide, whether it is too wide for it and has to scroll)."""
    for font in fonts:
        for name in _names(item):
            drawn = text(name, font, GOLD)
            if size(drawn)[0] <= width:
                return drawn, False
    return text(_names(item)[-1], fonts[-1], GOLD), True


def _header_line(item, tall, frame):
    """The name and race together; for a name too long for that they take turns, the name first, and one too long
    even for its own turn scrolls through it."""
    line = _shared_line(item, tall)
    if line:
        return at(line, (64 - size(line)[0]) // 2, 0)
    fonts = (SMALL, TINY) if tall else (TINY,)
    name, scrolls = _long_name(item, fonts, HEADER_W)
    named = scroll_frames(name, HEADER_W) if scrolls else TURN_FRAMES
    turn = frame % (named + TURN_FRAMES)
    if turn >= named:
        race = fitting(_race_words(item), fonts, ICE, HEADER_W)
        return at(race, (64 - size(race)[0]) // 2, 0)
    if scrolls:
        return at(scroll(name, HEADER_W, turn), (64 - HEADER_W) // 2, 0)
    return at(name, (64 - size(name)[0]) // 2, 0)


def _header(item, height, frame):
    """On 64 rows the weekend goes on a second line, above the rule."""
    if height >= 64:
        words = [at(_header_line(item, True, frame), 0, 1), centred(_weekend(item), 9)]
        return [*words, *sparkle_rule(15, 4)]
    return [at(_header_line(item, False, frame), 0, 0), *sparkle_rule(6, 3)]


def _bounds(pixels):
    xs, ys = [x for x, _ in pixels], [y for _, y in pixels]
    return min(xs), min(ys), max(xs), max(ys)


def _from_corner(pixels):
    left, top, _, _ = _bounds(pixels)
    return at(pixels, -left, -top)


def _lit_middle(pixels):
    """The middle of what lights up: dim fur on one side mustn't push a character off centre."""
    xs = [x for (x, _), rgb in pixels.items() if rgb != CHARCOAL]
    return (min(xs) + max(xs)) / 2


def _name_in(item, width, frame):
    """The name as big as it fits in width, scrolling there when even the small font is too wide."""
    name, scrolls = _long_name(item, (MID, SMALL, TINY), width)
    if not scrolls:
        return name
    return scroll(_long_name(item, (SMALL,), width)[0], width, frame)


def _name_card(item, height, frame):
    race = fitting(_race_words(item), (SMALL, TINY), ICE, CARD_W)
    pieces = [_name_in(item, CARD_W, frame), race, _weekend(item)]
    return stack([p for p in pieces if p], 0, height - 1)


def _full_height_64(item, frame):
    """A character as tall as the board, behind the header's words."""
    art = tall_race_art(item["weekend"], item["race"])
    art = at(art, round(31.5 - _lit_middle(art)), 0)
    rule = [{p: c for p, c in layer.items() if p not in art} for layer in sparkle_rule(15, 4)]
    words = at(_header_line(item, True, frame), 0, 1) | centred(_weekend(item), 9)
    return over([*rule, art], words, 64)


def _solo_art(item):
    """(the character placed on the right, the width left of them, whether they reach the bottom of the board)."""
    art = _from_corner(race_art(item["weekend"], item["race"]))
    full = (item["weekend"], item["race"]) in FULL_HEIGHT
    if not full:
        art = {p: c for p, c in art.items() if p[1] < 25}  # the gold line takes the rest
    wide = size(art)[0]
    art = at(art, round(48 - _lit_middle(art)) if full else 63 - wide, 0)
    left = min(x for (x, _), rgb in art.items() if rgb != CHARCOAL) - 1
    return art, left, full


def _solo_32(item, frame):
    """One character beside the name and race, the weekend along the bottom."""
    art, left, _ = _solo_art(item)
    name = _name_in(item, left, frame)
    race = fitting(_race_words(item), (MID, SMALL, TINY), ICE, left)
    gap = (25 - size(name)[1] - size(race)[1]) // 3
    top = (25 - size(name)[1] - size(race)[1] - gap) // 2
    words = [
        at(name, (left - size(name)[0]) // 2, top),
        at(race, (left - size(race)[0]) // 2, top + size(name)[1] + gap),
    ]
    line = {(x, 25): GOLD if 6 <= x < 58 else (150, 110, 30) for x in range(64)}
    line = {p: c for p, c in line.items() if p not in art}
    weekend = centred(_weekend(item), 27)
    return over([*words, line, art], weekend, 32) if weekend else [*words, line, art]


def _reveal_32(item, frame, art):
    """The characters alone, then a firework ring opens over them onto the name."""
    t = frame / FPS
    if t < REVEAL_S:
        return [art]
    radius = (t - REVEAL_S) * 60
    card = _name_card(item, 32, frame - REVEAL_FRAMES)
    if radius > 40:
        return card
    merged = {p: c for layer in card for p, c in layer.items()}
    shown = {}
    for x in range(64):
        for y in range(32):
            d = math.hypot(x - 32, y - 16)
            if radius - 3 <= d < radius:
                shown[(x, y)] = GOLD if (x + y) % 3 else WHITE
            else:
                source = merged if d < radius - 3 else art
                if (x, y) in source:
                    shown[(x, y)] = source[(x, y)]
    return [shown]


def _kind(item, height):
    """Which opening a result gets: "full", "solo", "art", "reveal" or "card"."""
    key = (item["weekend"], item["race"])
    if not race_art(*key):
        return "card"
    if height >= 64:
        return "full" if key in FULL_HEIGHT else "art"
    return "solo" if key in SOLO else "reveal"


def _open(item, frame, height):
    kind = _kind(item, height)
    if kind == "card":
        return _name_card(item, height, frame)
    if kind == "full":
        return _full_height_64(item, frame)
    if kind == "solo":
        return _solo_32(item, frame)
    if kind == "reveal":
        return _reveal_32(item, frame, race_art(item["weekend"], item["race"]))
    art = _from_corner(tall_race_art(item["weekend"], item["race"]) or race_art(item["weekend"], item["race"]))
    wide, high = size(art)
    return [*_header(item, 64, frame), at(art, (64 - wide) // 2, 16 + (48 - high) // 2)]


def _medal(x, y, frame):
    """A plain finisher's medal, 12 wide: a short ribbon over a disc that a band of light crosses."""
    ribbon = {}
    for r in range(4):
        for i in range(3):
            ribbon[(x + 1 + r // 2 + i, y + r)] = RED
            ribbon[(x + 10 - r // 2 - i, y + r)] = BLUE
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
    """The finish time counting up, then the pace; the medal too on 64 rows."""
    tall = height >= 64
    result = item["result"]
    total = race_stats.seconds(result.get("time"))
    if total:
        shown = clock(race_stats.clock(round(total * _ease(frame, 18))), BIG if tall else MID, GOLD)
    else:
        shown = fitting([str(result.get("time") or "NO TIME")], (MID, TINY), GOLD)
    per_mile = race_stats.pace(result, race_stats.miles(item["label"]))
    each = text(f"{race_stats.clock(round(per_mile))}/MI", SMALL if tall else TINY, ICE) if per_mile else {}
    pieces = [shown, each] if each else [shown]
    if tall:
        pieces = [_from_corner(_medal(0, 0, frame)), *pieces]
    layers = stack(pieces, 16 if tall else 7, height - 1)
    if each and frame < 19:
        layers[-1] = {}
    return [*_header(item, height, frame), *layers]


def _suffix(number):
    return "TH" if 10 <= number % 100 <= 20 else {1: "ST", 2: "ND", 3: "RD"}.get(number % 10, "TH")


def _places(item):
    """[(heading, place, how many finished or None, colour)] for the places known."""
    result = item["result"]
    known = []
    for heading, place_key, field_key, colour in (
        (race_stats.division_name(result.get("division")), "division_place", "division_finishers", GOLD),
        ("OVERALL", "place", "finishers", TEAL),
    ):
        found = race_stats.place_of(result, place_key, field_key)
        if found:
            known.append((heading, *found, colour))
    return known


def _place_screen(index):
    """One place, out of how many, over a bar of the share of the field behind."""

    def scene(item, frame, height):
        tall = height >= 64
        heading, place, field, colour = _places(item)[index]
        small = SMALL if tall else TINY
        number = ordinal(place, _suffix(place), BIG if tall else MID, small, WHITE)
        if size(number)[0] > 64:
            number = ordinal(place, _suffix(place), SMALL, TINY, WHITE)
        pieces = [fitting([heading], (small, TINY), colour), number]
        if field:
            lit = round(48 * (1 - (place - 1) / field) * _ease(frame, 15, 3))
            bar = {(x, y): colour if x < lit else DIM_BAR for x in range(48) for y in range(2 if tall else 1)}
            pieces += [fitting([f"OF {field:,}"], (small, TINY), SOFT), bar]
        return [*_header(item, height, frame), *stack(pieces, 16 if tall else 7, height - 1)]

    return scene


def _stretches(item):
    return race_stats.stretches(item["result"], race_stats.miles(item["label"]))[-5:]


def _pace(item, frame, height):
    """A line through the pace of each stretch between splits, higher is faster. The scale is at least two minutes a
    mile, so a few seconds' difference looks like a few seconds, and wider when the race slowed by more."""
    tall = height >= 64
    stretches = _stretches(item)
    paces = [speed for _, speed, _ in stretches]
    fastest, slowest = min(paces), max(paces)
    spread = max(120, (slowest - fastest) * 1.25)
    graph_h, top = (22, 16) if tall else (7, 7)
    words = f"BEST {race_stats.clock(round(fastest))}/MI"
    best = fitting([words], (SMALL, TINY) if tall else (TINY,), GOLD)
    spare = height - top - size(best)[1] - graph_h - 5
    gap = spare // 4
    best_y = top + (spare - 2 * gap) // 2
    graph_y = best_y + size(best)[1] + gap
    xs = [10 + i * 44 / (len(stretches) - 1) for i in range(len(stretches))]
    ys = [
        graph_y + 1 + (speed - fastest + (spread - slowest + fastest) / 2) / spread * (graph_h - 3) for speed in paces
    ]
    reach = 10 + 44 * ramp(frame, 3, 18)
    line = {}
    for i in range(len(stretches) - 1):
        for k in range(60):
            x = xs[i] + (xs[i + 1] - xs[i]) * k / 59
            if x <= reach:
                line[(round(x), round(ys[i] + (ys[i + 1] - ys[i]) * k / 59))] = PINK
    labels = []
    for (end, speed, name), x, y in zip(stretches, xs, ys, strict=True):
        if x <= reach + 0.5:
            rgb = GOLD if speed == fastest else WHITE
            line.update({(round(x) + i, round(y) + j): rgb for i in (-1, 0, 1) for j in (-1, 0, 1)})
        # Five points leave room for the mile only.
        label = text(name if len(stretches) < 5 else str(int(end)), TINY, ICE)
        labels.append(at(label, int(x - size(label)[0] / 2), graph_y + graph_h + gap))
    return [*_header(item, height, frame), centred(best, best_y), line, *labels]


def scenes(item, height):
    """[(name, scene(item, frame) -> layers)] for the screens this result has the data for, in order."""
    found = [("open", _open), ("time", _time)]
    found += [(f"place{i}", _place_screen(i)) for i in range(len(_places(item)))]
    if _stretches(item):
        found.append(("pace", _pace))
    return [(name, lambda item, frame, scene=scene: scene(item, frame, height)) for name, scene in found]


def _settled(name, item, height):
    if name == "open" and _kind(item, height) == "reveal":
        name = "reveal"
    return SETTLE_S[name]


def _bursts(name, item, height):
    if name == "open":
        return {"full": FULL_BURSTS, "art": OPEN_BURSTS, "reveal": CARD_BURSTS, "card": CARD_BURSTS}.get(
            _kind(item, height), ()
        )
    if name == "time":
        return ((5, 28 if height >= 64 else 24, PINK, 2.0), (58, 27 if height >= 64 else 23, TEAL, 2.4))
    return ()


def _name_seconds(name, item, height):
    """How long a screen needs for a scrolling name to pass once, and in the header for the race to have its turn
    after it; 0 when the name stays put."""
    kind = _kind(item, height)
    if name == "open" and kind in ("card", "reveal", "solo"):
        width = _solo_art(item)[1] if kind == "solo" else CARD_W
        if not _long_name(item, (MID, SMALL, TINY), width)[1]:
            return 0
        frames = scroll_frames(_long_name(item, (SMALL,), width)[0], width)
        return (frames + (REVEAL_FRAMES if kind == "reveal" else 0)) / FPS
    tall = height >= 64
    if _shared_line(item, tall):
        return 0
    drawn, scrolls = _long_name(item, (SMALL, TINY) if tall else (TINY,), HEADER_W)
    return (scroll_frames(drawn, HEADER_W) + TURN_FRAMES) / FPS if scrolls else 0


def screen_seconds(item, height):
    """How long each of race_screens() is shown, in the same order. show_screen's time includes the wipe that clears
    the last screen and uncovers this one, and a scene's animation only starts after it, so that is added."""
    wipe = COVER_S + WIPE_S
    return [
        wipe + max(SCREEN_S, _settled(name, item, height) + HOLD_S, _name_seconds(name, item, height))
        for name, _ in scenes(item, height)
    ]


def _screen(scene, item, bursts):
    def draw(canvas, t):
        content: dict = {}
        for layer in scene(item, int(t * FPS)):
            content.update(layer)
        night = backdrop(64 if canvas.height >= 64 else 32, content, t, bursts)
        for (x, y), rgb in (night | content).items():
            if 0 <= x < canvas.width and 0 <= y < canvas.height:
                canvas.SetPixel(x, y, *rgb)
        return True

    return draw


def race_screens(item, height):
    """The draw(canvas, t) of each of a result's screens (utils.race_results.recent_results' item)."""
    return [_screen(scene, item, _bursts(name, item, height)) for name, scene in scenes(item, height)]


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

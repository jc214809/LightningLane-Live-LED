"""
Who appears on a race's results screens: one entry a race, by (Track Shack's weekend code, race key), each built
from that race's own landmark art. Every drawing fits one 64x32 box standing on its bottom edge, so both boards
use it. To give a race its characters, add an entry to RACE_ART (and to TALL_ART for a bigger 64x64 drawing); one
without gets none, never another race's.
"""

from display.landmarks import marathon_art_32, marathon_art_64, penguin_waiters, three_caballeros, wine_and_dine
from display.pixels import art_pixels

BOX_W, BOX_H = 64, 32
CHARCOAL = (74, 72, 88)  # for black fur and feathers that have to show against an unlit board


def _standing(art, x, colors):
    """One drawing standing on the box's bottom edge, its left at x."""
    return dict(art_pixels(art, x, BOX_H - len(art), colors))


def _marathon(name, black=(0, 0, 0), module=marathon_art_32):
    def draw():
        art = module.ART[name]
        pixels: dict = {}
        for x, y, rows in art["parts"]:
            pixels.update(art_pixels(rows, x, y, {**art["colors"], "K": black}))
        return pixels

    return draw


def _marie():
    art = wine_and_dine.PEEK_MARIE
    return _standing(art, (BOX_W - len(art[0])) // 2, wine_and_dine.PEEK_COLORS)


def _caballeros():
    colors = three_caballeros.COLORS
    panchito, donald = three_caballeros.PANCHITO_32, three_caballeros.DONALD_32
    pixels = _standing(three_caballeros.JOSE_32, 0, colors)
    pixels.update(_standing(donald, BOX_W - len(donald[0]), colors))
    pixels.update(_standing(panchito, BOX_W // 2 - len(panchito[0]) // 2 - 1, colors))  # centre stage, in front
    return pixels


def _penguins():
    colors = {**penguin_waiters.COLORS, "K": CHARCOAL}  # or the penguins would be only their bellies
    pixels: dict = {}
    for x in (6, 25, 44):
        pixels.update(_standing(penguin_waiters.PENGUIN_32, x, colors))
    return pixels


def _big_caballeros():
    """The 64x64 landmark's own trio, 48 rows tall."""
    colors, floor, pixels = three_caballeros.COLORS, 62, {}
    donald, panchito = three_caballeros.DONALD_64, three_caballeros.PANCHITO_64
    for art, x in (
        (three_caballeros.JOSE_64, -3),
        (donald, BOX_W - len(donald[0]) + 1),
        (panchito, BOX_W // 2 - len(panchito[0]) // 2 - 2),  # centre stage, in front
    ):
        pixels.update(art_pixels(art, x, floor - len(art), colors))
    return {(x, y): rgb for (x, y), rgb in pixels.items() if 0 <= x < BOX_W}


RACE_ART = {
    ("wd", "5k"): _marie,
    ("wd", "10k"): _caballeros,
    ("wd", "half"): _penguins,
    ("wdw", "5k"): _marathon("pluto", black=CHARCOAL),  # or he loses his ears and outline
    ("wdw", "10k"): _marathon("chipdale"),
    ("wdw", "half"): _marathon("half"),
    # Mickey's and Minnie's ears are black fill, which unlit LEDs would lose.
    ("wdw", "marathon"): _marathon("marathon", black=CHARCOAL),
}


def _tall_marie():
    return dict(art_pixels(wine_and_dine.TALL_MARIE, 0, 0, wine_and_dine.TALL_COLORS))


# Races drawn bigger on the 64x64 board, in board pixels, filling what's under the results header.
TALL_ART = {
    ("wd", "5k"): _tall_marie,
    ("wd", "10k"): _big_caballeros,
    ("wdw", "5k"): _marathon("pluto", CHARCOAL, marathon_art_64),
    ("wdw", "10k"): _marathon("chipdale", module=marathon_art_64),
    ("wdw", "half"): _marathon("half", module=marathon_art_64),
    ("wdw", "marathon"): _marathon("marathon", CHARCOAL, marathon_art_64),
}
SOLO = frozenset({("wd", "5k"), ("wdw", "5k")})  # one character: on 64x32 it stands beside the name
FULL_HEIGHT = frozenset({("wdw", "5k")})  # as tall as either board, with the words drawn over him


def race_art(weekend, race):
    """{(x, y): rgb} of the race's characters in the 64x32 box, None for a race with none."""
    draw = RACE_ART.get((weekend, race))
    return draw() if draw else None


def tall_race_art(weekend, race):
    """{(x, y): rgb} on the 64x64 board of a race's big drawing, None for a race without one."""
    draw = TALL_ART.get((weekend, race))
    return draw() if draw else None

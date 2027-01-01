#!/usr/bin/env python3
"""
Record each ride-down screen (display/ride_down) as a small GIF in settings_page/static/, so the settings page can
show what its switches turn on. The frames are the board's own drawing code at 64x32, with made-up rides.

Run from anywhere after changing a ride-down screen:  python3 tools/build_ride_down_gifs.py
"""

import io
import logging
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC = os.path.join(ROOT, "settings_page", "static")
WIDTH, HEIGHT, SCALE = 64, 32, 4
FPS = 10

logger = logging.getLogger(__name__)


def file_name(name):
    return "ride-down-" + name.replace("_", "-") + ".gif"


def _image(pixels):
    from PIL import Image

    image = Image.new("RGB", (WIDTH, HEIGHT))
    for at, rgb in pixels.items():
        image.putpixel(at, tuple(int(c) for c in rgb))
    return image


def _full_frames(capture_screen, screen, hold_s, ride, park):
    draw = screen(ride, park)
    return [_image(capture_screen(draw, i / FPS, WIDTH, HEIGHT)) for i in range(int(hold_s * FPS))]


def _strip_frames(capture_screen, strip, ride):
    """The strip from start to finish along the bottom of one ride's screen."""
    from display.attractions.attraction_info import draw_attraction_frame

    above = strip.above(lambda canvas, t: draw_attraction_frame(canvas, ride, t))

    def draw(canvas, t):
        strip.t, strip._last = t, None  # its clock is ours, not the wall's
        above(canvas, t)
        strip.draw(canvas)

    return [_image(capture_screen(draw, i / FPS, WIDTH, HEIGHT)) for i in range(int(strip.duration * FPS))]


def render():
    """{screen name: its frames as 64x32 RGB images}. Runs from the repo root, where the fonts are."""
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    os.chdir(ROOT)
    import driver

    driver.set_mode(driver.DriverMode.SOFTWARE_EMULATION)
    from display.capture import capture_screen
    from display.display import initialize_fonts
    from display.ride_down import FULL_SCREENS, STRIPS
    from tools.play_ride_down import DOWN, RUNNING

    initialize_fonts(HEIGHT)
    frames = {}
    for name, (screen, hold_s) in FULL_SCREENS.items():
        random.seed(7)
        frames[name] = _full_frames(capture_screen, screen, hold_s, *DOWN[0])
    for name, strip_class in STRIPS.items():
        random.seed(7)
        frames[name] = _strip_frames(capture_screen, strip_class(DOWN, WIDTH, HEIGHT), RUNNING[0])
    return frames


def gif_bytes(frames):
    from PIL import Image

    big = [f.resize((WIDTH * SCALE, HEIGHT * SCALE), Image.NEAREST) for f in frames]
    buf = io.BytesIO()
    big[0].save(buf, "GIF", save_all=True, append_images=big[1:], duration=1000 // FPS, loop=0, optimize=True)
    return buf.getvalue()


def build(static=STATIC):
    """Write each screen's GIF; returns their file names."""
    written = []
    for name, frames in render().items():
        with open(os.path.join(static, file_name(name)), "wb") as f:
            f.write(gif_bytes(frames))
        written.append(file_name(name))
    return written


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logger.info("Wrote %s to %s", ", ".join(build()), STATIC)

import os
import subprocess
import sys

from PIL import Image

from utils.config import RIDE_DOWN_FULL_SCREENS, RIDE_DOWN_STRIPS

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STATIC = os.path.join(ROOT, "settings_page", "static")

# The tests stub the driver, which can't draw text, so the builder runs in its own process.
CHECK = """
import io, sys
from PIL import Image, ImageSequence
import tools.build_ride_down_gifs as builder

def frames(source):
    with Image.open(source) as gif:
        return [f.convert("RGB").tobytes() for f in ImageSequence.Iterator(gif)]

for name, drawn in builder.render().items():
    saved = builder.STATIC + "/" + builder.file_name(name)
    if frames(saved) != frames(io.BytesIO(builder.gif_bytes(drawn))):
        sys.exit(name + " changed: run python3 tools/build_ride_down_gifs.py")
"""


def test_checked_in_gifs_match_the_current_screens():
    done = subprocess.run([sys.executable, "-c", CHECK], cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stderr[-2000:]


def test_every_ride_down_screen_has_an_animated_gif():
    for name in (*RIDE_DOWN_FULL_SCREENS, *RIDE_DOWN_STRIPS):
        with Image.open(os.path.join(STATIC, f"ride-down-{name.replace('_', '-')}.gif")) as gif:
            assert gif.size == (256, 128) and gif.n_frames > 1, name

import os
import subprocess
import sys

from utils import countdown_fit
from utils.countdown_fit import board_lines

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LONG = ("DAYS TO", "RUNDISNEY - WALT DISNEY WORLD MARATHON WEEKEND")


def test_a_name_too_long_for_the_screen_reads_disney():
    for cols, rows in ((64, 32), (64, 64)):
        assert board_lines(LONG, cols, rows) == ("DAYS TO", "DISNEY")
        assert board_lines(("DAYS TO", "DISNEY"), cols, rows) == ("DAYS TO", "DISNEY")


def test_unreadable_font_leaves_the_name(monkeypatch):
    monkeypatch.setattr(countdown_fit, "FONTS", "/nowhere")
    assert board_lines(LONG, 64, 32) == LONG


# The tests stub the driver, which has no font widths, so the board's own rule runs in its own process.
CHECK = """
import driver
driver.set_mode(driver.DriverMode.SOFTWARE_EMULATION)
from display.countdown import countdown
from display.display import initialize_fonts
from utils.countdown_fit import CASTLE_W, board_lines

assert CASTLE_W == countdown.CASTLE_W
names = ["SPRING TRIP", "MARATHON", "GIRLS WEEKEND", "OUR BIG TRIP HOME", "ANNIVERSARY"]
names += ["A" * n for n in range(5, 20)]
for rows in (32, 64):
    initialize_fonts(rows)
    _, box = countdown.layout(64, rows)
    for name in names:
        lines = ("DAYS TO", name)
        drawn = tuple(text for _, _, text in countdown._number_rows("100", lines, box)[1:])
        assert drawn == board_lines(lines, 64, rows), (rows, name, drawn)
"""


def test_the_page_cuts_a_name_exactly_when_the_board_does():
    done = subprocess.run([sys.executable, "-c", CHECK], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr[-2000:]

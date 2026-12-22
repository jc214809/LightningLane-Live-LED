import pytest

from display.capture import Capture
from display.ride_down import extra_edition
from display.ride_down.common import PAGE_S
from display.ride_down.extra_edition import PAPER, SCREEN_S, SPIN_S, STAMP, STAMP_S, THUMP_S, extra_edition_screen


def shown(draw, height, t):
    canvas = Capture(64, height)
    assert draw(canvas, t) is True
    return canvas.px


@pytest.fixture
def paper():
    return extra_edition_screen({"name": "Star Wars: Rise of the Resistance", "waitTime": 95}, "Hollywood Studios")


def test_the_paper_grows_as_it_spins_in_and_fills_the_board(height, paper):
    sizes = [len(shown(paper, height, SPIN_S * p)) for p in (0, 0.3, 0.6, 0.9, 1)]
    assert sizes[0] == 0 and sizes == sorted(sizes)
    assert sizes[-1] == 62 * height


def test_the_stamp_comes_down_big_and_stays(height, paper):
    def red(t):
        return sum(rgb == STAMP for rgb in shown(paper, height, t).values())

    assert red(STAMP_S - 0.1) == 0
    landed = red(STAMP_S + 1)
    assert red(STAMP_S + THUMP_S * 0.2) > landed > 60
    assert red(SCREEN_S - 0.1) == landed


def test_the_ride_its_park_and_its_last_wait_are_all_in_the_paper_before_it_goes(height):
    pages = extra_edition._pages(
        {"name": "Star Wars: Rise of the Resistance", "waitTime": 95}, "Hollywood Studios", 64, height
    )
    said = " ".join(line for _, lines in pages for line in lines)
    assert said == "Star Wars: Rise of the Resistance Hollywood Studios Last wait 95 min"
    assert ("title", ["Last wait 95 min"]) in pages or height == 64, "the wait is never split over two pages"
    assert SPIN_S + len(pages) * PAGE_S <= SCREEN_S


def test_the_stamp_leaves_the_headline_readable(height):
    stamp, (_, middle) = extra_edition._stamp(64, height)
    step, room, top, bottom = extra_edition._headline_box(height)
    assert middle - stamp.height // 2 >= bottom - 1 and top + room * step <= bottom + 1


def test_the_paper_is_the_same_upright_at_the_end_of_its_spin(height, paper):
    page = extra_edition._page(("ride", ["Space", "Mountain"]), 64, height)
    assert list(extra_edition._spun(page, 1.0, 0).getdata()) == list(page.getdata())
    assert page.getpixel((1, height - 1)) == PAPER

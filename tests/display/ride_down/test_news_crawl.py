import pytest

from display.ride_down.news_crawl import DOWN_RGB, INTRO_S, PARKS, SHRINK_S, WHITE, NewsCrawl, park_style
from tests.display.ride_down.strips import NEWS, Board

SAME_PARK = [NEWS[0], ({"name": "Big Thunder", "waitTime": "Groups 5-10"}, "Magic Kingdom")]


def at(crawl, t):
    """The ticker's pixels t seconds in."""
    crawl.t, crawl._last = t, None
    board = Board(crawl.height)
    crawl.draw(board)
    return board.px


def test_a_section_for_each_park(height):
    assert [s.rgb for s in NewsCrawl(NEWS, 64, height).sections] == [PARKS["Magic Kingdom"][1], PARKS["EPCOT"][1]]
    assert len(NewsCrawl(SAME_PARK, 64, height).sections) == 1


@pytest.mark.parametrize(
    "park, initials",
    [("Magic Kingdom", "MK"), ("EPCOT", "EP"), ("Hollywood Studios", "HS"), ("Animal Kingdom", "AK")],
)
def test_each_disney_world_park_has_its_own_colour(park, initials):
    assert park_style(park)[0] == initials
    assert park_style(park) != park_style("Disneyland")


def test_a_park_it_does_not_know_still_gets_initials():
    assert park_style("Islands of Adventure")[0] == "IO"


def test_it_sits_flush_at_the_bottom_and_covers_the_wait_bar(height, clock):
    crawl = NewsCrawl(NEWS, 64, height)
    px = at(crawl, 0.0)
    assert {y for _, y in px} == set(range(height - crawl.rows, height))
    assert len(px) == 64 * crawl.rows
    assert all(px[(x, height - crawl.rows)] == WHITE for x in range(64))


def test_the_name_shrinks_to_a_tag_and_the_news_scrolls_beside_it(height, clock):
    crawl = NewsCrawl(NEWS, 64, height)
    section = crawl.sections[0]
    title = at(crawl, 0.0)
    assert title[(63, height - 1)] == section.rgb, "the colour runs the whole way across"
    tag = at(crawl, INTRO_S + SHRINK_S + 0.01)
    assert tag[(0, height - 1)] == tuple(c // 2 for c in section.rgb)
    assert tag[(63, height - 1)] == section.rgb
    reds = [t for t in range(int(section.lasts * 10)) if DOWN_RGB in at(crawl, t / 10).values()]
    assert reds, "DOWN goes by in a red block"


def test_every_column_of_the_news_runs_through_then_the_next_park(height, clock):
    crawl = NewsCrawl(NEWS, 64, height)
    first, second = crawl.sections
    last_column = (64 - first.tag_w + len(first.message) - 1) / 30 + INTRO_S + SHRINK_S
    assert last_column <= first.lasts + 0.05
    assert at(crawl, second.starts)[(63, height - 1)] == second.rgb
    assert crawl.duration == pytest.approx(first.lasts + second.lasts)
    assert at(crawl, crawl.duration) == {}


def test_the_letters_stay_clear_of_the_tickers_top_line(height):
    for section in NewsCrawl(NEWS, 64, height).sections:
        rows = {row for column in section.message for row in column}
        assert min(rows) >= 1 and max(rows) < (13 if height >= 64 else 9)

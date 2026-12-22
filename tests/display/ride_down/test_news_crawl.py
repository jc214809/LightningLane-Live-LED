from display.ride_down.news_crawl import RED, WHITE, NewsCrawl, story
from tests.display.ride_down.strips import NEWS, Board, run


def test_each_story_has_the_ride_down_its_park_and_last_wait():
    assert story(*NEWS[0]) == "Space Mountain is DOWN at Magic Kingdom. Last wait 65 min."
    assert (
        story({"name": "Test Track", "waitTime": "Groups 5-10"}, "EPCOT")
        == "Test Track is DOWN at EPCOT. Last: Groups 5-10."
    )


def test_the_strip_flashes_its_label_then_every_story_runs_through(height, clock):
    crawl = NewsCrawl(NEWS, 64, height)
    crawl.draw(Board(height))
    label = run(crawl, clock, 0.5, height)
    assert {y for _, y in label} == set(range(height - crawl.rows, height))
    assert set(label.values()) == {RED, WHITE}
    assert all(label[(x, height - crawl.rows)] == WHITE for x in range(64))
    letters = sum(rgb == WHITE for rgb in label.values())
    assert sum(rgb == WHITE for rgb in run(crawl, clock, 0.3, height).values()) == 64 < letters, "the label blinks"

    seen = set()
    while crawl.running:
        clock[0] += 0.02
        crawl.draw(Board(height))
        at = int((crawl.t - 1.9) * 32) - 1  # the column at the right edge
        seen |= {at} if 0 <= at < len(crawl.columns) else set()
    assert len(seen) == len(crawl.columns)


def test_the_letters_stay_clear_of_the_strips_top_line(height):
    crawl = NewsCrawl(NEWS, 64, height)
    rows = {row for column in crawl.columns for row in column}
    assert min(rows) >= 1 and max(rows) < crawl.rows

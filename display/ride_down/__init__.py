"""
The screens that say a ride has gone down (updater/ride_news.py finds them; disney.py plays them). One ride
gets a full screen from FULL_SCREENS or one of STRIPS, picked at random. FULL_SCREENS: name -> (screen, seconds),
where screen(ride, park_name) gives the draw(canvas, t) show_screen plays, and ride's waitTime is its last wait.
Several at once share one of STRIPS (strip.py) along the bottom while the ride screens carry on above it.
"""

from display.ride_down import extra_edition, lights_out, news_desk, station_board
from display.ride_down.monorail import Monorail
from display.ride_down.news_crawl import NewsCrawl

FULL_SCREENS = {
    "lights_out": (lights_out.lights_out_screen, lights_out.SCREEN_S),
    "news_desk": (news_desk.news_desk_screen, news_desk.SCREEN_S),
    "station_board": (station_board.station_board_screen, station_board.SCREEN_S),
    "extra_edition": (extra_edition.extra_edition_screen, extra_edition.SCREEN_S),
}
STRIPS = {"monorail": Monorail, "news_crawl": NewsCrawl}

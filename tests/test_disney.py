import sys
from datetime import UTC, date, datetime, timedelta

import pytest

import disney  # Import your main module (disney.py)
import display.animation as disney_animation
from utils.trips import Trip

# ---- Helper/Fake Classes ----


@pytest.fixture(autouse=True)
def no_race_day_thread(monkeypatch):
    """main() starts the race-day check; tests must not look up real runners."""
    monkeypatch.setattr(disney, "watch_races", lambda: None)
    monkeypatch.setattr(disney, "play_race_results", lambda matrix, between: False)  # a dev's own race_results.json


class FakeMatrix:
    def __init__(self, width=64, height=32):
        self.width, self.height = width, height
        self.clear_count = 0
        self.rendered_attractions = []

    def Clear(self):
        self.clear_count += 1

    # Stub method to satisfy if SetImage is called.
    def SetImage(self, img):
        pass


# ---- Tests for rendering functions ----


@pytest.fixture(autouse=True)
def disable_sleep(monkeypatch):
    # Override time.sleep globally to avoid delays during tests
    monkeypatch.setattr(__import__("time"), "sleep", lambda x: None)


def test_the_startup_intro_is_the_castle_fireworks(monkeypatch):
    fake_matrix = FakeMatrix()
    played = []
    monkeypatch.setattr(disney, "render_castle_fireworks", lambda matrix: played.append(matrix))
    disney.render_logo(fake_matrix)
    assert played == [fake_matrix]


class PixelCanvas:
    def SetPixel(self, x, y, r, g, b):
        pass


FAKE_CANVAS = PixelCanvas()


@pytest.fixture
def screens(monkeypatch):
    """Replace the animation player: draw each screen once and record how it was played."""
    played = []

    def fake_show_screen(matrix, draw, hold_s, transition="wipe"):
        played.append({"hold": hold_s, "transition": transition, "animating": draw(FAKE_CANVAS, 0.0)})

    monkeypatch.setattr(disney, "show_screen", fake_show_screen)
    return played


def test_initialize_park_information_screen(monkeypatch, screens):
    fake_matrix = FakeMatrix()
    drawn_on = []
    monkeypatch.setattr(disney, "render_park_information_screen", lambda canvas, park: drawn_on.append((canvas, park)))
    park = {"name": "Magic Kingdom"}
    disney.initialize_park_information_screen(fake_matrix, park)
    assert drawn_on == [(FAKE_CANVAS, park)]
    landmark, title = screens
    assert landmark == {"hold": disney.landmark_for("Magic Kingdom").SCREEN_S, "transition": "wipe", "animating": True}
    assert title["hold"] == 8 and title["animating"] is False
    assert title["transition"] in disney.PARK_REVEALS


def test_each_landmark_is_held_for_its_own_screen_length(monkeypatch, screens):
    monkeypatch.setattr(disney, "render_park_information_screen", lambda canvas, park: None)
    disney.initialize_park_information_screen(FakeMatrix(), {"name": "Disney's Hollywood Studios"})
    # The test board is 64x32, where the tower gets its longest screen: the tilt comes first.
    assert screens[0]["hold"] == 5.5, "the tower is held for its own, board-specific screen length"


def test_party_night_swaps_the_castle_for_the_partys_landmark(monkeypatch, screens):
    monkeypatch.setattr(disney, "render_park_information_screen", lambda canvas, park: None)
    shown = []
    real_landmark_screen = disney.landmark_screen
    monkeypatch.setattr(
        disney, "landmark_screen", lambda scene: shown.append(type(scene)) or real_landmark_screen(scene)
    )
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    party_night = {
        "name": "Magic Kingdom",
        "seasonalEvent": "halloween",
        "schedule": [{"type": "TICKETED_EVENT", "date": today, "description": "Special Ticketed Event"}],
    }
    disney.initialize_park_information_screen(FakeMatrix(), party_night)
    disney.initialize_park_information_screen(FakeMatrix(), dict(party_night, schedule=[]))
    assert [cls.__name__ for cls in shown] == ["FriendlyJackOLanternLandmark", "CastleLandmark"]


def test_race_day_swaps_epcots_landmark_for_the_races(monkeypatch, screens):
    import utils.special_events as special_events

    monkeypatch.setattr(disney, "render_park_information_screen", lambda canvas, park: None)
    shown = []
    real_landmark_screen = disney.landmark_screen
    monkeypatch.setattr(
        disney, "landmark_screen", lambda scene: shown.append(type(scene)) or real_landmark_screen(scene)
    )
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    monkeypatch.setattr(
        special_events, "DATED_LANDMARKS", [{"date": today, "park": "epcot", "landmark": "WineAndDine5KLandmark"}]
    )
    disney.initialize_park_information_screen(FakeMatrix(), {"name": "EPCOT"})
    disney.initialize_park_information_screen(FakeMatrix(), {"name": "Magic Kingdom"})
    assert [cls.__name__ for cls in shown] == ["WineAndDine5KLandmark", "CastleLandmark"]
    assert screens[0]["hold"] == 5.0


def test_parks_without_a_landmark_go_straight_to_the_title(monkeypatch, screens):
    monkeypatch.setattr(disney, "render_park_information_screen", lambda canvas, park: None)
    disney.initialize_park_information_screen(FakeMatrix(), {"name": "Cedar Point"})
    assert len(screens) == 1 and screens[0]["hold"] == 8


def test_park_screens_are_revealed_by_both_tink_and_buzz(monkeypatch, screens):
    monkeypatch.setattr(disney, "render_park_information_screen", lambda canvas, park: None)
    for _ in range(60):
        disney.initialize_park_information_screen(FakeMatrix(), {"name": "Magic Kingdom"})
    titles = [s for s in screens if s["hold"] == 8]
    assert {s["transition"] for s in titles} == {"tink", "buzz"}
    assert set(disney.PARK_REVEALS) <= set(disney_animation.TRANSITIONS)


def test_loop_through_attractions(monkeypatch, screens):
    fake_matrix = FakeMatrix()
    drawn = []
    # Pin the surprise roll: Baymax or Genie fire on a few percent of runs and would
    # otherwise fail this "wipe" assertion now and then.
    monkeypatch.setattr(disney.random, "random", lambda: 1.0)
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, ride, t, expected: drawn.append(ride) or True)
    attraction = {"name": "Space Mountain", "waitTime": 30, "status": "OPERATING"}
    park = {"name": "Magic Kingdom", "attractions": [attraction]}
    disney.loop_through_attractions(fake_matrix, park)
    assert drawn == [attraction]
    assert drawn[0] is not attraction, "the updater threads mutate the live dict; animate a snapshot"
    assert screens == [{"hold": 8, "transition": "wipe", "animating": True}]


def test_each_ride_screen_beats_the_heartbeat_once_shown(monkeypatch, screens):
    beats = []
    monkeypatch.setattr(disney.heartbeat, "beat", lambda **kwargs: beats.append((len(screens), kwargs)))
    monkeypatch.setattr(disney.random, "random", lambda: 1.0)
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, ride, t, expected: True)
    rides = [
        {"name": "Space Mountain", "waitTime": 30, "status": "OPERATING"},
        {"name": "Haunted Mansion", "waitTime": 20, "status": "OPERATING"},
    ]
    disney.loop_through_attractions(FakeMatrix(), {"name": "Magic Kingdom", "attractions": rides})
    assert beats == [(1, {}), (2, {})], "after each screen, so the updater knows the new app draws"


def test_loop_through_attractions_passes_this_hours_forecast(monkeypatch, screens):
    seen = []
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, ride, t, expected: seen.append(expected))
    monkeypatch.setattr(disney, "forecast_wait_now", lambda forecast: forecast[0]["waitTime"] if forecast else None)
    park = {
        "name": "MK",
        "attractions": [
            {
                "name": "Space Mountain",
                "waitTime": 30,
                "status": "OPERATING",
                "forecast": [{"time": "x", "waitTime": 40}],
            },
            {"name": "Haunted Mansion", "waitTime": 10, "status": "OPERATING"},
        ],
    }
    disney.loop_through_attractions(FakeMatrix(), park)
    assert seen == [40, None]


def test_each_attraction_screen_keeps_its_own_ride(monkeypatch):
    """The next screen's sweep redraws the previous one; it must still show the previous ride."""
    screens = []
    monkeypatch.setattr(disney, "show_screen", lambda matrix, draw, hold_s, transition="wipe": screens.append(draw))
    drawn = []
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, ride, t, expected: drawn.append(ride["name"]))
    park = {
        "name": "MK",
        "attractions": [
            {"name": "Space Mountain", "waitTime": 30, "status": "OPERATING"},
            {"name": "Haunted Mansion", "waitTime": 10, "status": "OPERATING"},
        ],
    }
    disney.loop_through_attractions(FakeMatrix(), park)
    screens[0]("canvas", 1.0)
    assert drawn == ["Space Mountain"]


def test_show_trip_countdown(monkeypatch, screens):
    drawn = []
    monkeypatch.setattr(disney, "render_countdown_to_disney", lambda canvas, trip, t: drawn.append((trip, t)))
    trip = Trip(date(2023, 12, 25))
    disney.show_trip_countdown(FakeMatrix(), trip)
    assert screens[0]["hold"] == 7
    assert drawn == [(trip, 0.0)], "the screen animates, so it passes t through"


def test_show_trip_countdown_skips_when_no_trip(screens):
    disney.show_trip_countdown(FakeMatrix(), None)
    assert screens == []


def _trip_config(enabled=True, *entries):
    return {"trip_countdown": {"enabled": enabled, "trip_dates": list(entries)}}


@pytest.fixture
def infos(monkeypatch):
    logged = []
    monkeypatch.setattr(disney.debug, "info", lambda msg, *a: logged.append(msg))
    return logged


def test_play_trip_countdown_shows_the_next_trip_and_logs_it_once(monkeypatch, infos):
    shown = []
    monkeypatch.setattr(disney, "show_trip_countdown", lambda matrix, trip: shown.append(trip))
    soon, later = date.today() + timedelta(days=5), date.today() + timedelta(days=90)
    config = _trip_config(True, later.isoformat(), {"start": soon.isoformat(), "name": "Fall Trip"})

    first = disney.play_trip_countdown(FakeMatrix(), config)
    again = disney.play_trip_countdown(FakeMatrix(), config, first)

    assert first == again == Trip(soon, None, "Fall Trip")
    assert shown == [first, first]
    assert infos == [f"Trip countdown showing: Fall Trip ({soon.isoformat()})"]


def test_play_trip_countdown_skipped_when_disabled_or_no_trip(monkeypatch):
    monkeypatch.setattr(disney, "show_trip_countdown", lambda matrix, trip: pytest.fail("nothing to show"))
    previous = Trip(date(2020, 1, 1))
    future = (date.today() + timedelta(days=5)).isoformat()
    assert disney.play_trip_countdown(FakeMatrix(), _trip_config(False, future), previous) is previous
    assert disney.play_trip_countdown(FakeMatrix(), _trip_config(True, "2020-01-01"), previous) is previous
    assert disney.play_trip_countdown(FakeMatrix(), {}) is None


def test_play_trip_countdown_keeps_welcome_home_up_as_long_as_config_says(monkeypatch):
    shown = []
    monkeypatch.setattr(disney, "show_trip_countdown", lambda matrix, trip: shown.append(trip))
    ago = date.today() - timedelta(days=3)
    config = _trip_config(True, {"start": ago.isoformat(), "end": ago.isoformat()})

    disney.play_trip_countdown(FakeMatrix(), config)
    config["trip_countdown"]["welcome_home_days"] = 3
    disney.play_trip_countdown(FakeMatrix(), config)

    assert shown == [Trip(ago, ago)]


def test_log_configured_trips(infos):
    disney.log_configured_trips(
        _trip_config(True, "2026-11-10", {"start": "2027-03-14", "end": "2027-03-19", "name": "Spring"})
    )
    disney.log_configured_trips({})
    assert infos == [
        "Configured trips: ['2026-11-10', 'Spring (2027-03-14 to 2027-03-19)']",
        "No trip dates configured.",
    ]


# Test that loop_through_attractions only renders operating attractions.
def test_loop_through_attractions_skips_closed(monkeypatch, screens):
    fake_matrix = FakeMatrix()

    def fake_draw(canvas, attraction_info, t, expected):
        fake_matrix.rendered_attractions.append(attraction_info["name"])

    monkeypatch.setattr(disney, "draw_attraction_frame", fake_draw)

    # Build a dummy park with one closed and one operating attraction.
    park = {
        "name": "Magic Kingdom",
        "attractions": [
            {"name": "Haunted Mansion", "waitTime": "N/A", "status": "CLOSED"},
            {"name": "Splash Mountain", "waitTime": "20", "status": "OPERATING"},
        ],
    }
    disney.loop_through_attractions(fake_matrix, park)

    # Only the operating attraction should be rendered.
    assert "Splash Mountain" in fake_matrix.rendered_attractions
    assert "Haunted Mansion" not in fake_matrix.rendered_attractions


def test_loop_through_attractions_skips_empty_wait_time(monkeypatch, screens):
    fake_matrix = FakeMatrix()

    def fake_draw(canvas, attraction_info, t, expected):
        fake_matrix.rendered_attractions.append(attraction_info["name"])

    monkeypatch.setattr(disney, "draw_attraction_frame", fake_draw)

    park = {
        "name": "Hollywood Studios",
        "attractions": [
            {"name": "Meet Disney Jr. Stars", "waitTime": "", "status": ""},
            {"name": "Tron", "waitTime": "25", "status": "OPERATING"},
        ],
    }
    disney.loop_through_attractions(fake_matrix, park)

    assert "Tron" in fake_matrix.rendered_attractions
    assert "Meet Disney Jr. Stars" not in fake_matrix.rendered_attractions


def test_park_filter_limits_parks(monkeypatch):
    from api.disney_api import clean_park_name

    all_parks = [
        {"name": "Disney's Animal Kingdom Theme Park", "id": "ak-id"},
        {"name": "Magic Kingdom Park", "id": "mk-id"},
        {"name": "Disney's Hollywood Studios", "id": "hs-id"},
        {"name": "EPCOT", "id": "ep-id"},
    ]
    park_filter = ["Animal Kingdom"]
    filtered = [p for p in all_parks if clean_park_name(p["name"]) in park_filter]
    assert len(filtered) == 1
    assert filtered[0]["id"] == "ak-id"


# Note: Testing main() is more challenging because it runs an infinite loop.
# If needed, you could refactor main() for better testability (e.g., extract functionality into smaller functions)a


def _roll_for(name):
    """A roll in the middle of `name`'s slice of SURPRISES, whatever order they're in."""
    start = 0.0
    for visitor, chance in disney.SURPRISES.items():
        if visitor == name:
            return start + chance / 2
        start += chance
    raise KeyError(name)


@pytest.mark.parametrize("visitor", list(disney.SURPRISES))
def test_each_surprise_visitor_turns_up_on_their_own_roll(monkeypatch, screens, visitor):
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, ride, t, expected: False)
    park = {"name": "MK", "attractions": [{"name": "Space Mountain", "waitTime": 30, "status": "OPERATING"}]}
    monkeypatch.setattr(disney.random, "random", lambda: _roll_for(visitor))
    disney.loop_through_attractions(FakeMatrix(64, 64), park)
    assert screens[-1]["transition"] == visitor
    assert visitor in disney_animation.TRANSITIONS


def test_the_archer_is_a_plain_wipe_on_a_64x32_board(monkeypatch, screens):
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, ride, t, expected: False)
    park = {"name": "MK", "attractions": [{"name": "Space Mountain", "waitTime": 30, "status": "OPERATING"}]}
    monkeypatch.setattr(disney.random, "random", lambda: _roll_for("archer"))
    disney.loop_through_attractions(FakeMatrix(64, 32), park)
    assert screens[-1]["transition"] == "wipe", "she's 54 rows tall"


def test_ride_visitors_are_characters():
    for name in disney.RIDE_VISITORS:
        assert name in disney_animation.TRANSITIONS


def test_the_falcon_stays_out_of_the_random_rotation():
    assert "falcon" not in disney.SURPRISES, "it only turns up on its own rides"


def test_mike_visits_the_laugh_floor_one_time_in_ten(monkeypatch, screens):
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, r, t, expected: False)
    park = {
        "name": "MK",
        "attractions": [{"name": "Monsters, Inc. Laugh Floor", "waitTime": 10, "status": "OPERATING"}],
    }
    monkeypatch.setattr(disney.random, "random", lambda: 0.09)
    disney.loop_through_attractions(FakeMatrix(), park)
    monkeypatch.setattr(disney.random, "random", lambda: 0.13)  # past the visitor and, under the cap, every surprise
    disney.loop_through_attractions(FakeMatrix(), park)
    assert [s["transition"] for s in screens[-2:]] == ["mike", "wipe"]


@pytest.mark.parametrize("ride", ["Millennium Falcon: Smugglers Run", "Star Wars: Rise of the Resistance"])
def test_the_falcon_visits_galaxys_edge_rides_one_time_in_ten(monkeypatch, screens, ride):
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, r, t, expected: False)
    park = {"name": "Hollywood Studios", "attractions": [{"name": ride, "waitTime": 45, "status": "OPERATING"}]}
    monkeypatch.setattr(disney.random, "random", lambda: 0.09)
    disney.loop_through_attractions(FakeMatrix(), park)
    monkeypatch.setattr(disney.random, "random", lambda: 0.13)  # past the visitor and, under the cap, every surprise
    disney.loop_through_attractions(FakeMatrix(), park)
    assert [s["transition"] for s in screens[-2:]] == ["falcon", "wipe"]


def test_the_falcon_never_visits_other_rides(monkeypatch, screens):
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, r, t, expected: False)
    park = {"name": "MK", "attractions": [{"name": "Space Mountain", "waitTime": 30, "status": "OPERATING"}]}
    monkeypatch.setattr(disney.random, "random", lambda: 0.0)
    disney.loop_through_attractions(FakeMatrix(), park)
    assert screens[-1]["transition"] != "falcon"


@pytest.mark.parametrize(
    "ride, rolls",
    [
        ("Star Wars: Rise of the Resistance", [0.5, 0.09]),
        ("Millennium Falcon: Smugglers Run", [0.5, 0.09]),
        ("Star Tours – The Adventures Continue", [0.09]),
    ],
)
def test_the_lightsabers_clash_on_the_star_wars_rides_one_time_in_ten(monkeypatch, screens, ride, rolls):
    assert "saber_clash" not in disney.SURPRISES, "only on the Star Wars rides"
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, r, t, expected: False)
    park = {"name": "Hollywood Studios", "attractions": [{"name": ride, "waitTime": 45, "status": "OPERATING"}]}
    rolls = iter(rolls)  # on Galaxy's Edge the Falcon rolls first and passes
    monkeypatch.setattr(disney.random, "random", lambda: next(rolls))
    disney.loop_through_attractions(FakeMatrix(), park)
    assert screens[-1]["transition"] == "saber_clash"


@pytest.mark.parametrize(
    "ride, rolls",
    [
        ("Star Wars: Rise of the Resistance", [0.5, 0.5, 0.09]),
        ("Millennium Falcon: Smugglers Run", [0.5, 0.5, 0.09]),
        ("Star Tours – The Adventures Continue", [0.5, 0.09]),
    ],
)
def test_luke_and_vader_duel_on_the_star_wars_rides_one_time_in_ten(monkeypatch, screens, ride, rolls):
    assert "saber_duel" not in disney.SURPRISES, "only on the Star Wars rides"
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, r, t, expected: False)
    park = {"name": "Hollywood Studios", "attractions": [{"name": ride, "waitTime": 45, "status": "OPERATING"}]}
    rolls = iter(rolls)  # the Falcon (on Galaxy's Edge) and the blades-only clash roll first and pass
    monkeypatch.setattr(disney.random, "random", lambda: next(rolls))
    disney.loop_through_attractions(FakeMatrix(), park)
    assert screens[-1]["transition"] == "saber_duel"


@pytest.mark.parametrize("visitor", ["saber_clash", "saber_duel"])
def test_the_lightsabers_never_come_out_on_other_rides(monkeypatch, screens, visitor):
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, r, t, expected: False)
    park = {"name": "MK", "attractions": [{"name": "Space Mountain", "waitTime": 30, "status": "OPERATING"}]}
    monkeypatch.setattr(disney.random, "random", lambda: 0.0)
    disney.loop_through_attractions(FakeMatrix(), park)
    assert screens[-1]["transition"] != visitor


@pytest.mark.parametrize("ride", ["Slinky Dog Dash", "Toy Story Mania!", "Alien Swirling Saucers"])
def test_rex_stomps_through_toy_story_land_one_time_in_ten(monkeypatch, screens, ride):
    assert "rex" not in disney.SURPRISES, "only on his own land's rides"
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, r, t, expected: False)
    park = {"name": "Hollywood Studios", "attractions": [{"name": ride, "waitTime": 45, "status": "OPERATING"}]}
    monkeypatch.setattr(disney.random, "random", lambda: 0.09)
    disney.loop_through_attractions(FakeMatrix(), park)
    monkeypatch.setattr(disney.random, "random", lambda: 0.13)  # past the visitor and, under the cap, every surprise
    disney.loop_through_attractions(FakeMatrix(), park)
    assert [s["transition"] for s in screens[-2:]] == ["rex", "wipe"]


def test_pooh_floats_through_his_own_ride_one_time_in_ten(monkeypatch, screens):
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, r, t, expected: False)
    park = {
        "name": "MK",
        "attractions": [{"name": "The Many Adventures of Winnie the Pooh", "waitTime": 20, "status": "OPERATING"}],
    }
    monkeypatch.setattr(disney.random, "random", lambda: 0.09)
    disney.loop_through_attractions(FakeMatrix(), park)
    monkeypatch.setattr(disney.random, "random", lambda: 0.13)  # past the visitor and, under the cap, every surprise
    disney.loop_through_attractions(FakeMatrix(), park)
    assert [s["transition"] for s in screens[-2:]] == ["pooh", "wipe"]


@pytest.mark.parametrize("ride", ["Toy Story Mania!", "Alien Swirling Saucers"])
def test_the_claw_chooses_an_alien_on_their_rides_one_time_in_ten(monkeypatch, screens, ride):
    assert "aliens" not in disney.SURPRISES, "only on their own rides"
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, r, t, expected: False)
    park = {"name": "Hollywood Studios", "attractions": [{"name": ride, "waitTime": 30, "status": "OPERATING"}]}
    rolls = iter([0.5, 0.09, 0.5])  # Rex passes, the Aliens come in
    monkeypatch.setattr(disney.random, "random", lambda: next(rolls))
    disney.loop_through_attractions(FakeMatrix(), park)
    assert screens[-1]["transition"] == "aliens"


@pytest.mark.parametrize(
    "wait, expected",
    [(5, "aliens_toys"), (3, "aliens_toys"), (0, "aliens_toys"), (6, "wipe"), ("Down", "wipe"), (True, "wipe")],
)
def test_buzz_and_woody_are_in_the_claw_scene_every_time_at_a_short_wait(monkeypatch, screens, wait, expected):
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, r, t, expected: False)
    park = {
        "name": "Hollywood Studios",
        "attractions": [{"name": "Alien Swirling Saucers", "waitTime": wait, "status": "OPERATING"}],
    }
    monkeypatch.setattr(disney.random, "random", lambda: 0.99)  # no roll would bring anyone
    disney.loop_through_attractions(FakeMatrix(), park)
    assert screens[-1]["transition"] == expected


def test_the_aliens_stay_off_slinky_dog_dash(monkeypatch, screens):
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, r, t, expected: False)
    park = {
        "name": "Hollywood Studios",
        "attractions": [{"name": "Slinky Dog Dash", "waitTime": 30, "status": "OPERATING"}],
    }
    rolls = iter([0.5, 0.0, 0.5])
    monkeypatch.setattr(disney.random, "random", lambda: next(rolls))
    disney.loop_through_attractions(FakeMatrix(), park)
    assert screens[-1]["transition"] != "aliens"


def test_rex_never_visits_other_rides(monkeypatch, screens):
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, r, t, expected: False)
    park = {
        "name": "Hollywood Studios",
        "attractions": [{"name": "Tower of Terror", "waitTime": 30, "status": "OPERATING"}],
    }
    monkeypatch.setattr(disney.random, "random", lambda: 0.0)
    disney.loop_through_attractions(FakeMatrix(), park)
    assert screens[-1]["transition"] != "rex"


PARTY_MEET = "Meet Jack Skellington and Sally at Mickey's Not-So-Scary Halloween Party"
# The live data's own name for the Christmas party's meet, curly apostrophe and all.
CHRISTMAS_MEET = "Meet Santa Jack and Sally at Mickey’s Very Merry Christmas Party"
MEETS = [(PARTY_MEET, "jack_sally"), (CHRISTMAS_MEET, "jack_sally_christmas")]


@pytest.mark.parametrize(("meet", "visitor"), MEETS)
def test_jack_sally_and_zero_visit_their_meet_half_the_time(monkeypatch, screens, meet, visitor):
    assert visitor not in disney.SURPRISES, "only on their own meet, which only party nights list"
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, r, t, expected: False)
    park = {"name": "Magic Kingdom", "attractions": [{"name": meet, "waitTime": 25, "status": "OPERATING"}]}
    monkeypatch.setattr(disney.random, "random", lambda: 0.49)
    disney.loop_through_attractions(FakeMatrix(), park)
    monkeypatch.setattr(disney.random, "random", lambda: 0.51)  # past the visitor and every surprise
    disney.loop_through_attractions(FakeMatrix(), park)
    assert [s["transition"] for s in screens[-2:]] == [visitor, "wipe"]


@pytest.mark.parametrize(
    "ride",
    [
        "Captain Jack’s Buccaneer Bash at Mickey’s Not-So-Scary Halloween Party",
        "Join Santa Claus at Mickey’s Very Merry Christmas Party",
        "Space Mountain",
    ],
)
def test_jack_sally_and_zero_keep_to_their_own_meet(monkeypatch, screens, ride):
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, r, t, expected: False)
    park = {"name": "Magic Kingdom", "attractions": [{"name": ride, "waitTime": 15, "status": "OPERATING"}]}
    monkeypatch.setattr(disney.random, "random", lambda: 0.0)
    disney.loop_through_attractions(FakeMatrix(), park)
    assert screens[-1]["transition"] not in ("jack_sally", "jack_sally_christmas")


@pytest.mark.parametrize(("meet", "other"), [(PARTY_MEET, "jack_sally_christmas"), (CHRISTMAS_MEET, "jack_sally")])
def test_each_meet_gets_its_own_seasons_jack_and_sally(monkeypatch, screens, meet, other):
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, r, t, expected: False)
    park = {"name": "Magic Kingdom", "attractions": [{"name": meet, "waitTime": 15, "status": "OPERATING"}]}
    for roll in (0.0, 0.2, 0.49):
        monkeypatch.setattr(disney.random, "random", lambda roll=roll: roll)
        disney.loop_through_attractions(FakeMatrix(), park)
        assert screens[-1]["transition"] != other


def test_surprise_slices_match_their_chances_and_stay_rare():
    chances = disney.SURPRISES
    assert all(0 < c < 0.05 for c in chances.values()), "each kept rare on purpose"
    assert sum(chances.values()) < 0.13, (
        "so the plain wipe is still the norm (the cap went from 10% to 12% for Tigger, 13% for Forky; Kevin takes it to 12.9%)"
    )
    assert sum(chances.values()) == pytest.approx(0.129), "12.9% since Kevin joined; change this with the map"
    samples = [i / 100000 for i in range(100000)]
    seen = [disney._surprise(r) for r in samples]
    for name, chance in chances.items():
        assert seen.count(name) / len(samples) == pytest.approx(chance, abs=1e-4), (
            "a visitor's odds are its own chance, not shifted by where it sits in the map"
        )
    edge = 0.0
    for chance in chances.values():
        edge += chance  # added up like _surprise does; sum() rounds differently since Python 3.12
    assert disney._surprise(edge) == "wipe"
    assert disney._surprise(0.999) == "wipe"


# ---- surprises on the settings page ----


@pytest.fixture
def surprises_set(monkeypatch):
    def use(config):
        monkeypatch.setattr(disney, "surprises", disney.surprise_settings(config))

    return use


def test_a_character_turned_off_gets_the_plain_wipe_on_their_roll(monkeypatch, screens, surprises_set):
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, ride, t, expected: False)
    park = {"name": "MK", "attractions": [{"name": "Space Mountain", "waitTime": 30, "status": "OPERATING"}]}
    monkeypatch.setattr(disney.random, "random", lambda: _roll_for("genie"))
    surprises_set({"characters": {"genie": {"on": False}}})
    disney.loop_through_attractions(FakeMatrix(64, 64), park)
    assert screens[-1]["transition"] == "wipe"
    surprises_set({"characters": {"baymax": {"on": False}}})
    disney.loop_through_attractions(FakeMatrix(64, 64), park)
    assert screens[-1]["transition"] == "genie", "others are untouched"


def test_a_ride_visitor_turned_off_stays_away_from_their_ride(monkeypatch, screens, surprises_set):
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, ride, t, expected: False)
    park = {"name": "MK", "attractions": [{"name": "Seven Dwarfs Mine Train", "waitTime": 3, "status": "OPERATING"}]}
    monkeypatch.setattr(disney.random, "random", lambda: 0.99)
    disney.loop_through_attractions(FakeMatrix(), park)
    assert screens[-1]["transition"] == "mine_train_snow"
    surprises_set({"characters": {"mine_train": {"on": False}}})
    disney.loop_through_attractions(FakeMatrix(), park)
    assert screens[-1]["transition"] == "wipe", "the short-wait full train is one of the mine train's looks"


def test_the_master_switch_off_makes_every_screen_change_a_wipe(monkeypatch, screens, surprises_set):
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, ride, t, expected: False)
    park = {"name": "MK", "attractions": [{"name": "Space Mountain", "waitTime": 30, "status": "OPERATING"}]}
    monkeypatch.setattr(disney.random, "random", lambda: _roll_for("genie"))
    surprises_set({"enabled": False})
    disney.loop_through_attractions(FakeMatrix(64, 64), park)
    assert screens[-1]["transition"] == "wipe"
    assert disney._park_reveal() == "wipe"


def test_force_surprise_overrides_what_is_turned_off(monkeypatch, screens, surprises_set):
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, ride, t, expected: False)
    park = {"name": "MK", "attractions": [{"name": "Space Mountain", "waitTime": 30, "status": "OPERATING"}]}
    surprises_set({"enabled": False})
    disney.set_forced_surprise("genie")
    try:
        disney.loop_through_attractions(FakeMatrix(64, 64), park)
    finally:
        disney.set_forced_surprise(None)
    assert screens[-1]["transition"] == "genie"


def test_a_chance_set_on_the_page_moves_that_characters_slice_of_the_roll(surprises_set):
    surprises_set({"characters": {"genie": {"chance": 50}}})
    assert disney._surprise(0.49) == "genie" and disney._surprise(0.51) != "genie"
    surprises_set({"characters": {"genie": {"chance": 0}}})
    assert disney._surprise(0.0) == "baymax", "a chance of 0 takes the slice away, so the next one starts at 0"
    surprises_set({})
    assert disney._surprise(0.004) == "genie", "unset: the table's own chance"


def test_a_chance_set_for_a_ride_visitors_own_rides_replaces_the_tables(monkeypatch, surprises_set):
    monkeypatch.setattr(disney.random, "random", lambda: 0.2)
    assert disney._ride_visitor("Rise of the Resistance") is None, "10% by default: a 0.2 roll misses"
    surprises_set({"characters": {"falcon": {"ride_chance": 25}}})
    assert disney._ride_visitor("Rise of the Resistance") == "falcon"
    surprises_set({"characters": {n: {"ride_chance": 0} for n in ("falcon", "saber_clash", "saber_duel")}})
    monkeypatch.setattr(disney.random, "random", lambda: 0.0)
    assert disney._ride_visitor("Rise of the Resistance") is None


def test_rides_chosen_on_the_page_replace_a_characters_usual_rides(monkeypatch, surprises_set):
    monkeypatch.setattr(disney.random, "random", lambda: 0.0)
    assert disney._ride_visitor("Space Mountain") is None
    assert disney._ride_visitor("Rise of the Resistance") == "falcon"
    surprises_set({"characters": {"falcon": {"rides": ["Space Mountain"]}}})
    assert disney._ride_visitor("Space Mountain") == "falcon", "added to a ride"
    assert disney._ride_visitor("Rise of the Resistance") != "falcon", "and no longer on its usual ones"


def test_an_empty_ride_list_takes_a_character_off_all_their_rides(monkeypatch, surprises_set):
    monkeypatch.setattr(disney.random, "random", lambda: 0.0)
    assert disney._ride_visitor("Rise of the Resistance") == "falcon"
    surprises_set({"characters": {"falcon": {"rides": []}}})
    assert disney._ride_visitor("Rise of the Resistance") != "falcon", "the others on that ride still can"
    assert disney._ride_visitor("Space Mountain") is None
    surprises_set({"characters": {"falcon": {"chance": 5}}})
    assert disney._ride_visitor("Rise of the Resistance") == "falcon", "settings without a rides key leave them be"


def test_a_character_with_no_rides_of_their_own_is_added_to_the_rides_chosen_at_ten_percent(monkeypatch, surprises_set):
    surprises_set({"characters": {"genie": {"rides": ["Test Track"]}}})
    monkeypatch.setattr(disney.random, "random", lambda: 0.09)
    assert disney._ride_visitor("Test Track") == "genie" and disney._ride_visitor("Space Mountain") is None
    monkeypatch.setattr(disney.random, "random", lambda: 0.11)
    assert disney._ride_visitor("Test Track") is None
    surprises_set({"characters": {"genie": {"rides": ["Test Track"], "ride_chance": 50}}})
    monkeypatch.setattr(disney.random, "random", lambda: 0.4)
    assert disney._ride_visitor("Test Track") == "genie"


def test_a_character_added_to_rides_still_obeys_the_off_switch(monkeypatch, screens, surprises_set):
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, ride, t, expected: False)
    monkeypatch.setattr(disney.random, "random", lambda: 0.0)
    park = {"name": "EPCOT", "attractions": [{"name": "Test Track", "waitTime": 30, "status": "OPERATING"}]}
    surprises_set({"characters": {"genie": {"rides": ["Test Track"]}}})
    disney.loop_through_attractions(FakeMatrix(64, 64), park)
    assert screens[-1]["transition"] == "genie"
    surprises_set({"characters": {"genie": {"rides": ["Test Track"], "on": False}}})
    disney.loop_through_attractions(FakeMatrix(64, 64), park)
    assert screens[-1]["transition"] == "wipe"


def test_chosen_rides_for_the_mine_train_move_its_short_wait_train_too(monkeypatch, surprises_set):
    monkeypatch.setattr(disney.random, "random", lambda: 0.99)
    assert disney._ride_visitor("Seven Dwarfs Mine Train", 3) == "mine_train_snow"
    surprises_set({"characters": {"mine_train": {"rides": ["Space Mountain"]}}})
    assert disney._ride_visitor("Seven Dwarfs Mine Train", 3) is None
    assert disney._ride_visitor("Space Mountain", 3) == "mine_train_snow"


def test_a_character_given_a_chance_on_any_ride_screen_joins_the_roll_after_the_table(surprises_set):
    surprises_set({"characters": {"falcon": {"chance": 10}, "wipe": {"chance": 50}, "not_a_character": {"chance": 50}}})
    table_end = sum(disney.SURPRISES.values())
    assert disney._surprise(table_end + 0.05) == "falcon" and disney._surprise(table_end + 0.11) == "wipe"
    assert disney._surprise(0.004) == "genie", "the table's own slices don't move"


def test_park_titles_pick_only_the_allowed_reveal(surprises_set):
    surprises_set({"characters": {"tink": {"on": False}}})
    assert {disney._park_reveal() for _ in range(30)} == {"buzz"}
    surprises_set({})
    assert {disney._park_reveal() for _ in range(60)} == {"tink", "buzz"}


def test_every_surprise_the_settings_page_hides_is_never_rolled():
    from utils.config import SURPRISES_UNUSED

    rolled = set(disney.SURPRISES) | set(disney.RIDE_VISITORS) | set(disney.PARK_REVEALS)
    assert not rolled & set(SURPRISES_UNUSED)


# ---- Happily Ever After fireworks ----

HEA_START = datetime(2026, 9, 27, 1, 30, tzinfo=UTC)
HEA_PARKS = [
    {
        "name": "Magic Kingdom",
        "attractions": [
            {"name": "Happily Ever After", "status": "OPERATING", "waitTime": None, "showtimes": [HEA_START]}
        ],
    }
]


@pytest.fixture
def fireworks_played(monkeypatch):
    played = []
    monkeypatch.setattr(
        disney,
        "render_castle_fireworks",
        lambda matrix, duration, title=True, theme=None: played.append((duration, title, theme)),
    )
    monkeypatch.setattr(disney, "_shows_played", set())
    monkeypatch.setattr(disney, "load_score", lambda name, **kwargs: None)  # the random fireworks; see the score tests
    return played


def test_fireworks_play_without_the_title_once_per_performance(fireworks_played):
    now = HEA_START + timedelta(seconds=8)
    assert disney.play_fireworks_show_if_due(FakeMatrix(), HEA_PARKS, now=now) is True
    assert fireworks_played == [(disney.FIREWORKS_SHOW_S - 8, False, None)], "until the window ends, no title"
    assert disney.play_fireworks_show_if_due(FakeMatrix(), HEA_PARKS, now=now + timedelta(seconds=40)) is False
    assert len(fireworks_played) == 1, "the same performance never plays twice"


def test_fireworks_play_the_shows_sound_until_they_end(monkeypatch):
    events = []

    class Recorder:
        def __init__(self, names, settings, now):
            events.append(("sound", names, settings, now))

        def __enter__(self):
            events.append("start")

        def __exit__(self, *exc):
            events.append("stop")

    monkeypatch.setattr(disney, "playing", Recorder)
    monkeypatch.setattr(disney, "render_castle_fireworks", lambda matrix, **kwargs: events.append("fireworks"))
    monkeypatch.setattr(disney, "load_score", lambda name, **kwargs: None)
    monkeypatch.setattr(disney, "_shows_played", set())
    monkeypatch.setattr(disney, "sound", disney.SoundSettings(True))
    now = HEA_START + timedelta(seconds=8)
    assert disney.play_fireworks_show_if_due(FakeMatrix(), HEA_PARKS, now=now) is True
    assert events == [("sound", ["fireworks"], disney.SoundSettings(True), now), "start", "fireworks", "stop"], (
        "a default-length show plays only the generic clip"
    )


def test_a_playing_show_is_in_the_heartbeat_until_it_ends(monkeypatch, fireworks_played):
    beats = []
    monkeypatch.setattr(disney.heartbeat, "beat", lambda **kwargs: beats.append((len(fireworks_played), kwargs)))
    disney.play_fireworks_show_if_due(FakeMatrix(), HEA_PARKS, now=HEA_START + timedelta(seconds=8))
    assert beats == [(0, {"show": "Happily Ever After", "show_s": disney.FIREWORKS_SHOW_S - 8}), (1, {})], (
        "no update starts mid-show"
    )


def test_a_show_with_a_score_plays_the_whole_synced_show_with_its_music(monkeypatch):
    events = []

    class Recorder:
        def __init__(self, names, settings, now):
            events.append(("sound", names[0]))

        def __enter__(self):
            events.append("start")

        def __exit__(self, *exc):
            events.append("stop")

    monkeypatch.setattr(disney, "playing", Recorder)
    monkeypatch.setattr(disney, "render_castle_fireworks", lambda *a, **k: events.append("random fireworks"))
    monkeypatch.setattr(disney, "render_music_show", lambda matrix, score: events.append(("synced", score.name)))
    monkeypatch.setattr(disney, "_shows_played", set())
    monkeypatch.setattr(disney, "show_settings_by_clip", {"happily-ever-after": disney.ShowSettings(True, "v1")})
    # The real score: Happily Ever After has one in display/fireworks/shows/.
    late = HEA_START + timedelta(seconds=90)
    assert disney.play_fireworks_show_if_due(FakeMatrix(), HEA_PARKS, now=late) is True
    assert events == [("sound", "happily-ever-after"), "start", ("synced", "happily-ever-after"), "stop"], (
        "the whole show from the top, however late the board cut in"
    )


def test_the_synced_show_plays_in_the_configured_version(monkeypatch):
    asked = []
    monkeypatch.setattr(disney, "load_score", lambda name, version: asked.append((name, version)))
    monkeypatch.setattr(disney, "render_castle_fireworks", lambda *a, **k: None)
    monkeypatch.setattr(disney, "_shows_played", set())
    monkeypatch.setattr(disney, "show_settings_by_clip", {"happily-ever-after": disney.ShowSettings(True, "v2")})
    assert disney.play_fireworks_show_if_due(FakeMatrix(), HEA_PARKS, now=HEA_START + timedelta(seconds=5))
    assert asked == [("happily-ever-after", "v2")]


def test_a_show_is_short_by_default_even_with_a_score(fireworks_played, monkeypatch):
    asked = []
    monkeypatch.setattr(disney, "load_score", lambda name, **kwargs: asked.append(name))
    monkeypatch.setattr(disney, "show_settings_by_clip", {})
    assert disney.play_fireworks_show_if_due(FakeMatrix(), HEA_PARKS, now=HEA_START + timedelta(seconds=8))
    assert fireworks_played == [(disney.FIREWORKS_SHOW_S - 8, False, None)]
    assert asked == [], "the score isn't even loaded"


def test_a_disabled_show_never_cuts_in_and_the_others_still_do(fireworks_played, monkeypatch):
    monkeypatch.setattr(disney, "show_settings_by_clip", {"happily-ever-after": disney.ShowSettings(False)})
    assert not disney.play_fireworks_show_if_due(FakeMatrix(), HEA_PARKS, now=HEA_START + timedelta(seconds=8))
    assert fireworks_played == []
    parks = _mk_tonight("2026-09-26")  # a party night: its own show, not set to off
    assert disney.play_fireworks_show_if_due(FakeMatrix(), parks, now=SPOOKY_START + timedelta(seconds=2))


def test_show_setting_matches_loosely_and_defaults_to_enabled_and_default(monkeypatch):
    full = disney.ShowSettings(True, "v2")
    monkeypatch.setattr(disney, "show_settings_by_clip", {"disneys-not-so-spooky-spectacular": full})
    assert disney.show_setting("Disney's Not-So-Spooky Spectacular") == full
    assert disney.show_setting("Happily Ever After") == disney.ShowSettings(True, "default")


def test_no_fireworks_outside_the_show_or_without_magic_kingdom(fireworks_played):
    assert not disney.play_fireworks_show_if_due(FakeMatrix(), HEA_PARKS, now=HEA_START - timedelta(minutes=1))
    assert not disney.play_fireworks_show_if_due(
        FakeMatrix(), HEA_PARKS, now=HEA_START + timedelta(seconds=disney.FIREWORKS_SHOW_S)
    )
    epcot = [{"name": "EPCOT", "attractions": [{"name": "Spaceship Earth", "status": "OPERATING", "waitTime": 15}]}]
    assert not disney.play_fireworks_show_if_due(FakeMatrix(), epcot, now=HEA_START + timedelta(seconds=5))
    assert fireworks_played == []


SPOOKY_START = HEA_START + timedelta(hours=1)  # 10:30pm in Orlando on Sep 26


def _mk_tonight(party_date, seasonal="halloween"):
    """Magic Kingdom listing both nightly shows at 10:30pm, on a night that may be a party night."""
    # The API's name after the party suffix is stripped, with its curly apostrophe.
    return [
        {
            "name": "Magic Kingdom",
            "timezone": "America/New_York",
            "seasonalEvent": seasonal,
            "schedule": [{"type": "TICKETED_EVENT", "date": party_date, "description": "Special Ticketed Event"}],
            "attractions": [
                {
                    "name": "Disney\u2019s Not-So-Spooky Spectacular",
                    "status": "OPERATING",
                    "waitTime": None,
                    "showtimes": [SPOOKY_START],
                },
                {"name": "Happily Ever After", "status": "OPERATING", "waitTime": None, "showtimes": [SPOOKY_START]},
            ],
        }
    ]


def test_party_night_plays_the_partys_show_in_its_theme(fireworks_played):
    parks = _mk_tonight("2026-09-26")
    assert disney.play_fireworks_show_if_due(FakeMatrix(), parks, now=SPOOKY_START + timedelta(seconds=2)) is True
    assert fireworks_played == [(disney.FIREWORKS_SHOW_S - 2, False, "halloween")], "only the party's show"
    assert disney.play_fireworks_show_if_due(FakeMatrix(), parks, now=SPOOKY_START + timedelta(seconds=60)) is False


def test_ordinary_night_plays_happily_ever_after_not_the_party_show(fireworks_played):
    parks = _mk_tonight("2026-09-27")  # the party is tomorrow
    assert disney.play_fireworks_show_if_due(FakeMatrix(), parks, now=SPOOKY_START + timedelta(seconds=2)) is True
    assert fireworks_played == [(disney.FIREWORKS_SHOW_S - 2, False, None)]


def test_ride_loop_checks_for_the_show_before_each_screen(monkeypatch, screens):
    order = []
    monkeypatch.setattr(disney, "play_fireworks_show_if_due", lambda matrix, parks: order.append("check"))
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, ride, t, expected: order.append("ride"))
    monkeypatch.setattr(disney.random, "random", lambda: 1.0)
    park = {
        "name": "MK",
        "attractions": [
            {"name": "Space Mountain", "waitTime": 30, "status": "OPERATING"},
            {"name": "Haunted Mansion", "waitTime": 10, "status": "OPERATING"},
        ],
    }
    disney.loop_through_attractions(FakeMatrix(), park, HEA_PARKS)
    assert order == ["check", "ride", "check", "ride"]


# ---- force_surprise ----


def test_force_surprise_plays_that_visitor_on_every_ride_screen(monkeypatch, screens):
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, ride, t, expected: False)
    monkeypatch.setattr(disney.random, "random", lambda: 0.99)
    park = {"name": "MK", "attractions": [{"name": n, "waitTime": 30, "status": "OPERATING"} for n in ("A", "B", "C")]}
    disney.set_forced_surprise("genie")
    try:
        disney.loop_through_attractions(FakeMatrix(), park)
    finally:
        disney.set_forced_surprise(None)
    assert [s["transition"] for s in screens] == ["genie"] * 3


def test_force_surprise_ignores_names_that_are_not_characters(monkeypatch):
    warnings = []
    monkeypatch.setattr(disney.debug, "warning", warnings.append)
    for bad in ("gennie", "wipe"):
        disney.set_forced_surprise(bad)
        assert disney.forced_surprise is None
    assert len(warnings) == 2 and "slinky_wrap" in warnings[0], "the warning lists the valid choices"
    disney.set_forced_surprise("")
    assert disney.forced_surprise is None and len(warnings) == 2, "unset is silent"


@pytest.mark.parametrize(
    "wait, train",
    [
        (0, "mine_train_snow"),
        (5, "mine_train_snow"),
        (7, "mine_train_snow"),
        (6, "mine_train_all"),
        (10, "mine_train_all"),
        (15, "mine_train_all"),
        (16, None),
        (45, None),
        ("Down", None),
        ("Groups 1-5", None),
        (None, None),
        (True, None),
    ],
)
def test_the_mine_train_wait_decides_who_rides(wait, train):
    assert disney._mine_train_for_wait(wait) == train


@pytest.mark.parametrize("wait, train", [(10, "mine_train_all"), (7, "mine_train_snow"), (5, "mine_train_snow")])
def test_the_whole_mine_train_comes_every_time_at_a_short_wait(monkeypatch, screens, wait, train):
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, r, t, expected: False)
    monkeypatch.setattr(disney.random, "random", lambda: 0.99)  # no roll would bring a visitor
    park = {"name": "MK", "attractions": [{"name": "Seven Dwarfs Mine Train", "waitTime": wait, "status": "OPERATING"}]}
    disney.loop_through_attractions(FakeMatrix(), park)
    assert screens[-1]["transition"] == train


def test_a_few_dwarfs_ride_the_mine_train_one_time_in_ten_at_a_longer_wait(monkeypatch, screens):
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, r, t, expected: False)
    park = {"name": "MK", "attractions": [{"name": "Seven Dwarfs Mine Train", "waitTime": 45, "status": "OPERATING"}]}
    monkeypatch.setattr(disney.random, "random", lambda: 0.09)
    disney.loop_through_attractions(FakeMatrix(), park)
    monkeypatch.setattr(disney.random, "random", lambda: 0.13)  # past the visitor and, under the cap, every surprise
    disney.loop_through_attractions(FakeMatrix(), park)
    assert [s["transition"] for s in screens[-2:]] == ["mine_train", "wipe"]


def test_the_mine_train_stays_on_its_own_ride(monkeypatch, screens):
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, r, t, expected: False)
    monkeypatch.setattr(disney.random, "random", lambda: 0.99)
    park = {"name": "MK", "attractions": [{"name": "Space Mountain", "waitTime": 5, "status": "OPERATING"}]}
    disney.loop_through_attractions(FakeMatrix(), park)
    assert screens[-1]["transition"] == "wipe"
    assert not any(name.startswith("mine_train") for name in disney.SURPRISES)


# ---- Live updater threads ----


class _RecordingThread:
    started = []

    def __init__(self, target, args=(), kwargs=None, daemon=None):
        self.target, self.args, self.kwargs = target, args, kwargs or {}

    def start(self):
        _RecordingThread.started.append(self)


@pytest.mark.parametrize(
    "config",
    [
        {},
        {"websocket": {"enabled": True, "api_key": ""}},
        {"websocket": {"enabled": True, "api_key": "<KEY>"}},
        {"websocket": {"enabled": False, "api_key": "real-key"}},
        {"themeparks_api_key": None, "websocket_only": True},
    ],
)
def test_websocket_off_or_without_a_key_never_starts_the_websocket(monkeypatch, config):
    _RecordingThread.started = []
    monkeypatch.setattr(disney.threading, "Thread", _RecordingThread)
    disney.start_live_updaters(config, ["park"], 300, [])
    assert [t.target for t in _RecordingThread.started] == [disney.live_data_updater]
    assert _RecordingThread.started[0].kwargs == {"use_websocket": False, "ws_protocol": "preview"}


def test_websocket_enabled_with_a_real_key_starts_rest_and_the_websocket(monkeypatch):
    _RecordingThread.started = []
    monkeypatch.setattr(disney.threading, "Thread", _RecordingThread)
    disney.start_live_updaters({"websocket": {"enabled": True, "api_key": "real-key"}}, ["park"], 300, [])
    assert [t.target for t in _RecordingThread.started] == [disney.live_data_updater, disney.websocket_live_updater]
    assert _RecordingThread.started[0].kwargs == {"use_websocket": True, "ws_protocol": "preview"}
    assert _RecordingThread.started[1].args == ("real-key", [], "preview")


def test_websocket_protocol_legacy_set_explicitly_reaches_both_threads(monkeypatch):
    _RecordingThread.started = []
    monkeypatch.setattr(disney.threading, "Thread", _RecordingThread)
    config = {"websocket": {"enabled": True, "api_key": "real-key", "protocol": "legacy"}}
    disney.start_live_updaters(config, ["park"], 300, [])
    assert _RecordingThread.started[0].kwargs == {"use_websocket": True, "ws_protocol": "legacy"}
    assert _RecordingThread.started[1].args[2] == "legacy"


def test_websocket_protocol_preview_reaches_both_threads(monkeypatch):
    _RecordingThread.started = []
    monkeypatch.setattr(disney.threading, "Thread", _RecordingThread)
    config = {"websocket": {"enabled": True, "api_key": "real-key", "protocol": "preview"}}
    disney.start_live_updaters(config, ["park"], 300, [])
    assert _RecordingThread.started[0].kwargs == {"use_websocket": True, "ws_protocol": "preview"}
    assert _RecordingThread.started[1].args[2] == "preview"


def test_emulated_flag_switches_the_driver_before_the_matrix_is_built_from_config_and_flags(monkeypatch):
    calls = []

    class _Built(Exception):
        pass

    def build_matrix(options):
        calls.append(("matrix", options))
        raise _Built  # stop main() before its endless loop

    monkeypatch.setattr(sys, "argv", ["disney.py", "--emulated"])
    monkeypatch.setattr(disney, "load_config", lambda: {"matrix": {"led_rows": 64}, "pi_model": "pi4"})
    picked = []
    monkeypatch.setattr(
        disney,
        "model_defaults",
        lambda choice: (
            picked.append(choice)
            or ("pi4", {"led_rows": 32, "led_cols": 64, "led_slowdown_gpio": 4}, "picked in config.json")
        ),
    )
    monkeypatch.setattr(disney.driver, "DriverMode", disney_driver_modes(), raising=False)
    monkeypatch.setattr(disney.driver, "set_mode", lambda mode: calls.append(("set_mode", mode)), raising=False)
    monkeypatch.setattr(disney.driver, "is_emulated", lambda: True, raising=False)
    monkeypatch.setattr(disney.driver, "hardware_load_failed", False, raising=False)
    monkeypatch.setattr(disney.driver, "RGBMatrix", build_matrix)
    monkeypatch.setattr(
        disney,
        "led_matrix_options",
        lambda args: f"rows={args.led_rows} cols={args.led_cols} slowdown={args.led_slowdown_gpio}",
    )
    with pytest.raises(_Built):
        disney.main()
    # slowdown and cols from the Pi model's defaults, rows from config over them
    assert calls == [("set_mode", "SOFTWARE_EMULATION"), ("matrix", "rows=64 cols=64 slowdown=4")]
    assert picked == ["pi4"]


@pytest.mark.parametrize(
    "shows, expected",
    [
        ([], []),  # every show is the default five-minute show, so none is meant to have its own music
        ([{"name": "Happily Ever After", "version": "v2"}], [["happily-ever-after", "fireworks"]]),
        ([{"name": "Happily Ever After", "version": "v1", "enabled": False}], []),
        ([{"name": "Disney's Not-So-Spooky Spectacular", "version": "v2"}], []),  # no score, so no music of its own
    ],
)
def test_main_watches_the_full_scored_shows_for_the_sound_badges(monkeypatch, shows, expected):
    class _Watched(Exception):
        pass

    watched = []

    def watch(settings, shows):
        watched.append((settings, shows))
        raise _Watched  # stop main() before the matrix and its endless loop

    monkeypatch.setattr(sys, "argv", ["disney.py"])
    monkeypatch.setattr(disney, "load_config", lambda: {"sound": {"device": "plughw:1,0"}, "shows": shows})
    monkeypatch.setattr(disney, "model_defaults", lambda choice: ("pi4", {"led_rows": 32, "led_cols": 64}, "detected"))
    monkeypatch.setattr(disney, "watch_sound", watch)
    with pytest.raises(_Watched):
        disney.main()
    settings, shows = watched[0]
    assert settings == disney.SoundSettings(True, "plughw:1,0")
    assert shows == expected


def disney_driver_modes():
    return type("DriverMode", (), {"SOFTWARE_EMULATION": "SOFTWARE_EMULATION", "HARDWARE": "HARDWARE"})


# ---- Wi-Fi setup ----


def test_no_setup_hotspot_carries_straight_on(monkeypatch, screens):
    monkeypatch.setattr(disney, "hotspot_name", lambda: None)
    assert disney.show_wifi_setup_while_needed(FakeMatrix()) is False
    assert screens == []


def test_the_setup_screen_takes_turns_with_the_settings_address_until_the_board_joins_a_network(monkeypatch, screens):
    # the first check, then WIFI_SETUP_PAGE_CHECKS (2) per page
    states = iter(["Disneypi-setup"] * 5 + [None])
    monkeypatch.setattr(disney, "hotspot_name", lambda: next(states))
    drawn = []
    monkeypatch.setattr(disney, "render_wifi_setup", lambda canvas, name: drawn.append(name))
    monkeypatch.setattr(disney, "render_settings_address", lambda canvas: drawn.append("settings"))
    assert disney.show_wifi_setup_while_needed(FakeMatrix()) is True
    assert drawn == ["Disneypi-setup", "settings", "Disneypi-setup"], "each page drawn once, not on every check"
    assert screens == [{"hold": disney.WIFI_SETUP_CHECK_S, "transition": "wipe", "animating": False}] * 3


def test_a_renamed_hotspot_redraws_the_screen_from_its_first_page(monkeypatch, screens):
    states = iter(["OldPi-setup", "OldPi-setup", "OldPi-setup", "NewPi-setup", None])
    monkeypatch.setattr(disney, "hotspot_name", lambda: next(states))
    drawn = []
    monkeypatch.setattr(disney, "render_wifi_setup", lambda canvas, name: drawn.append(name))
    monkeypatch.setattr(disney, "render_settings_address", lambda canvas: drawn.append("settings"))
    disney.show_wifi_setup_while_needed(FakeMatrix())
    assert drawn == ["OldPi-setup", "settings", "NewPi-setup"]


def test_main_shows_the_setup_screen_before_it_needs_the_network(monkeypatch):
    class _Fetched(Exception):
        pass

    calls = []
    monkeypatch.setattr(sys, "argv", ["disney.py", "--emulated"])
    monkeypatch.setattr(disney, "load_config", lambda: {})
    monkeypatch.setattr(disney, "model_defaults", lambda choice: ("pi4", {"led_rows": 32, "led_cols": 64}, "detected"))
    monkeypatch.setattr(disney.driver, "DriverMode", disney_driver_modes(), raising=False)
    monkeypatch.setattr(disney.driver, "set_mode", lambda mode: None, raising=False)
    monkeypatch.setattr(disney.driver, "is_emulated", lambda: True, raising=False)
    monkeypatch.setattr(disney.driver, "hardware_load_failed", False, raising=False)
    monkeypatch.setattr(disney.driver, "RGBMatrix", lambda options: FakeMatrix())
    monkeypatch.setattr(disney, "led_matrix_options", lambda args: None)
    monkeypatch.setattr(disney, "initialize_fonts", lambda height: None)
    monkeypatch.setattr(disney, "show_wifi_setup_while_needed", lambda matrix: calls.append("wifi setup"))

    def fetch(names):
        calls.append("fetch parks")
        raise _Fetched

    monkeypatch.setattr(disney, "resolve_parks_from_config", fetch)
    with pytest.raises(_Fetched):
        disney.main()
    assert calls == ["wifi setup", "fetch parks"]


# ---- force_show ----


def test_force_show_matches_a_known_show_loosely(monkeypatch):
    monkeypatch.setattr(disney.debug, "warning", lambda message: None)
    try:
        disney.set_forced_show("happily ever after")
        assert disney.forced_show == ("Happily Ever After", None)
        disney.set_forced_show("Disney’s Not-So-Spooky Spectacular")  # curly apostrophe, as typed on a phone
        assert disney.forced_show == ("Disney's Not-So-Spooky Spectacular", "halloween"), "the party's theme too"
        disney.set_forced_show("minnie’s wonderful christmastime fireworks")
        assert disney.forced_show == ("Minnie's Wonderful Christmastime Fireworks", "christmas")
    finally:
        disney.set_forced_show(None)


def test_force_show_ignores_names_that_are_not_shows(monkeypatch):
    warnings = []
    monkeypatch.setattr(disney.debug, "warning", warnings.append)
    disney.set_forced_show("Happily Ever Afterr")
    assert disney.forced_show is None
    assert len(warnings) == 1 and "Happily Ever After" in warnings[0], "the warning lists the valid choices"
    disney.set_forced_show("")
    assert disney.forced_show is None and len(warnings) == 1, "unset is silent"
    assert disney.play_forced_show(FakeMatrix()) is False, "nothing plays when it's unset"


def test_force_show_plays_the_whole_synced_show_with_its_music_now(monkeypatch):
    events = []

    class Recorder:
        def __init__(self, names, settings, now):
            events.append(("sound", names[0], now))

        def __enter__(self):
            events.append("start")

        def __exit__(self, *exc):
            events.append("stop")

    monkeypatch.setattr(disney, "playing", Recorder)
    monkeypatch.setattr(disney, "render_castle_fireworks", lambda *a, **k: events.append("random fireworks"))
    monkeypatch.setattr(disney, "render_music_show", lambda matrix, score: events.append(("synced", score.name)))
    monkeypatch.setattr(disney.debug, "warning", lambda message: None)
    monkeypatch.setattr(disney, "show_settings_by_clip", {"happily-ever-after": disney.ShowSettings(True, "v1")})
    now = datetime(2026, 10, 13, 18, 0, tzinfo=UTC)  # nowhere near showtime
    disney.set_forced_show("Happily Ever After")
    try:
        assert disney.play_forced_show(FakeMatrix(), now=now) is True
    finally:
        disney.set_forced_show(None)
    assert events == [("sound", "happily-ever-after", now), "start", ("synced", "happily-ever-after"), "stop"]


def test_a_forced_show_without_a_score_plays_its_themed_fireworks_in_full(fireworks_played, monkeypatch):
    monkeypatch.setattr(disney.debug, "warning", lambda message: None)
    disney.set_forced_show("Disney's Not-So-Spooky Spectacular")
    try:
        assert disney.play_forced_show(FakeMatrix(), now=SPOOKY_START) is True
    finally:
        disney.set_forced_show(None)
    assert fireworks_played == [(disney.FIREWORKS_SHOW_S, False, "halloween")]


# ---- Ride-down alerts ----


def _ride_news(monkeypatch, *batches):
    """Each check for news gets the next batch of ride names."""
    waiting = [[({"name": name, "waitTime": 65}, "Magic Kingdom") for name in names] for names in batches]
    monkeypatch.setattr(disney, "rides_down", lambda parks: waiting.pop(0) if waiting else [])
    monkeypatch.setattr(
        disney, "FULL_SCREENS", {"test": (lambda ride, park: lambda canvas, t: (ride["name"], park), 11)}
    )
    monkeypatch.setattr(disney, "draw_attraction_frame", lambda canvas, ride, t, expected: ride["name"])
    monkeypatch.setattr(disney, "ride_alerts", frozenset({"test", "train"}))  # the fake screen and the fake strip
    return waiting


def _park(*names):
    return {"name": "MK", "attractions": [{"name": n, "waitTime": 10, "status": "OPERATING"} for n in names]}


class FakeMonorail:
    """Runs for two ride screens."""

    made = []

    def __init__(self, news, width, height):
        self.names, self.left = [ride["name"] for ride, _ in news], 2
        FakeMonorail.made.append(self)

    @property
    def running(self):
        return self.left > 0

    def above(self, screen):
        def draw(canvas, t):
            self.left -= 1
            return "under the train", screen(canvas, t)

        return draw


@pytest.fixture
def monorail(monkeypatch):
    FakeMonorail.made = []
    monkeypatch.setattr(disney, "STRIPS", {"train": FakeMonorail})
    monkeypatch.setattr(disney.random, "choice", lambda names: names[0])
    monkeypatch.setattr(disney.random, "random", lambda: 1.0)
    return FakeMonorail.made


def test_one_ride_down_gets_a_full_screen_before_the_next_ride(monkeypatch, screens, monorail):
    _ride_news(monkeypatch, ["Space Mountain"], ["Big Thunder"])
    checks = []
    monkeypatch.setattr(disney, "play_fireworks_show_if_due", lambda matrix, parks: checks.append(len(screens)))
    disney.loop_through_attractions(FakeMatrix(), _park("Haunted Mansion"))
    assert [s["animating"] for s in screens] == [
        ("Space Mountain", "Magic Kingdom"),
        ("Big Thunder", "Magic Kingdom"),
        "Haunted Mansion",
    ]
    assert screens[0]["hold"] == 11 and monorail == []
    assert checks == [0, 1, 2], "a fireworks show can still cut in between two announcements"


def test_several_at_once_share_a_monorail_under_the_ride_screens(monkeypatch, screens, monorail):
    waiting = _ride_news(monkeypatch, ["Space Mountain", "Big Thunder"], ["Test Track"])
    disney.set_forced_surprise("genie")
    try:
        disney.loop_through_attractions(FakeMatrix(), _park("A", "B", "C"))
    finally:
        disney.set_forced_surprise(None)
    assert [train.names for train in monorail] == [["Space Mountain", "Big Thunder"]]
    assert [s["animating"] for s in screens] == [
        ("under the train", "A"),
        ("under the train", "B"),
        ("Test Track", "Magic Kingdom"),
        "C",
    ], "later news waits for the train"
    assert [s["transition"] for s in screens] == ["wipe", "wipe", "wipe", "genie"], "no visitors on the track"
    assert waiting == []


def test_a_train_still_passing_after_the_last_ride_finishes_over_the_first(monkeypatch, screens, monorail):
    _ride_news(monkeypatch, ["Space Mountain", "Big Thunder"])
    disney.loop_through_attractions(FakeMatrix(), _park("A"))
    assert [s["animating"][1] for s in screens] == ["A", "A"]


def test_a_train_in_a_park_with_no_rides_to_show_still_passes(monkeypatch, screens, monorail):
    _ride_news(monkeypatch, ["Space Mountain", "Big Thunder"])
    park = _park("A")
    park["attractions"][0]["status"] = "CLOSED"
    disney.loop_through_attractions(FakeMatrix(), park)
    assert [s["animating"] for s in screens] == [("under the train", False)] * 2


def test_every_full_screen_can_be_picked(monkeypatch, screens):
    picked = []
    monkeypatch.setattr(disney.random, "choice", lambda names: picked.append(names) or names[0])
    _ride_news(monkeypatch, ["Space Mountain"])
    disney.announce_rides_down(FakeMatrix(), [])
    assert picked == [["test"], ["test"]]  # from every screen on, then the full screen for each ride
    from display.ride_down import FULL_SCREENS, STRIPS

    assert set(FULL_SCREENS) == {"lights_out", "news_desk", "station_board", "extra_edition"}
    assert set(STRIPS) == {"monorail", "news_crawl"}


def test_with_no_strip_on_each_ride_down_gets_its_own_full_screen(monkeypatch, screens, monorail):
    waiting = _ride_news(monkeypatch, ["Space Mountain", "Big Thunder"])
    monkeypatch.setattr(disney, "STRIPS", {"off": None})
    assert disney.announce_rides_down(FakeMatrix(), []) is None
    assert len(screens) == 2 and waiting == []


def test_one_ride_down_can_get_a_strip_as_well_as_a_full_screen(monkeypatch, screens, monorail):
    offered = []
    monkeypatch.setattr(disney.random, "choice", lambda names: offered.append(names) or "train")
    _ride_news(monkeypatch, ["Space Mountain"])
    assert disney.announce_rides_down(FakeMatrix(), []).names == ["Space Mountain"]
    assert offered == [["test", "train"]] and screens == []


def test_with_no_full_screen_on_one_ride_down_gets_a_strip(monkeypatch, screens, monorail):
    _ride_news(monkeypatch, ["Space Mountain"])
    monkeypatch.setattr(disney, "FULL_SCREENS", {"off": None})
    assert disney.announce_rides_down(FakeMatrix(), []) is not None
    assert screens == []


def test_the_screens_config_can_name_are_the_ones_there_are():
    from display.ride_down import FULL_SCREENS, STRIPS
    from utils.config import RIDE_DOWN_FULL_SCREENS, RIDE_DOWN_STRIPS

    assert list(RIDE_DOWN_FULL_SCREENS) == list(FULL_SCREENS) and list(RIDE_DOWN_STRIPS) == list(STRIPS)


def test_ride_down_alerts_can_be_turned_off(monkeypatch, screens):
    waiting = _ride_news(monkeypatch, ["Space Mountain"])
    monkeypatch.setattr(disney, "ride_alerts", False)
    assert disney.announce_rides_down(FakeMatrix(), []) is None
    assert screens == [] and len(waiting) == 1

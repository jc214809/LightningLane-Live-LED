from datetime import UTC, datetime, timedelta

import pytest

from updater.data_updater import merge_live_data
from updater.ride_news import NEWS_MAX_AGE, RIDE_COOLDOWN, next_ride_down, rides_down
from updater.ws_legacy import _apply_live_update
from updater.ws_preview import _PreviewFeed

NOW = datetime.now(UTC)


def stamp(when=NOW):
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def parks_with(status="OPERATING", wait=65, operating=True, **ride):
    return [
        {
            "id": "mk",
            "name": "Magic Kingdom",
            "operating": operating,
            "attractions": [
                {"id": "space", "name": "Space Mountain", "status": status, "waitTime": wait, "down_since": "", **ride}
            ],
        }
    ]


def goes(parks, status, when=NOW, wait=None):
    update = {"id": "space", "status": status, "lastUpdatedTs": stamp(when)}
    if wait is not None:
        update["waitTime"] = wait
    merge_live_data(parks[0]["attractions"], [update])


@pytest.fixture(autouse=True)
def park_stays_as_it_is(monkeypatch):
    for module in ("ws_legacy", "ws_preview"):
        monkeypatch.setattr(f"updater.{module}.update_parks_operating_status", lambda parks, **kwargs: parks)


def test_a_rest_update_to_down_is_announced_once_with_the_last_wait():
    parks = parks_with()
    goes(parks, "DOWN")
    ride, park_name = next_ride_down(parks, NOW)
    assert (ride["name"], ride["waitTime"], park_name) == ("Space Mountain", 65, "Magic Kingdom")
    assert parks[0]["attractions"][0]["waitTime"].startswith("Down"), "the ride itself keeps its Down wait"
    goes(parks, "DOWN", NOW + timedelta(minutes=1))
    assert next_ride_down(parks, NOW) is None


def test_the_legacy_websocket_announces_it_and_the_next_rest_poll_doesnt_repeat_it():
    parks = parks_with()
    _apply_live_update(
        {"event": "livedata", "entityId": "space", "entityType": "ATTRACTION", "data": {"status": "DOWN"}}, parks
    )
    goes(parks, "DOWN", NOW + timedelta(minutes=1))
    assert next_ride_down(parks, NOW)[0]["waitTime"] == 65
    assert next_ride_down(parks, NOW) is None


def test_the_preview_websocket_announces_it():
    parks = parks_with()
    _PreviewFeed(parks).handle(
        {
            "type": "update",
            "data": {
                "id": "space",
                "parkId": "mk",
                "entityType": "ATTRACTION",
                "status": "DOWN",
                "lastUpdated": stamp(),
            },
        }
    )
    assert next_ride_down(parks, NOW)[0]["waitTime"] == 65


@pytest.mark.parametrize(
    "status, wait",
    [
        ("", ""),  # the board just started
        ("CLOSED", 65),  # opening late
        ("REFURBISHMENT", 65),
        ("OPERATING", None),  # nothing with no posted wait is ever on the board
        ("OPERATING", ""),
    ],
)
def test_only_a_running_ride_with_a_posted_wait_counts(status, wait):
    parks = parks_with(status, wait)
    goes(parks, "DOWN")
    assert next_ride_down(parks, NOW) is None


@pytest.mark.parametrize("wait", [0, "Groups 5-10"])
def test_a_walk_on_and_a_boarding_group_are_posted_waits(wait):
    parks = parks_with(wait=wait)
    goes(parks, "DOWN")
    assert next_ride_down(parks, NOW)[0]["waitTime"] == wait


def test_a_ride_back_up_before_its_turn_isnt_announced():
    parks = parks_with()
    goes(parks, "DOWN")
    goes(parks, "OPERATING", NOW + timedelta(minutes=1), wait=20)
    assert next_ride_down(parks, NOW) is None


def test_a_closed_park_and_a_ride_no_longer_listed_arent_announced():
    parks = parks_with(operating=False)
    goes(parks, "DOWN")
    assert next_ride_down(parks, NOW) is None
    parks = parks_with()
    goes(parks, "DOWN")
    parks[0]["attractions"] = []
    assert next_ride_down(parks, NOW) is None


@pytest.mark.parametrize("past_the_limit, told", [(-1, True), (1, False)])
def test_old_news_is_dropped(past_the_limit, told):
    parks = parks_with()
    goes(parks, "DOWN", NOW - NEWS_MAX_AGE - timedelta(minutes=past_the_limit))
    assert (next_ride_down(parks, NOW) is not None) is told


def test_a_ride_that_flickers_is_announced_again_only_after_the_cooldown():
    parks = parks_with()
    goes(parks, "DOWN")
    assert next_ride_down(parks, NOW)
    for minutes, told in ((5, False), (RIDE_COOLDOWN.total_seconds() / 60 + 1, True)):
        later = NOW + timedelta(minutes=minutes)
        goes(parks, "OPERATING", later, wait=30)
        goes(parks, "DOWN", later)
        assert (next_ride_down(parks, later) is not None) is told


def test_rides_are_announced_in_the_order_they_went_down():
    parks = parks_with()
    parks[0]["attractions"].append({"id": "big", "name": "Big Thunder", "status": "OPERATING", "waitTime": 40})
    merge_live_data(parks[0]["attractions"], [{"id": "big", "status": "DOWN", "lastUpdatedTs": stamp()}])
    goes(parks, "DOWN")
    assert [next_ride_down(parks, NOW)[0]["name"] for _ in range(2)] == ["Big Thunder", "Space Mountain"]


def test_rides_down_gives_every_one_waiting_and_empties_the_queue():
    parks = parks_with()
    parks[0]["attractions"].append({"id": "big", "name": "Big Thunder", "status": "OPERATING", "waitTime": 40})
    merge_live_data(parks[0]["attractions"], [{"id": "big", "status": "DOWN", "lastUpdatedTs": stamp()}])
    goes(parks, "DOWN")
    assert [ride["name"] for ride, _ in rides_down(parks, NOW)] == ["Big Thunder", "Space Mountain"]
    assert rides_down(parks, NOW) == []

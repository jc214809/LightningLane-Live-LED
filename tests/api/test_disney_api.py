# tests/api/test_disney_api.py
from datetime import UTC, datetime, timedelta

import pytest
import requests

from api import disney_api
from api.disney_api import (
    DISNEY_WORLD_DESTINATION_ID,
    build_live_updates,
    clean_park_name,
    determine_llmp_price,
    fetch_list_of_disney_world_parks,
    fetch_park_live_data,
    fetch_park_schedule,
    fetch_parks_and_attractions,
    get_attraction_name,
    get_down_time,
    handle_park_schedule_update,
    parse_forecast,
    parse_queue_wait,
    parse_showtimes,
    refresh_park_attractions,
    resolve_destination_id,
    resolve_parks_from_config,
)


###########
# Helpers
###########
class DummyResponse:
    def __init__(self, json_data, status_code=200):
        self._json = json_data
        self.status_code = status_code

    def json(self):
        return self._json

    def raise_for_status(self):
        if self.status_code != 200:
            raise requests.RequestException(f"HTTP {self.status_code}")


# A dummy park list for tests.
DUMMY_PARKS = [
    {
        "id": "park1",
        "name": "Fantasy Land",
        "attractions": [{"id": "1", "waitTime": 10, "status": "OPERATING", "down_since": "", "lastUpdatedTs": "old"}],
    }
]

###########
# Tests for resolve_destination_id
###########


def test_resolve_destination_id_passthrough_uuid(monkeypatch):
    # A valid UUID should be returned as-is without any HTTP call.
    called = []
    monkeypatch.setattr(requests, "get", lambda url, **kw: called.append(url) or None)
    result = resolve_destination_id(DISNEY_WORLD_DESTINATION_ID)
    assert result == DISNEY_WORLD_DESTINATION_ID
    assert called == []


def test_resolve_destination_id_by_name(monkeypatch):
    fake_destinations = {
        "destinations": [
            {"id": "abc-123", "name": "Cedar Point"},
            {"id": DISNEY_WORLD_DESTINATION_ID, "name": "Walt Disney World Resort"},
        ]
    }
    monkeypatch.setattr(requests, "get", lambda url, **kw: DummyResponse(fake_destinations, 200))
    assert resolve_destination_id("Cedar Point") == "abc-123"
    assert resolve_destination_id("walt disney world resort") == DISNEY_WORLD_DESTINATION_ID


def test_resolve_destination_id_not_found(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda url, **kw: DummyResponse({"destinations": []}, 200))
    assert resolve_destination_id("Nonexistent Park") is None


def test_resolve_destination_id_request_error(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda url, **kw: (_ for _ in ()).throw(requests.RequestException("err")))
    assert resolve_destination_id("Cedar Point") is None


def test_resolve_destination_id_passes_timeout(monkeypatch):
    """Regression test: every request to the ThemeParks Wiki API must pass a
    timeout, so a slow/unreachable API fails fast instead of hanging the
    caller -- resolve_parks_from_config runs synchronously on bullpen's
    render/update thread when used as a plugin."""
    calls = []
    monkeypatch.setattr(
        requests,
        "get",
        lambda url, **kw: calls.append(kw) or DummyResponse({"destinations": []}, 200),
    )
    resolve_destination_id("Cedar Point")
    assert calls and calls[0].get("timeout") == disney_api.REQUEST_TIMEOUT_SECONDS


###########
# Tests for resolve_parks_from_config
###########

FAKE_DESTINATIONS = {
    "destinations": [
        {
            "id": DISNEY_WORLD_DESTINATION_ID,
            "name": "Walt Disney World® Resort",
            "parks": [
                {"id": "mk-id", "name": "Magic Kingdom Park"},
                {"id": "ep-id", "name": "EPCOT"},
            ],
        },
        {
            "id": "cedar-dest-id",
            "name": "Cedar Point",
            "parks": [
                {"id": "cp-id", "name": "Cedar Point"},
                {"id": "cps-id", "name": "Cedar Point Shores"},
            ],
        },
    ]
}

FAKE_WDW_SCHEDULE = {
    "parks": [
        {"id": "mk-id", "name": "Magic Kingdom Park", "schedule": []},
        {"id": "ep-id", "name": "EPCOT", "schedule": []},
    ]
}

FAKE_CEDAR_SCHEDULE = {
    "parks": [
        {"id": "cp-id", "name": "Cedar Point", "schedule": []},
        {"id": "cps-id", "name": "Cedar Point Shores", "schedule": []},
    ]
}


def _make_fake_get(monkeypatch):
    def fake_get(url, **kwargs):
        if url.endswith("/destinations"):
            return DummyResponse(FAKE_DESTINATIONS, 200)
        elif DISNEY_WORLD_DESTINATION_ID in url and "schedule" in url:
            return DummyResponse(FAKE_WDW_SCHEDULE, 200)
        elif "cedar-dest-id" in url and "schedule" in url:
            return DummyResponse(FAKE_CEDAR_SCHEDULE, 200)
        else:
            return DummyResponse({"location": None}, 200)

    return fake_get


def test_resolve_parks_from_config_by_raw_name(monkeypatch):
    monkeypatch.setattr(requests, "get", _make_fake_get(monkeypatch))
    result = resolve_parks_from_config(["Cedar Point"])
    assert len(result) == 1
    assert result[0]["id"] == "cp-id"


def test_resolve_parks_from_config_by_cleaned_disney_name(monkeypatch):
    monkeypatch.setattr(requests, "get", _make_fake_get(monkeypatch))
    result = resolve_parks_from_config(["Magic Kingdom"])
    assert len(result) == 1
    assert result[0]["id"] == "mk-id"


def test_resolve_parks_from_config_cross_destination(monkeypatch):
    monkeypatch.setattr(requests, "get", _make_fake_get(monkeypatch))
    result = resolve_parks_from_config(["EPCOT", "Cedar Point"])
    ids = {p["id"] for p in result}
    assert ids == {"ep-id", "cp-id"}


def test_resolve_parks_from_config_empty_defaults_to_wdw(monkeypatch):
    monkeypatch.setattr(requests, "get", _make_fake_get(monkeypatch))
    result = resolve_parks_from_config([])
    ids = {p["id"] for p in result}
    assert "mk-id" in ids and "ep-id" in ids


def test_resolve_parks_from_config_no_match(monkeypatch):
    monkeypatch.setattr(requests, "get", _make_fake_get(monkeypatch))
    result = resolve_parks_from_config(["Nonexistent Park"])
    assert result == []


def test_resolve_parks_from_config_request_error(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda url, **kw: (_ for _ in ()).throw(requests.RequestException("err")))
    result = resolve_parks_from_config(["Cedar Point"])
    assert result == []


def test_resolve_parks_from_config_preserves_config_order(monkeypatch):
    monkeypatch.setattr(requests, "get", _make_fake_get(monkeypatch))
    result = resolve_parks_from_config(["Cedar Point", "EPCOT"])
    assert [p["id"] for p in result] == ["cp-id", "ep-id"]

    result2 = resolve_parks_from_config(["EPCOT", "Cedar Point"])
    assert [p["id"] for p in result2] == ["ep-id", "cp-id"]

    # An API name that differs from the cleaned one ("Magic Kingdom") keeps its place too.
    result3 = resolve_parks_from_config(["magic kingdom park", "EPCOT", "Cedar Point"])
    assert [p["id"] for p in result3] == ["mk-id", "ep-id", "cp-id"]


###########
# Tests for HTTP Functions
###########


def test_get_park_entity_info_success(monkeypatch):
    from api.disney_api import get_park_entity_info

    dummy_location = {"latitude": 28.3759, "longitude": -81.5494}
    monkeypatch.setattr(
        requests,
        "get",
        lambda url, **kwargs: DummyResponse({"location": dummy_location, "timezone": "America/New_York"}, 200),
    )
    location, tz = get_park_entity_info("dummy-park-id")
    assert location == dummy_location
    assert tz == "America/New_York"


def test_get_park_entity_info_exception(monkeypatch):
    from api.disney_api import get_park_entity_info

    monkeypatch.setattr(
        requests, "get", lambda url, **kwargs: (_ for _ in ()).throw(requests.RequestException("error"))
    )
    location, tz = get_park_entity_info("dummy-park-id")
    assert location == []
    assert tz is None


def test_fetch_park_schedule_success(monkeypatch):
    today = datetime.now()
    today_str = today.strftime("%Y-%m-%d")
    yesterday_str = (today - timedelta(days=1)).strftime("%Y-%m-%d")
    fake_schedule = [
        {"date": today_str, "type": "OPERATING", "openingTime": "09:00", "closingTime": "22:00"},
        {"date": yesterday_str, "type": "OPERATING", "openingTime": "09:00", "closingTime": "22:00"},
        {"date": "2000-01-01", "type": "OPERATING", "openingTime": "09:00", "closingTime": "22:00"},
    ]
    monkeypatch.setattr(requests, "get", lambda url, **kwargs: DummyResponse({"schedule": fake_schedule}, 200))
    result = fetch_park_schedule("dummy-park-id")
    for event in result:
        assert event["date"] in (today_str, yesterday_str)


def test_fetch_park_schedule_exception(monkeypatch):
    monkeypatch.setattr(
        requests, "get", lambda url, **kwargs: (_ for _ in ()).throw(requests.RequestException("error"))
    )
    result = fetch_park_schedule("dummy-park-id")
    assert result == []


def test_fetch_list_of_disney_world_parks_success(monkeypatch):
    today = datetime.now()
    today_str = today.strftime("%Y-%m-%d")
    fake_world_schedule = {
        "parks": [
            {
                "id": "dummy-id",
                "name": "Magic Kingdom",
                "schedule": [{"date": today_str, "type": "OPERATING", "openingTime": "09:00", "closingTime": "22:00"}],
            },
            {
                "id": "dummy-id-2",
                "name": "Water Park Fun",
                "schedule": [{"date": today_str, "type": "OPERATING", "openingTime": "10:00", "closingTime": "20:00"}],
            },
        ]
    }

    # For Disney World schedule URL, return parks data; otherwise, return location.
    def fake_get(url, **kwargs):
        if "e957da41-3552-4cf6-b636-5babc5cbc4e5" in url:
            return DummyResponse(fake_world_schedule, 200)
        else:
            return DummyResponse({"location": {"latitude": 28.3759, "longitude": -81.5494}}, 200)

    monkeypatch.setattr(requests, "get", fake_get)
    result = fetch_list_of_disney_world_parks()
    # Water parks should be filtered out. Only "Magic Kingdom" remains.
    assert len(result) == 1
    park = result[0]
    assert park["name"] == "Magic Kingdom"
    assert park["location"] == {"latitude": 28.3759, "longitude": -81.5494}


def test_fetch_list_of_disney_world_parks_exception(monkeypatch):
    monkeypatch.setattr(
        requests, "get", lambda url, **kwargs: (_ for _ in ()).throw(requests.RequestException("error"))
    )
    result = fetch_list_of_disney_world_parks()
    assert result == []


def test_fetch_parks_and_attractions_success(monkeypatch):
    today = datetime.now()
    today_str = today.strftime("%Y-%m-%d")
    fake_parks_list = [
        {
            "id": "dummy-id",
            "name": "Magic Kingdom",
            "schedule": [{"date": today_str, "type": "OPERATING", "openingTime": "09:00", "closingTime": "22:00"}],
            "weather": [],
            "location": {"latitude": 28.3759, "longitude": -81.5494},
        }
    ]

    def fake_get(url, **kwargs):
        if "children" in url:
            return DummyResponse(
                {"children": [{"id": "attr-1", "name": "Space Mountain", "entityType": "ATTRACTION"}]}, 200
            )
        elif "schedule" in url:
            return DummyResponse({"schedule": []}, 200)
        else:
            return DummyResponse({"location": {"latitude": 28.3759, "longitude": -81.5494}}, 200)

    monkeypatch.setattr(requests, "get", fake_get)
    # To avoid real weather calls, patch fetch_weather_data.
    monkeypatch.setattr(disney_api, "fetch_weather_data", lambda lat, lon: {"temp": "dummy"})
    result = fetch_parks_and_attractions(fake_parks_list)
    assert len(result) == 1
    park = result[0]
    assert "attractions" in park
    assert len(park["attractions"]) == 1
    assert get_attraction_name({"name": "Space Mountain\u2122"}) == "Space Mountain"


def test_fetch_parks_and_attractions_carries_timezone_through(monkeypatch):
    today_str = datetime.now().strftime("%Y-%m-%d")
    fake_parks_list = [
        {
            "id": "dummy-id",
            "name": "Magic Kingdom",
            "schedule": [{"date": today_str, "type": "OPERATING", "openingTime": "09:00", "closingTime": "22:00"}],
            "weather": [],
            "location": {"latitude": 28.3759, "longitude": -81.5494},
            "timezone": "America/New_York",
        }
    ]

    def fake_get(url, **kwargs):
        if "children" in url:
            return DummyResponse({"children": []}, 200)
        return DummyResponse({}, 200)

    monkeypatch.setattr(requests, "get", fake_get)
    monkeypatch.setattr(disney_api, "fetch_weather_data", lambda lat, lon: {})
    result = fetch_parks_and_attractions(fake_parks_list)
    assert result[0]["timezone"] == "America/New_York"


def test_fetch_parks_and_attractions_includes_shows(monkeypatch):
    today_str = datetime.now().strftime("%Y-%m-%d")
    fake_parks_list = [
        {
            "id": "dummy-id",
            "name": "Animal Kingdom",
            "schedule": [{"date": today_str, "type": "OPERATING", "openingTime": "09:00", "closingTime": "22:00"}],
            "weather": [],
            "location": {"latitude": 28.3600, "longitude": -81.5900},
        }
    ]

    def fake_get(url, **kwargs):
        if "children" in url:
            return DummyResponse(
                {
                    "children": [
                        {"id": "show-1", "name": "Bluey's Wild World at Conservation Station", "entityType": "SHOW"},
                        {"id": "other-1", "name": "Flame Tree BBQ", "entityType": "RESTAURANT"},
                    ]
                },
                200,
            )
        return DummyResponse({}, 200)

    monkeypatch.setattr(requests, "get", fake_get)
    monkeypatch.setattr(disney_api, "fetch_weather_data", lambda lat, lon: {})
    result = fetch_parks_and_attractions(fake_parks_list)
    attractions = result[0]["attractions"]
    ids = [a["id"] for a in attractions]
    assert "show-1" in ids
    assert "other-1" not in ids


def test_fetch_parks_and_attractions_includes_destination_id(monkeypatch):
    today_str = datetime.now().strftime("%Y-%m-%d")
    fake_parks_list = [
        {
            "id": "dummy-id",
            "name": "Magic Kingdom",
            "destination_id": "dest-abc",
            "schedule": [{"date": today_str, "type": "OPERATING", "openingTime": "09:00", "closingTime": "22:00"}],
            "weather": [],
            "location": {"latitude": 28.3759, "longitude": -81.5494},
        }
    ]

    def fake_get(url, **kwargs):
        if "children" in url:
            return DummyResponse(
                {"children": [{"id": "attr-1", "name": "Space Mountain", "entityType": "ATTRACTION"}]}, 200
            )
        return DummyResponse({}, 200)

    monkeypatch.setattr(requests, "get", fake_get)
    monkeypatch.setattr(disney_api, "fetch_weather_data", lambda lat, lon: {})
    result = fetch_parks_and_attractions(fake_parks_list)
    assert len(result) == 1
    assert result[0]["destination_id"] == "dest-abc"


def test_fetch_parks_and_attractions_exception(monkeypatch):
    fake_parks_list = [
        {
            "id": "dummy-id",
            "name": "Magic Kingdom",
            "schedule": [{"date": "2025-01-01", "type": "OPERATING", "openingTime": "09:00", "closingTime": "22:00"}],
            "weather": [],
            "location": {"latitude": 28.3759, "longitude": -81.5494},
        }
    ]

    def fake_get(url, **kwargs):
        raise requests.RequestException("error")

    monkeypatch.setattr(requests, "get", fake_get)
    result = fetch_parks_and_attractions(fake_parks_list)
    # In case of error, the park is skipped, so expect an empty list.
    assert result == []


###########
# Tests for utility functions in disney_api
###########
def test_get_attraction_name():
    # Test that unwanted characters/substrings are removed.
    item = {"name": "Ride™ – An Original at Mickey's Not-So-Scary Halloween Party"}
    clean_name = get_attraction_name(item)
    # Expect trademark symbol removed, "–" replaced with "-", and the trailing text removed.
    assert "™" not in clean_name
    assert "–" not in clean_name
    assert "Halloween" not in clean_name


def test_clean_park_name():
    assert clean_park_name("Disney's Animal Kingdom Theme Park") == "Animal Kingdom"
    assert clean_park_name("Magic Kingdom Park") == "Magic Kingdom"
    assert clean_park_name("Disney's Hollywood Studios") == "Hollywood Studios"
    assert clean_park_name("EPCOT") == "EPCOT"


def test_determine_llmp_price():
    operating_event = {
        "purchases": [
            {"name": "Lightning Lane Multi Pass", "price": {"formatted": "$20"}},
            {"name": "Other", "price": {"formatted": "$10"}},
        ]
    }
    assert determine_llmp_price(operating_event) == "$20"
    operating_event = {"purchases": []}
    assert determine_llmp_price(operating_event) == ""


def test_get_down_time_valid():
    # Test get_down_time by computing a known difference.
    # Create a timestamp 30 minutes ago.
    past = datetime.now(UTC) - timedelta(minutes=30)
    past_iso = past.strftime("%Y-%m-%dT%H:%M:%SZ")
    minutes = get_down_time(past_iso)
    # Allow a range since actual computation might vary slightly.
    assert 29 <= minutes <= 31


def test_get_down_time_with_milliseconds():
    past = datetime.now(UTC) - timedelta(minutes=45)
    past_iso = past.strftime("%Y-%m-%dT%H:%M:%S.") + f"{past.microsecond // 1000:03d}Z"
    minutes = get_down_time(past_iso)
    assert 44 <= minutes <= 46


def test_get_down_time_invalid():
    result = get_down_time("invalid-date")
    assert result is None


def test_get_down_time_none_input():
    result = get_down_time(None)
    assert result is None


def test_get_down_time_empty_string():
    result = get_down_time("")
    assert result is None


###########
# Live Data Tests (per-park endpoint)
###########


def test_parse_queue_wait_standby():
    assert parse_queue_wait({"STANDBY": {"waitTime": 45}}) == 45


def test_parse_queue_wait_standby_takes_priority_over_boarding_group():
    queue = {
        "STANDBY": {"waitTime": 30},
        "BOARDING_GROUP": {"currentGroupStart": 1, "currentGroupEnd": 50},
    }
    assert parse_queue_wait(queue) == 30


def test_parse_queue_wait_boarding_group_range():
    queue = {"BOARDING_GROUP": {"currentGroupStart": 1, "currentGroupEnd": 50}}
    assert parse_queue_wait(queue) == "Groups 1-50"


def test_parse_queue_wait_boarding_group_open_ended():
    queue = {"BOARDING_GROUP": {"currentGroupStart": 10, "currentGroupEnd": None}}
    assert parse_queue_wait(queue) == "Group 10+"


def test_parse_queue_wait_boarding_group_closed():
    queue = {"BOARDING_GROUP": {"currentGroupStart": None, "currentGroupEnd": None}}
    assert parse_queue_wait(queue) is None


def test_parse_queue_wait_empty_or_null_blocks():
    assert parse_queue_wait({}) is None
    assert parse_queue_wait({"STANDBY": None, "BOARDING_GROUP": None}) is None


def test_build_live_updates_operating_attraction():
    entries = [
        {
            "id": "attr-1",
            "entityType": "ATTRACTION",
            "status": "OPERATING",
            "lastUpdated": "2023-10-01T12:00:00Z",
            "queue": {"STANDBY": {"waitTime": 45}},
        }
    ]
    updates = build_live_updates(entries)
    assert updates == [
        {
            "id": "attr-1",
            "status": "OPERATING",
            "lastUpdatedTs": "2023-10-01T12:00:00Z",
            "updateSource": "rest",
            "waitTime": 45,
        }
    ]


def test_build_live_updates_filters_non_attraction_entities():
    entries = [
        {"id": "r-1", "entityType": "RESTAURANT", "status": "OPERATING", "lastUpdated": "ts"},
        {"id": "p-1", "entityType": "PARK", "status": "OPERATING", "lastUpdated": "ts"},
        {"id": "s-1", "entityType": "SHOW", "status": "OPERATING", "lastUpdated": "ts", "queue": {}},
    ]
    updates = build_live_updates(entries)
    assert [u["id"] for u in updates] == ["s-1"]


def test_build_live_updates_down_attraction_omits_wait_time():
    # waitTime for DOWN attractions is derived later in merge_live_data from
    # the persisted down_since, not from the raw per-poll lastUpdated here.
    entries = [
        {
            "id": "attr-1",
            "entityType": "ATTRACTION",
            "status": "DOWN",
            "lastUpdated": "2023-10-01T12:00:00Z",
        }
    ]
    updates = build_live_updates(entries)
    assert "waitTime" not in updates[0]
    assert updates[0]["status"] == "DOWN"


def test_build_live_updates_down_show_omits_wait_time():
    entries = [
        {
            "id": "show-1",
            "entityType": "SHOW",
            "status": "DOWN",
            "lastUpdated": "2023-10-01T12:00:00Z",
        }
    ]
    updates = build_live_updates(entries)
    assert "waitTime" not in updates[0]
    assert updates[0]["status"] == "DOWN"


def test_build_live_updates_closed_omits_wait_time():
    """CLOSED/REFURBISHMENT keep the last known wait time via omission."""
    for status in ("CLOSED", "REFURBISHMENT"):
        entries = [
            {
                "id": "attr-1",
                "entityType": "ATTRACTION",
                "status": status,
                "lastUpdated": "ts",
            }
        ]
        updates = build_live_updates(entries)
        assert "waitTime" not in updates[0]
        assert updates[0]["status"] == status


def test_build_live_updates_missing_queue_fields():
    entries = [
        {
            "id": "attr-1",
            "entityType": "ATTRACTION",
            "status": "OPERATING",
            "lastUpdated": "ts",
        }
    ]
    updates = build_live_updates(entries)
    assert updates[0]["waitTime"] is None


class _FakeLiveResponse:
    def __init__(self, json_data=None, status=200, raise_on_json=False):
        self._json = json_data
        self.status = status
        self._raise_on_json = raise_on_json

    async def json(self):
        if self._raise_on_json:
            raise ValueError("bad json")
        return self._json

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        pass


class _FakeLiveSession:
    def __init__(self, response=None, raise_on_get=False):
        self._response = response
        self._raise_on_get = raise_on_get
        self.requested_urls = []

    def get(self, url, **kwargs):
        self.requested_urls.append(url)
        if self._raise_on_get:
            raise Exception("network error")
        return self._response

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        pass


DUMMY_PARK = {"id": "park-1", "name": "Magic Kingdom"}


@pytest.mark.asyncio
async def test_fetch_park_live_data_success(monkeypatch):
    live = [
        {
            "id": "attr-1",
            "entityType": "ATTRACTION",
            "status": "OPERATING",
            "lastUpdated": "2023-10-01T12:00:00Z",
            "queue": {"STANDBY": {"waitTime": 45}},
        }
    ]
    session = _FakeLiveSession(_FakeLiveResponse({"liveData": live}))
    monkeypatch.setattr("api.disney_api.aiohttp.ClientSession", lambda **kw: session)
    updates = await fetch_park_live_data(DUMMY_PARK)
    assert updates[0]["waitTime"] == 45
    assert session.requested_urls == ["https://api.themeparks.wiki/v1/entity/park-1/live"]


@pytest.mark.asyncio
async def test_fetch_park_live_data_rate_limited_returns_none(monkeypatch):
    session = _FakeLiveSession(_FakeLiveResponse(status=429))
    monkeypatch.setattr("api.disney_api.aiohttp.ClientSession", lambda **kw: session)
    assert await fetch_park_live_data(DUMMY_PARK) is None


@pytest.mark.asyncio
async def test_fetch_park_live_data_network_error_returns_none(monkeypatch):
    session = _FakeLiveSession(raise_on_get=True)
    monkeypatch.setattr("api.disney_api.aiohttp.ClientSession", lambda **kw: session)
    assert await fetch_park_live_data(DUMMY_PARK) is None


@pytest.mark.asyncio
async def test_fetch_park_live_data_bad_json_returns_none(monkeypatch):
    session = _FakeLiveSession(_FakeLiveResponse(raise_on_json=True))
    monkeypatch.setattr("api.disney_api.aiohttp.ClientSession", lambda **kw: session)
    assert await fetch_park_live_data(DUMMY_PARK) is None


@pytest.mark.asyncio
async def test_fetch_park_live_data_missing_livedata_key(monkeypatch):
    session = _FakeLiveSession(_FakeLiveResponse({"id": "park-1"}))
    monkeypatch.setattr("api.disney_api.aiohttp.ClientSession", lambda **kw: session)
    assert await fetch_park_live_data(DUMMY_PARK) == []


###########


def test_handle_park_schedule_update(monkeypatch):
    park = {"name": "Test Park", "id": "dummy-id", "schedule": []}
    # Patch fetch_park_schedule to return a dummy schedule with an OPERATING event.
    dummy_schedule = [
        {
            "type": "OPERATING",
            "date": "2026-08-12",
            "openingTime": "09:00",
            "closingTime": "22:00",
            "purchases": [{"name": "Lightning Lane Multi Pass", "price": {"formatted": "$25"}}],
        }
    ]
    monkeypatch.setattr("api.disney_api.fetch_park_schedule", lambda park_id: dummy_schedule)
    monkeypatch.setattr("api.disney_api.refresh_park_attractions", lambda p: None)
    # Capture debug info if desired.
    from api.disney_api import handle_park_schedule_update

    handle_park_schedule_update(park)
    # Verify that schedule is updated and llmpPrice is set.
    assert park["schedule"] == dummy_schedule
    assert park["llmpPrice"] == "$25"
    assert park["openingTime"] == "09:00"
    assert park["closingTime"] == "22:00"
    assert park["schedule_date"] == "2026-08-12"


def test_handle_park_schedule_update_calls_refresh(monkeypatch):
    park = {"name": "Test Park", "id": "dummy-id", "schedule": [], "attractions": []}
    monkeypatch.setattr("api.disney_api.fetch_park_schedule", lambda park_id: [])
    refreshed = []
    monkeypatch.setattr("api.disney_api.refresh_park_attractions", lambda p: refreshed.append(p))
    handle_park_schedule_update(park)
    assert refreshed == [park]


###########
# Tests for refresh_park_attractions
###########


def _make_children_response(children):
    return DummyResponse({"children": children}, 200)


def test_refresh_park_attractions_updates_name(monkeypatch):
    park = {
        "id": "park-1",
        "name": "Test Park",
        "attractions": [{"id": "a1", "name": "Old Name", "waitTime": 10, "status": "OPERATING", "lastUpdatedTs": "ts"}],
    }
    monkeypatch.setattr(
        requests,
        "get",
        lambda url, **kw: _make_children_response([{"id": "a1", "name": "New Name", "entityType": "ATTRACTION"}]),
    )
    refresh_park_attractions(park)
    assert park["attractions"][0]["name"] == "New Name"
    assert park["attractions"][0]["waitTime"] == 10  # live data preserved


def test_refresh_park_attractions_adds_new(monkeypatch):
    park = {
        "id": "park-1",
        "name": "Test Park",
        "attractions": [{"id": "a1", "name": "Ride A", "waitTime": 5, "status": "OPERATING", "lastUpdatedTs": ""}],
    }
    monkeypatch.setattr(
        requests,
        "get",
        lambda url, **kw: _make_children_response(
            [
                {"id": "a1", "name": "Ride A", "entityType": "ATTRACTION"},
                {"id": "a2", "name": "Ride B", "entityType": "ATTRACTION"},
            ]
        ),
    )
    refresh_park_attractions(park)
    ids = [a["id"] for a in park["attractions"]]
    assert "a1" in ids and "a2" in ids
    new = next(a for a in park["attractions"] if a["id"] == "a2")
    assert new["waitTime"] == ""


def test_refresh_park_attractions_removes_dropped(monkeypatch):
    park = {
        "id": "park-1",
        "name": "Test Park",
        "attractions": [
            {"id": "a1", "name": "Ride A", "waitTime": 5, "status": "OPERATING", "lastUpdatedTs": ""},
            {"id": "a2", "name": "Ride B", "waitTime": 0, "status": "CLOSED", "lastUpdatedTs": ""},
        ],
    }
    monkeypatch.setattr(
        requests,
        "get",
        lambda url, **kw: _make_children_response(
            [
                {"id": "a1", "name": "Ride A", "entityType": "ATTRACTION"},
            ]
        ),
    )
    refresh_park_attractions(park)
    assert len(park["attractions"]) == 1
    assert park["attractions"][0]["id"] == "a1"


def test_refresh_park_attractions_request_error(monkeypatch):
    park = {
        "id": "park-1",
        "name": "Test Park",
        "attractions": [{"id": "a1", "name": "Ride A", "waitTime": 5, "status": "OPERATING", "lastUpdatedTs": ""}],
    }
    monkeypatch.setattr(requests, "get", lambda url, **kw: (_ for _ in ()).throw(requests.RequestException("err")))
    refresh_park_attractions(park)
    assert len(park["attractions"]) == 1  # unchanged on error


# ---- Wait-time forecasts ----

FORECAST = [
    {"time": "2026-09-25T10:00:00-04:00", "waitTime": 20, "percentage": 17},
    {"time": "2026-09-25T11:00:00-04:00", "waitTime": 40, "percentage": 34},
]


def test_parse_forecast_keeps_time_and_wait_only():
    assert parse_forecast(FORECAST) == [
        {"time": "2026-09-25T10:00:00-04:00", "waitTime": 20},
        {"time": "2026-09-25T11:00:00-04:00", "waitTime": 40},
    ]


@pytest.mark.parametrize(
    "raw",
    [
        None,
        [],
        "nope",
        [None],
        [{"time": "2026-09-25T10:00:00-04:00"}],
        [{"waitTime": 10}],
        [{"time": 5, "waitTime": 10}],
        [{"time": "2026-09-25T10:00:00-04:00", "waitTime": "10"}],
        [{"time": "2026-09-25T10:00:00-04:00", "waitTime": True}],
    ],
)
def test_parse_forecast_drops_malformed_points(raw):
    assert parse_forecast(raw) == []


def test_build_live_updates_includes_forecast_only_when_present():
    entries = [
        {
            "id": "a",
            "entityType": "ATTRACTION",
            "status": "OPERATING",
            "lastUpdated": "t",
            "queue": {"STANDBY": {"waitTime": 30}},
            "forecast": FORECAST,
        },
        {
            "id": "b",
            "entityType": "ATTRACTION",
            "status": "OPERATING",
            "lastUpdated": "t",
            "queue": {"STANDBY": {"waitTime": 10}},
        },
    ]
    with_fc, without_fc = build_live_updates(entries)
    assert with_fc["forecast"] == parse_forecast(FORECAST)
    assert "forecast" not in without_fc


# --- showtimes ---

HEA_RAW = [
    {"type": "Performance Time", "startTime": "2026-09-26T21:30:00-04:00", "endTime": "2026-09-26T21:30:00-04:00"}
]
HEA_START = datetime(2026, 9, 27, 1, 30, tzinfo=UTC)


def test_parse_showtimes_keeps_valid_starts_and_drops_malformed():
    raw = HEA_RAW + [
        {"startTime": "not a time"},
        {"endTime": "2026-09-26T22:00:00-04:00"},
        {"startTime": "2026-09-26T23:00:00"},
        "junk",
        {"startTime": None},
    ]
    assert parse_showtimes(raw) == [HEA_START], "naive times are dropped: no way to compare to now"
    assert parse_showtimes(None) == [] and parse_showtimes([]) == []


def test_build_live_updates_carries_showtimes_including_an_empty_list():
    entries = [
        {"id": "hea", "entityType": "SHOW", "status": "OPERATING", "lastUpdated": "x", "showtimes": HEA_RAW},
        {"id": "done", "entityType": "SHOW", "status": "OPERATING", "lastUpdated": "x", "showtimes": []},
        {"id": "ride", "entityType": "ATTRACTION", "status": "OPERATING", "lastUpdated": "x"},
    ]
    hea, done, ride = build_live_updates(entries)
    assert hea["showtimes"] == [HEA_START]
    assert done["showtimes"] == [], "an empty list clears yesterday's showtimes"
    assert "showtimes" not in ride


def test_startup_fetches_log_summaries_not_whole_payloads(monkeypatch):
    # The API returns tens of KB per park; the debug log gets a count, not the payload.
    today_str = datetime.now().strftime("%Y-%m-%d")
    children = [{"id": f"attr-{i}", "name": f"Ride {i} " + "x" * 40, "entityType": "ATTRACTION"} for i in range(200)]
    schedule = [
        {
            "date": today_str,
            "type": "OPERATING",
            "openingTime": "09:00",
            "closingTime": "22:00",
            "description": "y" * 200,
        }
        for _ in range(30)
    ]

    def fake_get(url, **kwargs):
        if "children" in url:
            return DummyResponse({"children": children}, 200)
        if "schedule" in url:
            return DummyResponse({"schedule": schedule}, 200)
        return DummyResponse({"location": {"latitude": 28.3759, "longitude": -81.5494}}, 200)

    monkeypatch.setattr(requests, "get", fake_get)
    monkeypatch.setattr(disney_api, "fetch_weather_data", lambda lat, lon: {"temp": "dummy"})
    logged = []
    for level in ("log", "info"):
        monkeypatch.setattr(disney_api.debug, level, lambda msg, *a, **k: logged.append(str(msg)))
    parks = [
        {
            "id": "dummy-id",
            "name": "Magic Kingdom",
            "schedule": schedule,
            "weather": [],
            "location": {"latitude": 28.3759, "longitude": -81.5494},
        }
    ]
    fetch_park_schedule("dummy-id")
    result = fetch_parks_and_attractions(parks)
    assert len(result[0]["attractions"]) == 200
    assert logged and max(len(m) for m in logged) < 300, "summaries, not the whole response"
    assert len(logged) < 20, "not a line per attraction"

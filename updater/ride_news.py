"""
Rides that have just gone down, waiting for the board to announce them (display/ride_down).
The updater threads add one as they write a ride's new status (note_status_change); the display
thread takes them all between two screens (rides_down).
"""
import threading
from datetime import datetime, timedelta, timezone

from api.disney_api import parse_timestamp
from utils import debug

# News older than this is dropped: an update replayed after a reconnect, or one that waited out a long show.
NEWS_MAX_AGE = timedelta(minutes=10)
# A ride that flickers up and down is announced at most this often.
RIDE_COOLDOWN = timedelta(minutes=30)

# Its own lock, not parks_data_lock: the updaters hold that one when they call note_status_change.
_lock = threading.Lock()
_waiting = {}  # ride id -> (last posted wait, when it went down), oldest first
_announced = {}  # ride id -> when the board last announced it


def note_status_change(ride, old_status, old_wait, now=None):
    """Queue ride (just updated in place) if it went from operating with a posted wait to down. A ride
    already down when the board starts had no status before, and one that never opened today was
    CLOSED, so neither counts."""
    if ride.get("status") != "DOWN" or old_status != "OPERATING" or old_wait in (None, ""):
        return
    went_down = parse_timestamp(ride.get("down_since")) or now or datetime.now(timezone.utc)
    with _lock:
        _waiting.pop(ride["id"], None)  # down, up and down again before it was announced: the latest counts
        _waiting[ride["id"]] = (old_wait, went_down)


def next_ride_down(parks, now=None):
    """(ride, park name) for the next ride to announce, or None. ride is a copy whose waitTime is the last
    wait posted before it went down. Drops any that are old news, back up, in a closed park, or announced
    within RIDE_COOLDOWN."""
    now = now or datetime.now(timezone.utc)
    while True:
        with _lock:
            if not _waiting:
                return None
            ride_id = next(iter(_waiting))
            last_wait, went_down = _waiting.pop(ride_id)
        park, ride = _find(parks, ride_id)
        why = _why_not(park, ride, went_down, _announced.get(ride_id), now)
        if why:
            debug.info(f"Not announcing {ride['name'] if ride else ride_id} going down: {why}.")
            continue
        _announced[ride_id] = now
        return {**ride, "waitTime": last_wait}, park["name"]


def rides_down(parks, now=None):
    """Every ride waiting to be announced, as next_ride_down gives them, in the order they went down."""
    news = []
    while (found := next_ride_down(parks, now)) is not None:
        news.append(found)
    return news


def _find(parks, ride_id):
    for park in parks:
        for ride in park.get("attractions") or []:
            if ride.get("id") == ride_id:
                return park, ride
    return None, None


def _why_not(park, ride, went_down, announced, now):
    if ride is None:
        return "it's no longer listed"
    if ride.get("status") != "DOWN":
        return "it's no longer down"
    if not park.get("operating"):
        return f"{park['name']} is closed"
    if now - went_down > NEWS_MAX_AGE:
        return "it's old news"
    if announced and now - announced < RIDE_COOLDOWN:
        return "it was announced a little while ago"
    return None


def forget_ride_news():
    """Empty the queue and the cooldowns (between tests)."""
    with _lock:
        _waiting.clear()
        _announced.clear()

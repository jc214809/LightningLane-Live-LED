from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from utils import debug

# A trip with no end date shows "Have a Magical Trip!" this long after it starts.
OPEN_ENDED_TRIP_DAYS = 7
# A trip with an end date says "Welcome Home" this long after it ends, unless config.json's
# trip_countdown.welcome_home_days says otherwise (0: not at all).
DEFAULT_WELCOME_HOME_DAYS = 1
MAX_WELCOME_HOME_DAYS = 30


@dataclass(frozen=True)
class Trip:
    start: date
    end: date | None = None
    name: str | None = None

    def shown_until(self, welcome_home=DEFAULT_WELCOME_HOME_DAYS):
        """Last day this trip still owns the countdown screen."""
        if self.end:
            return self.end + timedelta(days=welcome_home)
        return self.start + timedelta(days=OPEN_ENDED_TRIP_DAYS)


def parse_date(value):
    """A date from YYYY-MM-DD or a full ISO datetime string."""
    text = str(value)
    if len(text) == 10:
        return date.fromisoformat(text)
    return datetime.fromisoformat(text).date()


def _parse_trip(entry):
    if not isinstance(entry, dict):
        return Trip(parse_date(entry))
    start = parse_date(entry["start"])
    end = parse_date(entry["end"]) if entry.get("end") else None
    if end and end < start:
        raise ValueError(f"end {end} is before start {start}")
    name = str(entry["name"]).strip() if entry.get("name") else None
    return Trip(start, end, name or None)


def parse_trips(config):
    """
    Trips from config trip_countdown.trip_dates: each entry is a date string or
    {"start": ..., "end": ..., "name": ...} (end and name optional). Falls back to the
    legacy single trip_date. Invalid entries are logged and skipped.
    """
    tc = config.get("trip_countdown", {})
    entries = tc.get("trip_dates")
    if not isinstance(entries, list):
        entries = [tc["trip_date"]] if tc.get("trip_date") else []
    trips = []
    for entry in entries:
        try:
            trips.append(_parse_trip(entry))
        except (KeyError, TypeError, ValueError) as e:
            debug.warning(f"Ignoring invalid trip {entry!r}: {e}")
    return trips


def valid_welcome_home_days(value):
    """Whether value is a whole number of days the countdown accepts."""
    return type(value) is int and 0 <= value <= MAX_WELCOME_HOME_DAYS


def welcome_home_days(config):
    """config.json's trip_countdown.welcome_home_days; the default when unset or (warned about) unusable."""
    value = config.get("trip_countdown", {}).get("welcome_home_days")
    if value is None:
        return DEFAULT_WELCOME_HOME_DAYS
    if valid_welcome_home_days(value):
        return value
    debug.warning(f"Ignoring welcome_home_days {value!r}: use 0 to {MAX_WELCOME_HOME_DAYS}.")
    return DEFAULT_WELCOME_HOME_DAYS


def active_trip(
    trips: Iterable[Trip], today: date | None = None, welcome_home: int = DEFAULT_WELCOME_HOME_DAYS
) -> Trip | None:
    """
    The one trip the countdown shows: a trip under way (or just finished) wins,
    the latest-starting one if several are; otherwise the nearest upcoming trip.
    """
    today = today or date.today()
    current = [t for t in trips if t.start <= today <= t.shown_until(welcome_home)]
    if current:
        return max(current, key=lambda t: t.start)
    upcoming = [t for t in trips if t.start > today]
    return min(upcoming, key=lambda t: t.start) if upcoming else None


def countdown_message(trip, today=None):
    """
    What the countdown says, as (number, lines): big text with a label under it, or
    number None and a message on the days that deserve one. A trip's name, when it
    has one, stands in for "DISNEY" under the day count (render falls back to
    "DISNEY" if the name doesn't fit). Here, not in display/countdown, so the settings
    page can show the same words without loading the display code.
    """
    today = today or date.today()
    days = (trip.start - today).days
    if days > 1:
        return str(days), ("DAYS TO", (trip.name or "DISNEY").upper())
    if days == 1:
        return None, ("DISNEY", "TOMORROW")
    if days == 0:
        return None, ("IT'S", "DISNEY", "DAY!")
    if trip.end is None:
        return None, ("HAVE A", "MAGICAL", "TRIP!")
    if today <= trip.end:
        return f"DAY {1 - days}", (f"OF {(trip.end - trip.start).days + 1}",)
    return None, ("WELCOME", "HOME!")


def describe_trip(trip):
    """A trip for the log: "Name (2027-01-07 to 2027-01-10)"."""
    span = trip.start.isoformat() + (f" to {trip.end.isoformat()}" if trip.end else "")
    return f"{trip.name} ({span})" if trip.name else span

"""
config.json: one loader, and the settings with defaults or fallbacks worth keeping in one
place. Read on demand, not cached: weather re-reads it each fetch so a new key takes effect
without a restart. Feature-specific sections (trip_countdown, force_surprise) are read by
the code that validates them (utils/trips.py, disney.py).
"""

import json
import os
import shutil
from datetime import time
from typing import NamedTuple

from utils import debug

# Relative to the working directory, so run the app from the repo root.
CONFIG_FILE = "config.json"


def load_config(file_path=CONFIG_FILE):
    """Load the configuration from a JSON file."""
    with open(file_path) as file:
        return json.load(file)


def save_config(config, path=CONFIG_FILE, like=None):
    """Write config.json whole or not at all, keeping the last one as config.json.bak, with the
    old file's owner and mode (the user's, 600, as board-setup.sh made it), even when run as root.
    A file that doesn't exist yet takes the owner and mode of `like` (another file beside it, config.json for
    surprises.json) if that exists, else 600 and the writer's own: so a file made by the settings service, which runs
    as root, is still one its owner can read and edit over SSH."""
    temp = path + ".new"
    try:
        old = os.stat(path)
    except FileNotFoundError:
        old = None
    try:
        model = old or (os.stat(like) if like else None)
    except OSError:
        model = None
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, model.st_mode & 0o777 if model else 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    if model:
        try:
            os.chown(temp, model.st_uid, model.st_gid)
        except PermissionError:  # not root (a dev machine): it's ours already
            pass
    if old:
        shutil.copy2(path, path + ".bak")
    os.replace(temp, path)


def debug_enabled(config):
    """config.json's "debug": true logs at DEBUG level; missing means INFO."""
    return bool(config.get("debug"))


def weather_api_key(config):
    """config.json's "weather": {"apikey": ...}, or None."""
    section = config.get("weather")
    return section.get("apikey") if isinstance(section, dict) else None


def has_api_key(api_key):
    """True for a real ThemeParks key. The WebSocket needs one: without it the
    server accepts the handshake, then closes with 3000 "Authentication timeout"."""
    return isinstance(api_key, str) and bool(api_key.strip()) and not api_key.startswith("<")


def websocket_settings(config):
    """(use_websocket, api_key) from config.json's "websocket" section:
    {"enabled": true, "api_key": "..."}. Runs only when enabled with a real key.
    A config without the section falls back to the old top-level themeparks_api_key."""
    section = config.get("websocket")
    if section is None:
        api_key = config.get("themeparks_api_key")
        if has_api_key(api_key):
            debug.info(
                'Using the top-level "themeparks_api_key"; move it to "websocket": {"api_key": ...} in config.json.'
            )
        return has_api_key(api_key), api_key
    if not isinstance(section, dict):
        debug.warning('config.json "websocket" should be {"enabled": true, "api_key": "..."}; using REST polling only.')
        return False, None

    enabled = section.get("enabled", True)
    api_key = section.get("api_key")
    if not isinstance(enabled, bool):
        debug.warning(
            f'config.json "websocket.enabled" should be true or false, not {enabled!r}; using REST polling only.'
        )
        return False, api_key
    if not enabled:
        return False, api_key
    if not has_api_key(api_key):
        debug.warning(
            'config.json "websocket.enabled" is true but "websocket.api_key" is not set; using REST polling only.'
        )
        return False, api_key
    return True, api_key


def pushover_keys(config):
    """(user_key, app_token) from config.json's "pushover" section, for sending the settings
    page's PIN to a phone, or None: no section, turned off, or a key missing or a placeholder."""
    section = config.get("pushover")
    if not isinstance(section, dict) or section.get("enabled", True) is not True:
        return None
    user, token = section.get("user_key"), section.get("app_token")
    return (user.strip(), token.strip()) if has_api_key(user) and has_api_key(token) else None


WS_PROTOCOLS = ("legacy", "preview")
DEFAULT_WS_PROTOCOL = "preview"


def websocket_protocol(config):
    """config.json's "websocket.protocol": "preview" (the default) or "legacy"."""
    section = config.get("websocket")
    protocol = section.get("protocol", DEFAULT_WS_PROTOCOL) if isinstance(section, dict) else DEFAULT_WS_PROTOCOL
    if protocol not in WS_PROTOCOLS:
        debug.warning(
            f'config.json "websocket.protocol" should be "preview" or "legacy", not {protocol!r}; using "{DEFAULT_WS_PROTOCOL}".'
        )
        return DEFAULT_WS_PROTOCOL
    return protocol


# The ride-down screens by config.json name, as the settings page calls them (display/ride_down draws them).
RIDE_DOWN_FULL_SCREENS = {
    "lights_out": "Lights out",
    "news_desk": "News desk",
    "station_board": "Station board",
    "extra_edition": "Extra edition",
}
RIDE_DOWN_STRIPS = {"monorail": "Monorail", "news_crawl": "Ticker"}


def ride_down_screens(config):
    """The ride-down screens to play: every one config.json's "ride_down_screens" doesn't set to false
    ({"monorail": false}), so none when "ride_down_alerts" is false."""
    if not ride_down_alerts(config):
        return frozenset()
    every = frozenset({**RIDE_DOWN_FULL_SCREENS, **RIDE_DOWN_STRIPS})
    saved = config.get("ride_down_screens", {})
    if not isinstance(saved, dict):
        debug.warning(f'config.json "ride_down_screens" should be {{"name": true or false}}, not {saved!r}; using all.')
        return every
    return every - {name for name, on in saved.items() if on is False}


def ride_down_alerts(config):
    """config.json's "ride_down_alerts": whether a ride going down gets a screen of its own. On unless false."""
    enabled = config.get("ride_down_alerts", True)
    if not isinstance(enabled, bool):
        debug.warning(f'config.json "ride_down_alerts" should be true or false, not {enabled!r}; using true.')
        return True
    return enabled


# Surprise characters with more than one look (or their own ride's version): turning the character
# off, under its key here (the one in utils/surprises.py's SURPRISES), turns all of its looks off too.
SURPRISE_LOOKS = {
    "walle_side": ("walle",),
    "chip_dale": ("chip_dale_swing",),
    "saber_duel": ("saber_duel_luke", "saber_duel_obiwan", "saber_duel_yoda", "saber_duel_kylo"),
    "mine_train": ("mine_train_all", "mine_train_snow"),
    "aliens": ("aliens_toys",),
}
# Transitions no roll ever picks (only force_surprise can): the settings page doesn't offer them.
SURPRISES_UNUSED = ("figment", "mickey", "dumbo", "donald", "slinky")


class SurpriseSettings(NamedTuple):
    enabled: bool = True
    off: frozenset = frozenset()  # transition names that never play, every look of each character turned off
    # Chances set on the settings page, as fractions of the roll: {character: chance} on any ride
    # screen, and {character: chance} on its own rides. A character not here keeps utils/surprises.py's.
    chances: dict = {}
    ride_chances: dict = {}
    # Rides chosen on the settings page, {character: (ride name, lowercased, ...)}: exactly the rides a character
    # visits, instead of utils/surprises.py's (an empty tuple is none). A character not here keeps its own.
    rides: dict = {}

    def chance(self, name, default):
        """The chance (0 to 1) of this character on any ride screen."""
        return self.chances.get(name, default)

    def ride_chance(self, name, default):
        """The chance (0 to 1) of this character on one of its own rides."""
        return self.ride_chances.get(name, default)

    def allows(self, transition):
        """Whether a roll that picked this transition may play it; the plain wipe always may."""
        return transition == "wipe" or (self.enabled and transition not in self.off)


# Relative to the working directory, like config.json. Only what someone changed on the Surprise
# characters page: the defaults are utils/surprises.py's.
SURPRISES_FILE = "surprises.json"


def load_surprises(path=SURPRISES_FILE):
    """surprises.json as a dict: {} when it's missing (everything default), and {} with a warning when it
    can't be read, so a bad file never stops the app."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as e:
        debug.warning(f"{path} can't be read ({e}); every surprise character keeps its defaults.")
        return {}
    if not isinstance(data, dict):
        debug.warning(f"{path} should be an object, not {data!r}; every surprise character keeps its defaults.")
        return {}
    return data


def _surprise_on(name, entry, off):
    """Add a character (and every look of it) to `off` when its "on" is false."""
    on = entry.get("on", True)
    if not isinstance(on, bool):
        debug.warning(f'surprises.json {name!r} "on" should be true or false, not {on!r}; using true.')
    elif not on:
        off.add(name)
        off.update(SURPRISE_LOOKS.get(name, ()))


def _surprise_percent(name, entry, key, found):
    """Record entry[key], a percent from 0 to 100, in `found` as a fraction; warn about anything else."""
    if key not in entry:
        return
    percent = entry[key]
    if isinstance(percent, bool) or not isinstance(percent, (int, float)) or not 0 <= percent <= 100:
        debug.warning(
            f'surprises.json {name!r} "{key}" should be a percent from 0 to 100, not {percent!r}; using its default.'
        )
    else:
        found[name] = percent / 100


def _surprise_rides(name, entry, rides):
    """Record entry["rides"], lowercased and trimmed, in `rides`; warn about anything but a list of names."""
    if "rides" not in entry:
        return
    chosen = entry["rides"]
    if not isinstance(chosen, list) or not all(isinstance(r, str) for r in chosen):
        debug.warning(
            f'surprises.json {name!r} "rides" should be a list of ride names, not {chosen!r}; using its default rides.'
        )
    else:  # exactly these rides, so [] is none at all
        rides[name] = tuple(r.strip().lower() for r in chosen if r.strip())


def surprise_settings(data):
    """surprises.json (load_surprises): {"enabled": true, "characters": {"tron": {"on": false},
    "genie": {"chance": 1.5}, "falcon": {"ride_chance": 25, "rides": ["Space Mountain"]}}}. Which characters may visit on ride screens
    and park titles, and each one's percent of ride screens anywhere ("chance") and on their own rides
    ("ride_chance"), and the rides ("rides") it visits. All on at their defaults unless it says otherwise: a character a newer version
    adds is on. A bad field is warned about and takes its default."""
    enabled = data.get("enabled", True)
    if not isinstance(enabled, bool):
        debug.warning(f'surprises.json "enabled" should be true or false, not {enabled!r}; using true.')
        enabled = True
    characters = data.get("characters", {})
    if not isinstance(characters, dict):
        debug.warning(f'surprises.json "characters" should be {{"name": {{...}}}}, not {characters!r}; ignoring it.')
        characters = {}
    off, chances, ride_chances, rides = set(), {}, {}, {}
    for name, entry in characters.items():
        if not isinstance(entry, dict):
            debug.warning(f'surprises.json "characters": skipping {name!r}, whose settings should be an object.')
            continue
        _surprise_on(name, entry, off)
        _surprise_percent(name, entry, "chance", chances)
        _surprise_percent(name, entry, "ride_chance", ride_chances)
        _surprise_rides(name, entry, rides)
    return SurpriseSettings(enabled, frozenset(off), chances, ride_chances, rides)


SHOW_VERSIONS = ("default", "v1", "v2")


class ShowSettings(NamedTuple):
    enabled: bool = True
    # "default": the castle fireworks for five minutes; "v1" or "v2": a scored show's whole synced version
    version: str = "default"
    force: bool = False  # play it once at start-up whatever the schedule, for checking it on a board


def show_settings(config):
    """config.json's "shows": a list of {"name", "enabled", "version", "force"}, one per fireworks show (all but
    name optional), as {name: ShowSettings}. A show not listed is enabled and "default". A bad field is
    warned about and takes its default."""
    section = config.get("shows")
    if section is None:
        return {}
    if not isinstance(section, list):
        debug.warning(
            'config.json "shows" should be a list of {"name": ..., "enabled": ..., "version": ...}; ignoring it.'
        )
        return {}
    shows = {}
    for entry in section:
        name = entry.get("name") if isinstance(entry, dict) else None
        if not isinstance(name, str) or not name.strip():
            debug.warning(f'config.json "shows": skipping {entry!r}, which has no "name".')
            continue
        enabled = entry.get("enabled", True)
        if not isinstance(enabled, bool):
            debug.warning(
                f'config.json "shows": {name!r} "enabled" should be true or false, not {enabled!r}; using true.'
            )
            enabled = True
        version = entry.get("version", "default")
        if version not in SHOW_VERSIONS:
            debug.warning(
                f'config.json "shows": {name!r} "version" should be "default", "v1" or "v2", '
                f'not {version!r}; using "default".'
            )
            version = "default"
        force = entry.get("force", False)
        if not isinstance(force, bool):
            debug.warning(f'config.json "shows": {name!r} "force" should be true or false, not {force!r}; using false.')
            force = False
        shows[name] = ShowSettings(enabled, version, force)
    return shows


def forced_show_name(config):
    """The show to play once at start-up, for checking it on a board: the first "shows" entry with
    "force": true, else the old top-level "force_show" (still read, with a warning), else None."""
    forced = [name for name, show in show_settings(config).items() if show.force]
    if len(forced) > 1:
        debug.warning(f'config.json "shows": more than one show has "force": true; playing {forced[0]!r} only.')
    if forced:
        return forced[0]
    legacy = config.get("force_show")
    if legacy:
        debug.warning(
            f'config.json "force_show" has moved: set "force": true on its entry in "shows" '
            f'(like {{"name": {legacy!r}, "force": true}}). Playing {legacy!r} for now.'
        )
        return legacy
    return None


# A USB speaker draws on the Pi's 5V rail; near full volume it under-volted Disneypi (a Pi 4), 80% didn't.
DEFAULT_VOLUME = 80


class SoundSettings(NamedTuple):
    enabled: bool = False
    device: str | None = None  # aplay -D on a Pi; None is ALSA's default card
    quiet_hours: tuple[time, time] | None = None  # (start, end) in the board's local time
    volume: int = DEFAULT_VOLUME  # percent, set with amixer before each clip


def sound_settings(config):
    """config.json's "sound" section: {"enabled": true, "device": null, "volume": 80,
    "quiet_hours": {"start": "22:00", "end": "08:00"}}. Without the section the board stays silent.
    A bad quiet_hours turns sound off rather than risk playing in the night; a bad volume is 80."""
    section = config.get("sound")
    if section is None:
        return SoundSettings()
    if not isinstance(section, dict):
        debug.warning('config.json "sound" should be {"enabled": true, ...}; sound is off.')
        return SoundSettings()

    enabled = section.get("enabled", True)
    if not isinstance(enabled, bool):
        debug.warning(f'config.json "sound.enabled" should be true or false, not {enabled!r}; sound is off.')
        return SoundSettings()
    device = section.get("device")
    if device is not None and not (isinstance(device, str) and device.strip()):
        debug.warning(
            f'config.json "sound.device" should be an ALSA device like "plughw:1,0", not {device!r}; using the default.'
        )
        device = None

    volume = section.get("volume")
    if volume is None:
        volume = DEFAULT_VOLUME
    elif isinstance(volume, bool) or not isinstance(volume, int) or not 0 <= volume <= 100:
        debug.warning(f'config.json "sound.volume" should be 0 to 100, not {volume!r}; using {DEFAULT_VOLUME}.')
        volume = DEFAULT_VOLUME

    quiet = section.get("quiet_hours")
    quiet_hours = None
    if quiet is not None:
        try:
            quiet_hours = (time.fromisoformat(quiet["start"]), time.fromisoformat(quiet["end"]))
        except (TypeError, KeyError, ValueError):
            debug.warning(
                f'config.json "sound.quiet_hours" should be {{"start": "22:00", "end": "08:00"}}, '
                f"not {quiet!r}; sound is off."
            )
            return SoundSettings()
    return SoundSettings(enabled, device, quiet_hours, volume)


class BrightnessSchedule(NamedTuple):
    day: int  # 1 to 100, as --led-brightness
    night: int
    day_start: time  # the board's local time
    night_start: time


BRIGHTNESS_SCHEDULE_KEYS = {"day", "night", "day_start", "night_start"}


def parse_brightness_schedule(section):
    """(BrightnessSchedule or None, what's wrong or None) for config.json's "brightness_schedule", shaped
    as Peloton-LED's: null for one brightness all day, else
    {"day": 80, "night": 15, "day_start": "07:00", "night_start": "22:00"}."""
    if section is None:
        return None, None
    if not isinstance(section, dict) or set(section) != BRIGHTNESS_SCHEDULE_KEYS:
        return None, "needs day, night, day_start and night_start"
    for key in ("day", "night"):
        value = section[key]
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 100:
            return None, f'"{key}" should be 1 to 100, not {value!r}'
    starts = []
    for key in ("day_start", "night_start"):
        try:
            starts.append(time.fromisoformat(section[key]))
        except (TypeError, ValueError):
            return None, f'"{key}" should be a time like "07:00", not {section[key]!r}'
    return BrightnessSchedule(section["day"], section["night"], *starts), None


def brightness_schedule(config):
    """config.json's "brightness_schedule" (see parse_brightness_schedule), or None. A bad one is warned
    about and leaves the board at one brightness all day."""
    schedule, problem = parse_brightness_schedule(config.get("brightness_schedule"))
    if problem:
        debug.warning(f'config.json "brightness_schedule" {problem}; keeping one brightness all day.')
    return schedule

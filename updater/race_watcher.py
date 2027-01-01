"""The board's race-day check: on the day of a ticked race, look for the runner's time every 15 minutes until it's
posted and save it in race_results.json. With notifications on (the Race results page), Pushover says when a time
is in, and once when several people have the runner's name. Races on other days are never looked up: the page's Fetch does those."""

import os
import socket
import threading
from datetime import datetime

from api.trackshack import fetch_results
from utils import debug, pushover
from utils.config import CONFIG_FILE, load_config, pushover_keys, save_config
from utils.race_results import CHECK_S, FROM_HOUR, RESULTS_FILE, WEEKENDS_FILE, load_results, load_weekends, result_key

SETTINGS_PORT = 8080


def _todays(data, weekends, today):
    """The weekends a runner ticked a race in that's run today, cut down to today's races."""
    ticked = {
        (key, race)
        for runner in data["runners"]
        for key, entry in runner["weekends"].items()
        for race in entry["races"]
    }
    cut = []
    for weekend in weekends:
        races = tuple(r for r in weekend["races"] if r[2] == today and (weekend["key"], r[0]) in ticked)
        if races:
            cut.append(weekend | {"races": races})
    return tuple(cut)


def _wanted(data, weekends):
    """Whether any of today's ticked races has no saved time yet."""
    return any(
        race in entry["races"] and result_key(runner["name"], weekend["key"], race) not in data["results"]
        for weekend in weekends
        for race, _, _ in weekend["races"]
        for runner in data["runners"]
        if (entry := runner["weekends"].get(weekend["key"]))
    )


def _who(key, data, weekends):
    """(the runner's name, the race's label) behind a result key."""
    name_key, weekend_key, race_key = key.split("|")
    name = next((r["name"] for r in data["runners"] if r["name"].casefold() == name_key), name_key)
    label = next((r[1] for w in weekends if w["key"] == weekend_key for r in w["races"] if r[0] == race_key), race_key)
    return name, label


def _board():
    return socket.gethostname().split(".")[0]


def _message(key, people, data, weekends):
    name, label = _who(key, data, weekends)
    return (
        f"{len(people)} runners match {name} for the {label}. Pick the right one: "
        f"http://{_board()}.local:{SETTINGS_PORT}/results"
    )


def _keys(data, config_path):
    """The Pushover keys, or None: notifications are off on the Race results page, or Pushover isn't set up."""
    if not data["notify"]:
        return None
    try:
        return pushover_keys(load_config(config_path))
    except (OSError, ValueError, AttributeError) as e:
        debug.warning(f"Race day: can't read the Pushover keys: {e}")
        return None


def _send(keys, message, send):
    """True if Pushover took it; a failure is logged."""
    try:
        send(keys, f"{_board()} race results", message)
    except (OSError, ValueError, pushover.PushoverError) as e:
        debug.warning(f"Race day: Pushover message not sent: {e}")
        return False
    return True


def _tell(data, choices, weekends, keys, send):
    """A message for each race with several matches not yet told about. Returns the keys sent; one that fails is
    tried again at the next check."""
    return [
        key
        for key in choices
        if keys and key not in data["notified"] and _send(keys, _message(key, choices[key], data, weekends), send)
    ]


def check(config_path=CONFIG_FILE, now=None, send=pushover.send):
    """One look for today's ticked races. The results file is read again just before saving, as the settings page
    writes it too."""
    now = now or datetime.now()
    folder = os.path.dirname(os.path.abspath(config_path))
    path = os.path.join(folder, RESULTS_FILE)
    data = load_results(path)
    weekends = _todays(data, load_weekends(os.path.join(folder, WEEKENDS_FILE))[0], now.date())
    if not data["auto"] or now.hour < FROM_HOUR or not weekends:
        return
    choices: dict[str, list] = {}
    found, messages = fetch_results(data, now.date(), weekends, choices)
    for message in messages:
        debug.info(f"Race day: {message}")
    keys = _keys(data, config_path) if found or choices else None
    sent = _tell(data, choices, weekends, keys, send)
    if not _wanted(data, weekends):
        return  # every time was already in before this look: nothing new to record
    data = load_results(path)
    data["checked"] = now.isoformat(timespec="minutes")  # the Race results page says when it last looked
    data["results"].update(found)
    data["notified"] = sorted({*data["notified"], *sent})
    save_config(data, path, like=config_path)
    if found:
        debug.info(f"Race day: saved {len(found)} new time(s).")
    for key, result in found.items() if keys else ():  # after saving: a saved time is never found (or told) twice
        name, label = _who(key, data, weekends)
        _send(keys, f"{name}'s {label} time is in: {result['time']}", send)


def start():
    threading.Thread(target=watch, daemon=True).start()


def watch(wait=None):
    """check() every 15 minutes, forever. A failed check is logged and the next one still runs."""
    wait = wait or threading.Event().wait
    while True:
        try:
            check()
        except Exception as e:  # the thread must outlive anything a check meets
            debug.error(f"Race day check failed: {e}")
        wait(CHECK_S)

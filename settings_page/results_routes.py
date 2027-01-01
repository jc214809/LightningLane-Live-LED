"""The Race results page's routes, mixed into the settings server's handler (server.py)."""

import os
import time
from datetime import date

from api.trackshack import fetch_results, fetch_weekends
from settings_page import results_page
from settings_page.results_form import apply_results
from utils import debug
from utils.config import load_config, pushover_keys, save_config
from utils.race_results import RESULTS_FILE, WEEKENDS_FILE, load_results, load_weekends, weekends_to_json


def results_path(config_path):
    return os.path.join(os.path.dirname(os.path.abspath(config_path)), RESULTS_FILE)


REFRESH_S = 7 * 24 * 3600  # Track Shack's list of weekends is downloaded again after a week
RETRY_S = 600  # and, when that fails, not tried again on every page load
_tried: dict[str, float] = {}  # list's path: when it was last asked for


def current_weekends(path, config_path, now):
    """The weekends to offer: the kept list, downloaded again first when it's old. A failure keeps what there is."""
    weekends, fetched = load_weekends(path)
    if now - fetched < REFRESH_S or now - _tried.get(path, 0.0) < RETRY_S:
        return weekends
    _tried[path] = now
    try:
        weekends = fetch_weekends()
        save_config({"fetched": now, "weekends": weekends_to_json(weekends)}, path, like=config_path)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        debug.warning(f"Settings page: can't update the race weekends: {e}")
    return weekends


class ResultsRoutes:
    def _pushover_ready(self):
        try:
            return pushover_keys(load_config(self.settings.config_path)) is not None
        except (OSError, ValueError, AttributeError):
            return False

    def _weekends(self):
        path = os.path.join(os.path.dirname(self.settings.results_path), WEEKENDS_FILE)
        return current_weekends(path, self.settings.config_path, time.time())

    def _write_results(self, data):
        """race_results.json, beside config.json, written whole like surprises.json."""
        save_config(data, self.settings.results_path, like=self.settings.config_path)

    def _get_results(self, url):
        """GET /results."""
        if not self._allowed():
            return self._redirect("/")
        self._send(200, self._results_page(saved="saved=1" in url.query))

    def _results_page(self, data=None, problems=(), messages=(), saved=False, choices=None):
        data = data if data is not None else load_results(self.settings.results_path)
        return results_page.results_page(
            data,
            problems,
            messages,
            saved,
            self._board_name(),
            self._in_setup(),
            self._weekends(),
            choices=choices,
            pushover=self._pushover_ready(),
        )

    def _save_results(self, form):
        """POST /results: the Race results page, saved to race_results.json; action=fetch, or a "This is me" button,
        then looks up the times.
        The lookup runs outside the save lock (it waits on the network), and its times are added to whatever is
        saved by then."""
        path = self.settings.results_path
        weekends = self._weekends()
        with self.settings.save_lock:
            new, problems = apply_results(load_results(path), form, weekends)
            if problems:
                return self._send(400, self._results_page(new, problems))
            try:
                self._write_results(new)
            except OSError as e:
                debug.error(f"Settings page: can't save {path}: {e}")
                return self._send(500, self._results_page(new, [f"Couldn't save: {e}"]))
        if (form.get("action") or [""])[0] != "fetch" and not any(k.startswith("pick_") for k in form):
            return self._redirect("/results?saved=1")
        choices: dict[str, list] = {}
        found, messages = fetch_results(new, date.today(), weekends, choices)
        with self.settings.save_lock:
            data = load_results(path)
            data["results"].update(found)
            try:
                self._write_results(data)
            except OSError as e:
                debug.error(f"Settings page: can't save {path}: {e}")
                return self._send(500, self._results_page(data, [f"Couldn't save the times: {e}"]))
        messages = [f"Found {len(found)} new time{'' if len(found) == 1 else 's'}.", *messages]
        self._send(200, self._results_page(data, messages=messages, saved=True, choices=choices))

"""The Race results page's routes, mixed into the settings server's handler (server.py)."""

import os
from datetime import date

from api.trackshack import fetch_results
from settings_page import results_page
from settings_page.results_form import apply_results
from utils import debug
from utils.config import save_config
from utils.race_results import RESULTS_FILE, load_results


def results_path(config_path):
    return os.path.join(os.path.dirname(os.path.abspath(config_path)), RESULTS_FILE)


class ResultsRoutes:
    def _write_results(self, data):
        """race_results.json, beside config.json, written whole like surprises.json."""
        save_config(data, self.settings.results_path, like=self.settings.config_path)

    def _get_results(self, url):
        """GET /results."""
        if not self._allowed():
            return self._redirect("/")
        self._send(200, self._results_page(saved="saved=1" in url.query))

    def _results_page(self, data=None, problems=(), messages=(), saved=False):
        data = data if data is not None else load_results(self.settings.results_path)
        return results_page.results_page(data, problems, messages, saved, self._board_name(), self._in_setup())

    def _save_results(self, form):
        """POST /results: the Race results page, saved to race_results.json; action=fetch then looks up the times.
        The lookup runs outside the save lock (it waits on the network), and its times are added to whatever is
        saved by then."""
        path = self.settings.results_path
        with self.settings.save_lock:
            new, problems = apply_results(load_results(path), form)
            if problems:
                return self._send(400, self._results_page(new, problems))
            try:
                self._write_results(new)
            except OSError as e:
                debug.error(f"Settings page: can't save {path}: {e}")
                return self._send(500, self._results_page(new, [f"Couldn't save: {e}"]))
        if (form.get("action") or [""])[0] != "fetch":
            return self._redirect("/results?saved=1")
        found, messages = fetch_results(new, date.today())
        with self.settings.save_lock:
            data = load_results(path)
            data["results"].update(found)
            try:
                self._write_results(data)
            except OSError as e:
                debug.error(f"Settings page: can't save {path}: {e}")
                return self._send(500, self._results_page(data, [f"Couldn't save the times: {e}"]))
        messages = [f"Found {len(found)} new time{'' if len(found) == 1 else 's'}.", *messages]
        self._send(200, self._results_page(data, messages=messages, saved=True))

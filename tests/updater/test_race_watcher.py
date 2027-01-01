"""The race-day check: which races it looks up, what it saves and when it sends a Pushover message."""

import json
from datetime import datetime
from pathlib import Path

import pytest

from settings_page.results_form import apply_results
from settings_page.results_page import results_page
from updater import race_watcher
from utils import race_results
from utils.race_results import WEEKENDS, clean, search_status

RACE_DAY = datetime(2027, 1, 8, 9, 0)
KEY = "some runner|wdw-2027|10k"


@pytest.fixture
def board(tmp_path, monkeypatch):
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"pushover": {"user_key": "u1234567890", "app_token": "a1234567890"}}))
    data = {"notify": True, "runners": [{"name": "Some Runner", "weekends": {"wdw-2027": {"races": ["5k", "10k"]}}}]}
    (tmp_path / "race_results.json").write_text(json.dumps(data))
    monkeypatch.setattr(race_watcher, "load_config", lambda path: json.loads(Path(path).read_text()))
    return str(config)


def _saved(config):
    return race_results.load_results(config.replace("config.json", "race_results.json"))


def _fetch(found=None, people=None):
    def fetch(data, today, weekends, choices):
        assert [[r[0] for r in w["races"]] for w in weekends] == [["10k"]], "only today's ticked race"
        if people:
            choices[KEY] = people
        return found or {}, []

    return fetch


@pytest.mark.parametrize("now", [datetime(2027, 1, 8, 5, 0), datetime(2027, 1, 9, 9, 0)])
def test_nothing_is_looked_up_early_or_on_another_day(board, monkeypatch, now):
    monkeypatch.setattr(race_watcher, "fetch_results", lambda *a: pytest.fail("no lookup"))
    race_watcher.check(board, now)


def test_a_found_time_is_saved(board, monkeypatch):
    monkeypatch.setattr(race_watcher, "fetch_results", _fetch(found={KEY: {"time": "1:00:00"}}))
    sent = []
    race_watcher.check(board, RACE_DAY, send=lambda keys, title, message: sent.append(message))
    assert _saved(board)["results"][KEY]["time"] == "1:00:00"
    assert sent == ["Some Runner's 10K time is in: 1:00:00"]


def test_several_matches_send_one_message_and_a_failed_send_is_tried_again(board, monkeypatch):
    monkeypatch.setattr(race_watcher, "fetch_results", _fetch(people=[{}, {}]))

    def down(*args):
        raise OSError("offline")

    race_watcher.check(board, RACE_DAY, send=down)
    assert _saved(board)["notified"] == []
    sent = []
    for _ in range(2):
        race_watcher.check(board, RACE_DAY, send=lambda keys, title, message: sent.append(message))
    assert len(sent) == 1 and "2 runners match Some Runner for the 10K" in sent[0] and "/results" in sent[0]


def test_no_message_when_the_button_is_off(board, monkeypatch):
    monkeypatch.setattr(race_watcher, "fetch_results", _fetch(people=[{}, {}]))
    off, _ = apply_results(
        _saved(board),
        {"name_0": ["Some Runner"], "on_0_wdw-2027": ["1"], "race_0_wdw-2027_10k": ["1"], "action": ["notify_off"]},
    )
    assert off["notify"] is False
    with open(board.replace("config.json", "race_results.json"), "w") as f:
        json.dump(off, f)
    race_watcher.check(board, RACE_DAY, send=lambda *a: pytest.fail("turned off"))


def test_the_button_is_off_until_pushover_is_set_up():
    empty = race_results.clean({})
    assert 'value="notify_on" disabled' in results_page(empty)
    assert 'aria-checked="false" aria-labelledby="notify-label" name="action" value="notify_on">' in results_page(
        empty, pushover=True
    )
    assert 'aria-checked="true" aria-labelledby="notify-label" name="action" value="notify_off">' in results_page(
        empty | {"notify": True}, pushover=True
    )


def test_a_failing_check_does_not_end_the_thread(monkeypatch):
    calls = []
    monkeypatch.setattr(race_watcher, "check", lambda: 1 / 0)

    def wait(seconds):
        calls.append(seconds)
        if len(calls) == 2:
            raise SystemExit

    with pytest.raises(SystemExit):
        race_watcher.watch(wait)
    assert calls == [900, 900]


def test_the_search_can_be_switched_off(board, monkeypatch):
    path = Path(board.replace("config.json", "race_results.json"))
    path.write_text(json.dumps(json.loads(path.read_text()) | {"auto": False}))
    monkeypatch.setattr(race_watcher, "fetch_results", lambda *a: pytest.fail("looked anyway"))
    race_watcher.check(board, datetime(2027, 1, 8, 9, 0))


def test_the_switch_saves_the_search_setting():
    data = clean({})
    assert data["auto"] is True
    off, _ = apply_results(data, {"action": ["auto_off"]})
    assert off["auto"] is False
    assert apply_results(off, {"action": ["auto_on"]})[0]["auto"] is True
    assert apply_results(off, {"action": ["save"]})[0]["auto"] is False


@pytest.mark.parametrize(
    "now, results, kind, said",
    [
        (datetime(2027, 1, 6, 9), {}, "idle", "Next search: Fri Jan 8 from 6 AM (Marathon Weekend 2027 10K)."),
        (datetime(2027, 1, 8, 5), {}, "idle", "Searching starts at 6 AM today."),
        (datetime(2027, 1, 8, 9), {}, "searching", "Searching: 0 of 1 found today. Last checked 8:45 AM."),
        (datetime(2027, 1, 8, 9), {"10k"}, "done", "All of today's times are found."),
        (datetime(2027, 1, 9, 9), {}, "idle", "1 time is still missing. Press Fetch times to look."),
        (datetime(2027, 1, 9, 9), {"10k"}, "done", "All races found."),
    ],
)
def test_the_page_says_what_the_search_is_doing(now, results, kind, said):
    data = clean(
        {
            "runners": [{"name": "Some Runner", "weekends": {"wdw-2027": {"races": ["10k"]}}}],
            "results": {f"some runner|wdw-2027|{race}": {"time": "51:15"} for race in results},
            "checked": "2027-01-08T08:45",
        }
    )
    assert search_status(data, WEEKENDS, now) == (kind, said)


def test_a_look_that_finds_nothing_is_still_recorded(board, monkeypatch):
    monkeypatch.setattr(race_watcher, "fetch_results", _fetch())
    race_watcher.check(board, RACE_DAY)
    assert _saved(board)["checked"] == "2027-01-08T09:00"

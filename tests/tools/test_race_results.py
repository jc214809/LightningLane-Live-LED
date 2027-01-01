"""tools/race_results.py against a faked Track Shack."""

import logging

from tools import race_results

RACES = [
    {"id": "a 5k", "name": "5K", "date": "2026-10-23", "weekendCode": "wd", "weekendYear": "2026"},
    {"id": "broken", "name": "10K", "date": "2026-10-24", "weekendCode": "wd", "weekendYear": "2026"},
    {"id": "other", "name": "Old 5K", "date": "2025-10-23", "weekendCode": "wd", "weekendYear": "2025"},
    {"name": "no id", "weekendCode": "wd", "weekendYear": "2026"},
]


def _fake(path, **query):
    if path == "/api/directory":
        return RACES
    if path == "/api/results/broken":
        return {"unexpected": True}
    assert path == "/api/results/a%205k"
    return {"rows": [{"name": query["q"], "net": "30:00"}]}


def test_main_lists_the_years_matches_and_carries_on_past_a_bad_race(monkeypatch, caplog):
    monkeypatch.setattr(race_results, "get", _fake)
    with caplog.at_level(logging.INFO):
        assert race_results.main(["Some Runner", "--year", "2026"]) == 0
    assert "== 5K (2026-10-23): 1 match" in caplog.text and "30:00" in caplog.text
    assert "10K: couldn't read its results" in caplog.text
    assert "Old 5K" not in caplog.text


def test_main_looks_up_each_runner(monkeypatch, caplog):
    monkeypatch.setattr(race_results, "get", _fake)
    with caplog.at_level(logging.INFO):
        assert race_results.main(["First Runner", "Second Runner", "--year", "2026"]) == 0
    assert '"name": "First Runner"' in caplog.text and '"name": "Second Runner"' in caplog.text


def test_main_says_when_no_races_are_listed(monkeypatch, caplog):
    monkeypatch.setattr(race_results, "get", lambda path, **query: [])
    with caplog.at_level(logging.INFO):
        assert race_results.main(["1", "--year", "2030"]) == 0
    assert "No races listed" in caplog.text


def test_main_fails_cleanly_when_the_site_is_unreachable(monkeypatch, caplog):
    def down(path, **query):
        raise OSError("offline")

    monkeypatch.setattr(race_results, "get", down)
    assert race_results.main(["1", "--year", "2026"]) == 1
    assert "Couldn't reach" in caplog.text

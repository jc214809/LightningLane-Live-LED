"""The Race results page: the saved file, the form, the lookup (with a faked Track Shack) and the HTML."""

from datetime import date

import pytest

from api import trackshack
from settings_page import results_page
from settings_page.results_form import apply_results
from utils import race_results

EMPTY = race_results.clean({})
TICKED = {"name_0": ["Some Runner"], "race_0_wd-2026_5k": ["1"], "race_0_wdw-2027_marathon": ["1"]}
KEY = "some runner|wd-2026|5k"


def _data(**form):
    data, problems = apply_results(EMPTY, {**TICKED, **{k: [v] for k, v in form.items()}})
    assert not problems
    return data


def test_the_file_survives_being_missing_broken_or_odd(tmp_path):
    path = tmp_path / "race_results.json"
    assert race_results.load_results(str(path)) == EMPTY
    path.write_text("{not json")
    assert race_results.load_results(str(path)) == EMPTY
    odd = {"days": True, "runners": [3, {"name": " "}], "results": {"a": 1}}
    assert race_results.clean(odd) == EMPTY


def test_the_form_keeps_ticks_and_days_and_refuses_bad_days():
    data = _data(days="10")
    assert data["days"] == 10
    assert data["runners"][0]["weekends"]["wd-2026"] == {"bib": "", "races": ["5k"]}
    assert apply_results(EMPTY, {"days": ["0"]})[1]


def test_a_changed_bib_or_a_removed_runner_drops_saved_times():
    data = _data() | {"results": {KEY: {"time": "30:00"}}}
    same = {k: v for k, v in TICKED.items()}
    assert KEY in apply_results(data, same)[0]["results"]
    assert KEY not in apply_results(data, same | {"bib_0_wd-2026": ["7"]})[0]["results"]
    assert apply_results(data, {})[0]["results"] == {}


def _site(rows):
    def get(path, **query):
        if path == "/api/directory":
            same = {"weekendCode": query["code"], "weekendYear": str(query["year"])}
            return [same | {"id": "a 5k", "date": "2026-10-23"}]
        assert path == "/api/results/a%205k", "only a ticked race that has been run is asked for"
        return {"rows": rows}

    return get


def test_fetch_asks_only_for_run_unsaved_races(monkeypatch):
    monkeypatch.setattr(trackshack, "get", _site([{"name": "SOME RUNNER", "net": "30:00", "bib": "7"}]))
    found, messages = trackshack.fetch_results(_data(), date(2027, 1, 1))
    assert found[KEY]["time"] == "30:00"
    assert any("not run yet" in m for m in messages)
    saved = _data() | {"results": found}
    monkeypatch.setattr(trackshack, "get", lambda *a, **k: pytest.fail("a saved time is not fetched again"))
    assert trackshack.fetch_results(saved, date(2027, 1, 1))[0] == {}


@pytest.mark.parametrize(
    "rows, said",
    [
        ([{"name": "Some Runner", "net": "1"}] * 2, "bib"),
        ([{"name": "Some Runnerson", "net": "1"}], "no time"),
        (None, "couldn't read"),
    ],
)
def test_fetch_saves_nothing_it_isnt_sure_of(monkeypatch, rows, said):
    monkeypatch.setattr(trackshack, "get", _site(rows))
    found, messages = trackshack.fetch_results(_data(), date(2027, 1, 1))
    assert found == {} and any(said in m for m in messages)


def test_fetch_says_when_the_site_is_down(monkeypatch):
    def down(*args, **kwargs):
        raise OSError("offline")

    monkeypatch.setattr(trackshack, "get", down)
    assert "couldn't reach" in " ".join(trackshack.fetch_results(_data(), date(2027, 1, 1))[1])


def test_the_page_shows_runners_times_and_a_blank_row_escaped():
    data = _data() | {"results": {KEY: {"time": "30:00"}}}
    data["runners"][0]["name"] = "Some <Runner>"
    data["results"] = {"some <runner>|wd-2026|5k": {"time": "30:00"}}
    html = results_page.results_page(data, messages=["<b>"], saved=True)
    assert "Some &lt;Runner&gt;" in html and "30:00" in html and "&lt;b&gt;" in html
    assert 'name="name_1"' in html and 'value="fetch"' in html

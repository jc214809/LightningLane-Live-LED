"""The Race results page: the saved file, the form, the lookup (with a faked Track Shack) and the HTML."""

import json
import re
from datetime import date

import pytest

from api import trackshack
from settings_page import results_page, results_routes, results_view
from settings_page.results_form import apply_results
from utils import race_results

EMPTY = race_results.clean({})
TICKED = {
    "name_0": ["Some Runner"],
    "on_0_wd-2026": ["1"],
    "race_0_wd-2026_5k": ["1"],
    "on_0_wdw-2027": ["1"],
    "race_0_wdw-2027_marathon": ["1"],
}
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
    assert data["runners"][0]["weekends"]["wd-2026"] == {"races": ["5k"], "bibs": {}}
    assert apply_results(EMPTY, {"days": ["0"]})[1]


def test_a_changed_bib_or_a_removed_runner_drops_saved_times():
    data = _data() | {"results": {KEY: {"time": "30:00"}}}
    same = {k: v for k, v in TICKED.items()}
    assert KEY in apply_results(data, same)[0]["results"]
    assert KEY not in apply_results(data, same | {"bib_0_wd-2026_5k": ["7"]})[0]["results"]
    assert KEY in apply_results(data, same | {"bib_0_wd-2026_10k": ["7"]})[0]["results"], "another race's bib"
    assert apply_results(data, {})[0]["results"] == {}


def _site(rows):
    def get(path, **query):
        if path == "/api/directory":
            same = {"weekendCode": query["code"], "weekendYear": str(query["year"])}
            return [same | {"id": "a 5k", "date": "2026-10-23"}]
        assert path == "/api/results/a%205k", "only a ticked race that has been run is asked for"
        return {"rows": rows, "total": 647 if query.get("division") else 18705}

    return get


def test_fetch_asks_only_for_run_unsaved_races(monkeypatch):
    monkeypatch.setattr(trackshack, "get", _site([{"name": "SOME RUNNER", "net": "30:00", "bib": "7"}]))
    found, messages = trackshack.fetch_results(_data(), date(2027, 1, 1))
    assert found[KEY]["time"] == "30:00"
    assert messages == [], "a race still to come is skipped without a word"
    saved = _data() | {"results": found}
    monkeypatch.setattr(trackshack, "get", lambda *a, **k: pytest.fail("a saved time is not fetched again"))
    assert trackshack.fetch_results(saved, date(2027, 1, 1))[0] == {}


@pytest.mark.parametrize(
    "rows, said",
    [
        ([{"name": "Some Runner", "net": "1"}] * 2, "pick yours"),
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


def test_a_switched_off_weekend_drops_its_races_and_a_removed_runner_goes():
    off = {k: v for k, v in TICKED.items() if k != "on_0_wd-2026"}
    assert "wd-2026" not in apply_results(EMPTY, off)[0]["runners"][0]["weekends"]
    assert apply_results(EMPTY, TICKED | {"remove_0": ["1"]})[0]["runners"] == []


def test_everything_found_is_kept_and_shown_oldest_first(monkeypatch):
    row = {"name": "Some Runner", "net": "30:00", "clock": "31:00", "bib": "7", "place": 12, "divisionPlace": 3}
    row |= {"division": "**OPEN <A>**", "splits": [{"label": "3 Mile", "time": "29:00"}, "junk"]}
    monkeypatch.setattr(trackshack, "get", _site([row]))
    data = _data()
    data["results"] = trackshack.fetch_results(data, date(2027, 1, 1))[0]
    html = results_page.results_page(data)
    for shown in (
        "30:00",
        "31:00",
        "9:39",  # pace
        "<small>Overall</small><b>12</b>of 18,705",
        "<small>Division</small><b>3</b>of 647",
        "<small>Pace</small><b>9:39</b>per mile",
        "Faster than all runners",
        "<summary>Splits</summary>",
        '<div class="band">Bib 7</div>',
        '<p class="race-day">5K \u00b7 Fri, Oct 23</p>',
        '<p class="division">OPEN &lt;A&gt;</p>',
        "<dt>3 Mile</dt><dd>29:00</dd>",
        "Fri, Oct 23",
        "About these numbers",
    ):
        assert shown in html
    cards = html[html.index('id="runners"') :]  # the race-day status above them names a weekend too
    assert cards.index("Wine &amp; Dine 2026") < cards.index("Marathon Weekend 2027")


def test_a_found_bib_fills_its_box_and_saving_it_back_keeps_the_time():
    data = _data() | {"results": {KEY: {"time": "30:00", "bib": "99"}}}
    assert 'name="bib_0_wd-2026_5k" value="99"' in results_page.results_page(data)
    new, _ = apply_results(data, TICKED | {"bib_0_wd-2026_5k": ["99"]})
    assert KEY in new["results"] and new["runners"][0]["weekends"]["wd-2026"]["bibs"] == {"5k": "99"}
    assert KEY not in apply_results(data, TICKED | {"bib_0_wd-2026_5k": ["5"]})[0]["results"]


def test_a_runner_added_in_the_browser_is_saved():
    html = results_page.results_page(_data(), today=date(2027, 1, 1))
    # The new card, and the weekend "Add a weekend" puts in it.
    template = "".join(
        html.split(f"<template {which}>")[1].split("</template>")[0]
        for which in ('id="runner-template"', 'data-weekend="wdw-2027"')
    )
    names = [n.replace("_N", "_1") for n in re.findall(r'name="([^"]+)"', template)]  # as results.js renames them
    added = {"name_1": ["Second Runner"], "on_1_wdw-2027": ["1"], "race_1_wdw-2027_10k": ["1"]}
    assert set(added) <= set(names)
    runners = apply_results(EMPTY, TICKED | added)[0]["runners"]
    assert [r["name"] for r in runners] == ["Some Runner", "Second Runner"]


def _listing(path, **query):
    if path == "/api/weekends":
        return [
            {"code": "wdw", "year": "2019", "name": "WDW Marathon Weekend"},
            {"code": "dl", "year": "2015", "name": "Disneyland Half Marathon Weekend"},
            {"code": "no", "year": "2000", "name": "No races"},
        ]
    row = {"weekendCode": "wdw", "weekendYear": "2019", "name": "x"}
    return [
        row | {"date": "2019-01-13", "distance": "Marathon"},
        row | {"date": "2019-01-12", "distance": "Half Marathon"},
        row | {"date": "2019-01-11", "distance": "10K"},
        row | {"date": "2019-01-10", "distance": "10K"},
        row | {"date": "soon", "distance": "5K"},
        {"weekendCode": "dl", "weekendYear": "2015", "date": "2015-09-06", "distance": "Half Marathon"},
    ]


def test_the_weekends_come_from_track_shacks_own_list_and_are_kept(monkeypatch, tmp_path):
    monkeypatch.setattr(trackshack, "get", _listing)
    path = str(tmp_path / "race_weekends.json")
    weekends = results_routes.current_weekends(path, str(tmp_path / "config.json"), now=1e9)
    assert [w["key"] for w in weekends] == ["dl-2015", "wdw-2019"]
    assert [r[0] for r in weekends[1]["races"]] == ["10k", "10k-2019-01-11", "half", "marathon"]
    assert weekends[1]["name"] == "Marathon Weekend 2019"
    monkeypatch.setattr(trackshack, "get", lambda *a, **k: pytest.fail("a fresh list is not downloaded again"))
    assert results_routes.current_weekends(path, "", now=1e9 + 60) == weekends


def test_the_built_in_weekends_stand_in_when_the_list_cant_be_had(monkeypatch, tmp_path):
    def down(*args, **kwargs):
        raise OSError("offline")

    monkeypatch.setattr(trackshack, "get", down)
    path = str(tmp_path / "race_weekends.json")
    assert results_routes.current_weekends(path, "", now=1e9) == race_results.WEEKENDS


def test_a_card_offers_old_weekends_in_a_list_and_adds_the_one_picked():
    runner = {"name": "Some Runner", "weekends": {}}
    html = results_page.results_page(EMPTY | {"runners": [runner]}, today=date(2027, 1, 1))
    card = html.split('<template id="runner-template">')[0]
    card = card.split("<noscript>")[0]  # the spare blank card for a browser without the script comes after
    assert 'data-key="wdw-2027"' not in card and 'data-key="wd-2026"' not in card, "only a runner's own weekends"
    assert '<option value="wd-2026">' in card and '<template data-weekend="wd-2026">' in html
    new, _ = apply_results(EMPTY, {"name_0": ["Some Runner"], "add_0": ["wd-2026"]})
    assert new["runners"][0]["weekends"] == {"wd-2026": {"races": [], "bibs": {}}}


def test_a_weekend_the_list_no_longer_has_is_kept():
    gone = {"races": ["5k"], "bibs": {}}
    data = _data()
    data["runners"][0]["weekends"]["pr-1999"] = gone
    assert apply_results(data, TICKED)[0]["runners"][0]["weekends"]["pr-1999"] == gone


def test_any_weekend_can_be_removed_and_a_new_card_starts_with_none():
    html = results_page.results_page(_data(), today=date(2027, 1, 1))
    card = html.split('<template id="runner-template">')[0]
    assert 'aria-label="Remove Wine &amp; Dine 2026"' in card and "Remove Marathon Weekend 2027" in card
    new = results_page.results_page(EMPTY, today=date(2027, 1, 1)).split('<template id="runner-template">')[0]
    assert 'data-key="' not in new and '<option value="wdw-2027">' in new


def test_unticking_a_race_or_its_weekend_clears_what_was_found():
    data = _data() | {"results": {KEY: {"time": "30:00"}}}
    unticked = {k: v for k, v in TICKED.items() if k != "race_0_wd-2026_5k"}
    assert apply_results(data, unticked)[0]["results"] == {}
    off = {k: v for k, v in TICKED.items() if k != "on_0_wd-2026"}
    assert apply_results(data, off)[0]["results"] == {}


def test_several_matches_are_listed_to_pick_from_and_the_pick_is_looked_up(monkeypatch):
    rows = [
        {"name": "Some Runner", "net": "30:00", "bib": "7", "city": "Town <A>", "division": "**OPEN**"},
        {"name": "Some Runner", "net": "40:00", "bib": "8"},
    ]
    monkeypatch.setattr(trackshack, "get", _site(rows))
    data, choices = _data(), {}
    assert trackshack.fetch_results(data, date(2027, 1, 1), choices=choices)[0] == {}
    assert [p["bib"] for p in choices[KEY]] == ["7", "8"]
    html = results_page.results_page(data, choices=choices, today=date(2027, 1, 1))
    assert 'name="pick_0_wd-2026_5k" value="8"' in html and "Town &lt;A&gt;" in html
    assert html.index('class="enter"') < html.index('class="person"'), "Enter must not pick a person"
    picked = apply_results(data, TICKED | {"pick_0_wd-2026_5k": ["8"]})[0]
    assert trackshack.fetch_results(picked, date(2027, 1, 1))[0][KEY]["time"] == "40:00"


def test_a_race_the_kept_list_has_an_id_for_needs_no_directory_download(monkeypatch, tmp_path):
    site = _site([{"name": "Some Runner", "net": "30:00"}])

    def get(path, **query):
        assert path != "/api/directory", "the id is already kept"
        return site(path, **query)

    monkeypatch.setattr(trackshack, "get", get)
    weekend = race_results.WEEKENDS[0] | {"ids": {"2026-10-23": "a 5k"}}
    assert trackshack.fetch_results(_data(), date(2027, 1, 1), (weekend,))[0][KEY]["time"] == "30:00"
    path = tmp_path / "race_weekends.json"
    path.write_text(json.dumps({"fetched": 5, "weekends": race_results.weekends_to_json((weekend,))}))
    assert race_results.load_weekends(str(path))[0][0]["ids"] == weekend["ids"]


def test_a_saved_runner_shows_results_and_a_new_one_starts_in_edit():
    html = results_page.results_page(_data(), today=date(2027, 1, 1)).split("<noscript>")[0]
    assert '<input type="checkbox" class="editing">' in html and "No time yet" in html
    assert ">Coming up<" in html and ">9 days<" in html and "Marathon Sun" in html, (
        "a weekend not started is one countdown bib"
    )
    assert '<input type="checkbox" class="editing" checked>' in results_page.results_page(EMPTY)


def test_a_bib_with_numbers_missing_has_no_graph_and_says_unknown():
    html = results_view._found_bib(("5k", "5K", date(2026, 10, 23)), {"time": "30:00", "place": 5, "finishers": None})
    assert "Faster than" not in html and "<small>Overall</small><b>5</b></span>" in html
    assert f"<small>Division</small><b>{results_view.NONE}</b></span>" in html


def test_an_award_divisions_finishers_are_counted_by_the_sites_own_spelling(monkeypatch):
    # Track Shack wraps award divisions in asterisks and counts nobody in them without.
    asked = []
    row = {"name": "Some Runner", "net": "30:00", "bib": "7", "place": 1, "division": "****MEN -- OPEN****"}

    def get(path, **query):
        if path == "/api/directory":
            return [{"weekendCode": "wd", "weekendYear": 2026, "id": "r1", "date": "2026-10-23"}]
        asked.append(query.get("division"))
        return {"rows": [row], "total": 3}

    monkeypatch.setattr(trackshack, "get", get)
    found, _ = trackshack.fetch_results(_data(runner0_name="Some Runner", runner0_wd_2026=["5k"]), date(2026, 10, 23))
    (result,) = found.values()
    assert "****MEN -- OPEN****" in asked
    assert result["division"] == "MEN -- OPEN" and result["division_finishers"] == 3

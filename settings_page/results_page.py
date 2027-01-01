"""The Race results page (/results): who to follow, the weekends and races each one ran, and the times found. Its
own page and form, saved to race_results.json (results_form.apply_results). No restart: the file is read when
needed. The page works without results.js, which adds and removes runner cards in place."""

import os
from datetime import date
from html import escape

from settings_page.page import _attr, _notice, _section, _topbar, document, icon, notices
from settings_page.page_script import FORM_FETCH
from settings_page.results_form import MAX_RUNNERS
from settings_page.results_view import COLOURS, _date, _dates, view
from utils.race_results import MAX_DAYS, WEEKENDS, result_key

_HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(_HERE, "results.css"), encoding="utf-8") as _f:
    STYLE = _f.read()
with open(os.path.join(_HERE, "results.js"), encoding="utf-8") as _f:
    SCRIPT = "{\n" + FORM_FETCH + _f.read() + "}\n"


def _race(i, key, info, ticked, bib):
    race, label, day = info  # one of a weekend's "races"
    checked = " checked" if ticked else ""
    return (
        f'<div class="race-row {COLOURS.get(race.split("-2")[0], "dx")}"><label class="race">'
        f'<input type="checkbox" name="race_{i}_{key}_{race}" value="1"{checked}><span>{escape(label)}</span></label>'
        f'<span class="race-date">{_date(day)}</span>'
        f'<label class="bib">Bib <input type="text" aria-label="Bib number" name="bib_{i}_{key}_{race}" '
        f'value="{_attr(bib)}" inputmode="numeric" maxlength="12" placeholder="Bib"></label></div>'
    )


def _weekend(i, weekend, runner, results):
    key = weekend["key"]
    entry = runner["weekends"].get(key)
    checked = " checked" if entry is not None else ""
    entry = entry or {"races": [], "bibs": {}}
    races = []
    for info in weekend["races"]:
        saved = results.get(result_key(runner["name"], key, info[0])) if runner["name"] else None
        bib = entry["bibs"].get(info[0], "") or str((saved or {}).get("bib") or "")  # a found bib fills the box
        races.append(_race(i, key, info, info[0] in entry["races"], bib))
    remove = (
        f'<button type="button" class="drop-weekend" aria-label="Remove {escape(weekend["name"])}">'
        f"{icon('x')}<span>Remove</span></button>"
    )
    return (
        f'<div class="weekend" data-key="{key}" data-start="{weekend["races"][0][2].isoformat()}">'
        f'<div class="weekend-top"><label class="weekend-head"><input type="checkbox" class="switch weekend-on" '
        f'name="on_{i}_{key}" value="1"{checked}><span>{escape(weekend["name"])}'
        f'<span class="weekend-dates">{_dates(weekend)}</span></span></label>{remove}</div>'
        f'<div class="weekend-body"><div class="races">{"".join(races)}</div></div></div>'
    )


def _adder(i, weekends):
    options = "".join(f'<option value="{w["key"]}">{escape(w["name"])}</option>' for w in reversed(weekends))
    return (
        f'<label class="add-weekend"><span class="mini">Add a weekend</span><select name="add_{i}">'
        f'<option value="">Choose one\u2026</option>{options}</select></label>'
    )


def _runner(i, runner, results, weekends, today, choices):
    """A runner's card: their results, and behind Edit the name, weekends and races. A new card starts in Edit with no
    weekends: they're picked under "Add a weekend". The Edit box is CSS only, and Done saves the page."""
    name = runner["name"]
    shown = [w for w in weekends if w["key"] in runner["weekends"]]
    return (
        f'<section class="card runner" data-index="{i}"><div class="runner-head">'
        f"<h2>{escape(name) if name else 'New runner'}</h2>"
        f'<label class="edit-toggle"><input type="checkbox" class="editing"{"" if name else " checked"}>'
        '<span>Edit</span></label><button type="submit" name="action" value="save" class="primary done">Done</button>'
        "</div>"
        + (f'<div class="view">{view(i, runner, results, weekends, today, choices)}</div>' if name else "")
        + '<div class="edit"><div class="who">'
        f'<label class="runner-name"><span class="mini">Runner\'s name, as registered</span><input type="text" '
        f'name="name_{i}" value="{_attr(name)}" maxlength="60" autocomplete="off" placeholder="First Last"></label>'
        f'<label class="remove-runner"><input type="checkbox" name="remove_{i}" value="1">{icon("x")}'
        "<span>Remove runner</span></label></div>"
        '<div class="weekends">'
        + "".join(_weekend(i, w, runner, results) for w in shown)
        + _adder(i, weekends)
        + "</div></div></section>"
    )


def _notify(on, ready):
    """The race-day notifications: what the board does on race day, and the button. ready: Pushover is set up,
    without which there's nothing to turn on."""
    action, label = ("notify_off", "Turn off race notifications") if on else ("notify_on", "Enable race notifications")
    state = ('<span class="pill ok">On</span>' if on else '<span class="pill">Off</span>') if ready else ""
    needs = "" if ready else '<span class="hint">Needs Pushover: <a href="/#phone">set it up</a> first.</span>'
    return (
        f'<div class="notify"><h3>Race day notifications {state}</h3>'
        "<p>On a race day the board looks for your ticked races by itself, every 15 minutes from 6 AM, and saves "
        "each time once it's posted. That happens with or without notifications.</p>"
        "<p>Turn notifications on to get a Pushover message on your phone <strong>when a time is posted</strong>, "
        "and when <strong>more than one runner has your name</strong>, so you can open this page and pick "
        "yourself.</p>"
        f'<button type="submit" class="secondary" name="action" value="{action}"{"" if ready else " disabled"}>'
        f"{label}</button>{needs}</div>"
    )


def _weekend_templates(weekends):
    """One blank copy of each weekend, for the script to add to a card."""
    blank = {"name": "", "weekends": {}}
    return "".join(f'<template data-weekend="{w["key"]}">{_weekend("N", w, blank, {})}</template>' for w in weekends)


def results_page(  # noqa: PLR0913
    data,
    problems=(),
    messages=(),
    saved=False,
    board=None,
    hotspot=None,
    weekends=WEEKENDS,
    today=None,
    choices=None,
    pushover=False,
):
    """The page, filled from race_results.json (data). messages: what a Fetch found or couldn't. weekends: the list
    on offer, oldest first (utils.race_results.load_weekends)."""
    today = today or date.today()
    blank = {"name": "", "weekends": {}}
    shown = data["runners"][:MAX_RUNNERS] or [blank]
    # Without the script there's no Add button, so a spare blank card stands in for it.
    spare = (
        f"<noscript>{_runner(len(shown), blank, {}, weekends, today, {})}</noscript>"
        if len(shown) < MAX_RUNNERS
        else ""
    )
    cards = "".join(_runner(i, r, data["results"], weekends, today, choices or {}) for i, r in enumerate(shown))
    how_long = _section(
        "results",
        "Race results",
        "Each runner's times. Press Edit to pick their races; a bib number is only needed when a name matches more "
        "than one person.",
        f'<div class="days"><label>Show on the board for <input type="number" name="days" '
        f'value="{data["days"]}" min="1" max="{MAX_DAYS}"> days</label>'
        '<button type="submit" class="secondary save-days" name="action" value="save">Save</button></div>'
        + _notify(data["notify"], pushover),
        "runner",
    )
    said = _notice("good", "<strong>Saved.</strong>") if saved and not messages else ""
    if messages:
        said += _notice("good", "<br>".join(escape(m) for m in messages))
    body = (
        _topbar(board, None, sign_out=not hotspot)
        + '<div class="shell"><nav class="toc" aria-label="Sections">'
        + f'<a href="/">{icon("chevron")}Back to settings</a></nav><main>'
        + '<p class="back"><a href="/">Back to settings</a></p>'
        + f'<div class="toasts" role="status">{notices(problems)}{said}</div>'
        + '<form method="post" action="/results" id="results-form">'
        # Enter in a text box presses a form's first button: this one, not a "This is me" further down.
        + '<button type="submit" name="action" value="fetch" class="enter" tabindex="-1" aria-hidden="true"></button>'
        + f'<div class="stack">{how_long}<div class="stack" id="runners">{cards}{spare}</div></div>'
        + '<p class="add-row-runner"><button type="button" class="secondary js-only" id="add-runner" '
        + f'data-max="{MAX_RUNNERS}" hidden>+ Add runner</button></p>'
        + f'<template id="runner-template">{_runner("N", blank, {}, weekends, today, {})}</template>'
        + _weekend_templates(weekends)
        + '<div class="savebar"><div class="savebar-in"><div class="status"><span class="dot"></span>'
        + "<span>Times are saved once found</span></div>"
        + '<button type="submit" class="primary" name="action" value="fetch">Fetch times</button>'
        + "</div></div></form></main></div>"
    )
    return document("Race results", body, SCRIPT, style=STYLE, board=board)

"""The Parks card: the parks the board cycles through, as chips in order, with the landmark each plays before."""

from html import escape

from settings_page.form import WDW_PARKS
from settings_page.markup import (
    _attr,
    _field,
    _input,
    _json_for_script,
    _section,
    _switch,
    _switch_input,
    icon,
    landmark_src,
    landmarks,
    sub_dict,
)
from utils.config import RIDE_DOWN_FULL_SCREENS, RIDE_DOWN_STRIPS


def _park_chip(name, unknown=False):
    """One chosen park: posted as "park" in page order. The X is a checkbox, so removing works
    without the script; the arrow (script only) moves it one place earlier."""
    label = _attr(name)
    title = ' title="Not a ThemeParks.wiki park name"' if unknown else ""
    # The landmark the board plays before this park; the script fills it in for a park added on the page.
    src = landmark_src(name) if name else None
    scene = (
        f'<span class="led"><img class="park-landmark" src="{src or ""}" alt="" width="64" height="32"'
        f'{"" if src else " hidden"}><span class="noland"{" hidden" if src else ""}>Title only</span></span>'
    )
    return (
        f'<li class="park-chip{" unknown" if unknown else ""}"{title}><input type="hidden" name="park" value="{label}">'
        f'{scene}<span class="park-name">{escape(name)}</span>'
        f'<button type="button" class="chip-btn js-only" hidden aria-label="Move earlier: {label}">{icon("left")}</button>'
        f'<label class="chip-x" title="Remove"><input type="checkbox" name="park_remove" value="{label}" '
        f'aria-label="Remove {label}">{icon("x")}</label></li>'
    )


# What each ride-down screen does, beside its GIF (tools/build_ride_down_gifs.py records them).
RIDE_SCREEN_NOTES = {
    "lights_out": "The ride's screen flickers off, then its name comes back with DOWN.",
    "news_desk": "Doors slam shut on Breaking News, over a ticker.",
    "station_board": "Split flaps rattle into the ride's name and DOWN.",
    "extra_edition": "A newspaper spins in and gets a DOWN stamp.",
    "monorail": "A train drives the news along the bottom.",
    "news_crawl": "A sports-style ticker, in each park's colour.",
}


def _ride_screen_row(name, label, on):
    """One screen: what it looks like, what it does, and its switch."""
    field, picture = f"ride_screen_{name}", f"/static/ride-down-{name.replace('_', '-')}.gif"
    return (
        f'<div class="ride-screen"><span class="led"><img src="{picture}" alt="" width="64" height="32" loading="lazy">'
        f'</span><span class="ride-screen-text"><label for="{field}">{escape(label)}</label>'
        f'<span class="hint">{escape(RIDE_SCREEN_NOTES[name])}</span></span>{_switch_input(field, on)}</div>'
    )


def _ride_alerts_group(config):
    """The Ride-down alerts switch and its screens as one box (they are one setting): a switch for each screen, all on unless
    config.json says otherwise. The screens show only while the alerts are on."""
    saved = sub_dict(config, "ride_down_screens")
    main = _switch(
        "ride_down_alerts",
        "Ride-down alerts",
        config.get("ride_down_alerts", True) is not False,
        "When a ride goes down, the board says so with one of these, picked at random. When several go down at "
        "once, the Monorail or Ticker carries them together, if on.",
    )
    screens = "".join(
        _ride_screen_row(n, label, saved.get(n) is not False)
        for n, label in {**RIDE_DOWN_FULL_SCREENS, **RIDE_DOWN_STRIPS}.items()
    )
    return (
        f'<div class="ride-group">{main}<div class="ride-screens">'
        f'<input type="hidden" name="ride_screens_shown" value="1">{screens}</div></div>'
    )


def parks_card(config, park_names):
    """park_names: [(name, destination)] for the picker's suggestions, [] when the list hasn't loaded."""
    parks = config.get("parks") if isinstance(config.get("parks"), list) else list(WDW_PARKS)
    known = {name.lower() for name, _ in park_names}
    chips = "".join(_park_chip(p, bool(known) and p.lower() not in known) for p in parks if isinstance(p, str))
    suggestions = "".join(f'<option value="{_attr(n)}">{escape(d)}</option>' for n, d in park_names)
    add_input = _input(
        "park_add",
        extra=' list="park-names" autocomplete="off" placeholder="Start typing a park" aria-describedby="park-error"',
    )
    add = (
        f'<div class="add-row">{add_input}'
        f'<button type="button" class="secondary js-only" id="park-add-btn" hidden>{icon("plus")}Add</button></div>'
        f'<datalist id="park-names">{suggestions}</datalist>'
        '<p class="field-error" id="park-error" role="alert" hidden></p>'
    )
    return _section(
        "parks",
        "Parks",
        "Which parks the board cycles through, in this order, with the landmark it plays before each one.",
        (
            f'<ol class="park-chips" id="park-chips" aria-label="Parks, in order">{chips}</ol>'
            + f'<template id="park-chip">{_park_chip("")}</template>'
            + f'<script type="application/json" id="park-scenes">{_json_for_script(landmarks())}</script>'
            + _field(
                "park_add",
                "Add a park",
                add,
                "Any park on ThemeParks.wiki: start typing and pick it from the list. It goes on the end; "
                "the arrow moves a park earlier."
                if park_names
                else "The list of parks hasn't loaded yet (the board needs the internet for it): type the name "
                "exactly as ThemeParks.wiki has it.",
            )
            + _ride_alerts_group(config)
        ),
        "pin",
    )

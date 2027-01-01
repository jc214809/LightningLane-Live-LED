"""What a runner's card shows when it isn't being edited: a table per weekend, a line per ticked race, colored by
distance. HTML only; results_page.py puts it in the card, results.css colors it."""

from html import escape

from settings_page.markup import _attr, icon
from utils.race_results import result_key

# What the "About these numbers" mark says. Track Shack publishes no definitions: these were read off its results.
ABOUT = (
    ("Time", "From crossing the start line to crossing the finish: the real race time."),
    ("Pace", "The time divided by the distance, per mile."),
    ("Overall", "Among everyone running this race, men and women together. Wheelchair and duo are ranked apart."),
    ("Division", "Within the runner's own group, usually by gender and age."),
    ("Clock time", "From when the race began, so it includes the wait to reach the start line."),
    ("Split", "The time at a checkpoint on the course, counted from the runner's start."),
)
NONE = "\u2013"  # a number that isn't known
MILES = {"5k": 3.10686, "10k": 6.21371, "half": 13.1094, "marathon": 26.2188, "10-mile": 10.0}
COLOURS = {"5k": "d5", "10k": "d10", "half": "dh", "marathon": "dm"}


def _date(day):
    return f"{day:%a, %b} {day.day}"


def _dates(weekend):
    days = [day for _, _, day in weekend["races"]]
    first, last = min(days), max(days)
    end = str(last.day) if last.month == first.month else f"{last:%b} {last.day}"
    return f"{first:%b} {first.day}\u2013{end}, {last.year}"


def _division(name):
    """Track Shack's "MEN -- 35 THROUGH 39" as "Men 35\u201339", to fit the page."""
    text = " ".join(str(name or "").replace("--", " ").split()).capitalize()
    return text.replace(" through ", "\u2013").replace(" and over", "+")


def _pace(time, race):
    """ "16:30" per mile for a "51:15" 5K, or "" when the time or the distance can't be read."""
    miles = MILES.get(race.split("-2")[0])  # a second race of one distance has its date on its key
    try:
        seconds = 0
        for part in str(time).split(":"):
            seconds = seconds * 60 + int(part)
    except ValueError:
        return ""
    if not miles or not seconds:
        return ""
    minutes, rest = divmod(round(seconds / miles), 60)
    return f"{minutes}:{rest:02d}"


def _place(kind, label, place, total):
    """A place cell: the place, how many it's out of, and the share of the field it's in."""
    if not isinstance(place, int):
        return f'<span class="{kind}" data-label="{label}"><b>\u2013</b></span>'
    out_of = ""
    if isinstance(total, int) and total > 0:
        top = max(1, round(place * 100 / total))
        out_of = f'<small>of {total:,}</small><em class="top">Top {top}%</em>'
    return f'<span class="{kind}" data-label="{label}"><b>{place:,}</b>{out_of}</span>'


def _chip(race, label):
    return f'<span class="chip-race">{escape(label)}</span>'


def _found_row(info, saved):
    race, label, day = info
    splits = saved.get("splits") if isinstance(saved.get("splits"), list) else []
    facts = [("Clock time", saved.get("clock")), ("Bib", saved.get("bib"))]
    facts.append(("Division", _division(saved.get("division"))))
    for split in (s for s in splits if isinstance(s, dict) and s.get("time")):
        name = str(split.get("label"))
        facts.append((name if "split" in name.lower() else f"{name} split", split["time"]))
    pace = _pace(saved["time"], race)
    return (
        f'<details class="line {COLOURS.get(race.split("-2")[0], "dx")}"><summary>'
        f'<span class="what">{_chip(race, label)}<small>{_date(day)}</small></span>'
        f'<span class="time" data-label="Time"><b>{escape(saved["time"])}</b></span>'
        f'<span class="pace" data-label="Pace"><b>{pace or NONE}</b><small>per mile</small></span>'
        + _place("overall", "Overall", saved.get("place"), saved.get("finishers"))
        + _place("division", "Division", saved.get("division_place"), saved.get("division_finishers"))
        + '</summary><dl class="found">'
        + "".join(f"<div><dt>{escape(k)}</dt><dd>{escape(str(v))}</dd></div>" for k, v in facts if v)
        + "</dl></details>"
    )


def _choices(field, people):
    """Several runners with the name: a button each. It saves that bib and fetches that runner's result."""
    if not people:
        return ""
    buttons = "".join(
        f'<button type="submit" class="person" name="{field}" value="{_attr(p["bib"])}">'
        f"<strong>{escape(p['time'])}</strong><span>Bib {escape(p['bib'])}</span>"
        f"<span>{escape(', '.join(x for x in (_division(p['division']), p['city']) if x))}</span>"
        '<span class="pick">This is me</span></button>'
        for p in people
    )
    return f'<fieldset class="people"><legend>Which one is this runner?</legend>{buttons}</fieldset>'


def _waiting_row(info, today):
    race, label, day = info
    state, said = ("soon", "Upcoming") if day > today else ("miss", "No time yet")
    return (
        f'<div class="wait {COLOURS.get(race.split("-2")[0], "dx")}">{_chip(race, label)}<span>{_date(day)}</span>'
        f'<em class="{state}">{said}</em></div>'
    )


def _table(i, weekend, runner, results, choices, today):
    key = weekend["key"]
    ticked = [info for info in weekend["races"] if info[0] in runner["weekends"][key]["races"]]
    body, found = "", False
    for info in ticked:
        saved = results.get(result_key(runner["name"], key, info[0]))
        if saved:
            found = True
            body += _found_row(info, saved)
        else:
            people = choices.get(result_key(runner["name"], key, info[0]))
            body += _waiting_row(info, today) + _choices(f"pick_{i}_{key}_{info[0]}", people)
    head = (
        '<div class="line head"><span>Race</span><span class="time">Time</span><span class="pace">Pace</span>'
        '<span class="overall">Overall</span><span class="division">Division</span></div>'
        if found
        else ""
    )
    about = "".join(f"<dt>{escape(k)}</dt><dd>{escape(v)}</dd>" for k, v in ABOUT)
    mark = (
        f'<details class="about"><summary aria-label="About these numbers">{icon("info")}</summary>'
        f"<dl>{about}</dl></details>"
        if found
        else ""
    )
    return (
        f'<div class="wk"><div class="wk-title"><h3>{escape(weekend["name"])}</h3>{mark}</div>'
        f'<p class="wk-dates">{_dates(weekend)}</p>'
        f'<div class="lines">{head}{body or "<p class=empty>No races picked.</p>"}</div></div>'
    )


def view(i, runner, results, weekends, today, choices):
    """A runner's weekends, oldest first, as tables."""
    mine = [w for w in weekends if w["key"] in runner["weekends"]]
    return "".join(_table(i, w, runner, results, choices, today) for w in mine) or (
        '<p class="empty">No weekends yet. Press Edit to add one.</p>'
    )

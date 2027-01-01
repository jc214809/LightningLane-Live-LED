"""What a runner's card shows when it isn't being edited: a race bib per ticked race under its weekend, colored by
distance, with the time, places and how many runners were beaten. HTML only; results_page.py puts it in the card,
results.css draws it."""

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


def _count(value):
    return value if isinstance(value, int) and value > 0 else None


def _figure(title, value, under):
    """One of the three figures under the time: its title, the number, and what it's out of."""
    return f"<span><small>{title}</small><b>{value}</b>{under}</span>"


def _place(title, place, total):
    place, total = _count(place), _count(total)
    return _figure(title, f"{place:,}" if place else NONE, f"of {total:,}" if place and total else "")


def _graph(label, place, total):
    """A bar for the share of the field that finished behind, or nothing when the numbers aren't known."""
    place, total = _count(place), _count(total)
    if not place or not total or place > total:
        return ""
    beaten = round((total - place) * 100 / total)
    return (
        f'<div class="graph"><div><span>{label}</span><b>{beaten}%</b></div>'
        f'<div class="meter"><i style="width:{beaten}%"></i></div></div>'
    )


def _bib(race, band, body, extra=""):
    colour = COLOURS.get(race.split("-2")[0], "dx")
    return f'<div class="racebib {colour}{extra}"><div class="band">{band}</div>{body}</div>'


def _splits(saved):
    """The checkpoint times, behind "Splits", with the clock time under them."""
    splits = saved.get("splits") if isinstance(saved.get("splits"), list) else []
    rows = [(str(s.get("label")), s["time"]) for s in splits if isinstance(s, dict) and s.get("time")]
    if saved.get("clock"):
        rows.append(("Clock time", saved["clock"]))
    body = "".join(f"<div><dt>{escape(k)}</dt><dd>{escape(str(v))}</dd></div>" for k, v in rows)
    return f'<details class="more"><summary>Splits</summary><dl class="found">{body}</dl></details>' if rows else ""


def _found_bib(info, saved):
    race, label, day = info
    pace = _pace(saved["time"], race)
    name = _division(saved.get("division"))
    division = f'<p class="division">{escape(name)}</p>' if name else ""
    race_day = f"{escape(label)} \u00b7 {_date(day)}"
    title = f"Bib {escape(str(saved['bib']))}" if saved.get("bib") else escape(label)
    body = (
        f'<p class="race-day">{race_day}</p><div class="num">{escape(saved["time"])}</div>{division}<div class="figures">'
        + _figure("Pace", pace or NONE, "per mile")
        + _place("Overall", saved.get("place"), saved.get("finishers"))
        + _place("Division", saved.get("division_place"), saved.get("division_finishers"))
        + "</div>"
        + _graph("Faster than all runners", saved.get("place"), saved.get("finishers"))
        + _graph("Faster than division", saved.get("division_place"), saved.get("division_finishers"))
        + _splits(saved)
    )
    return _bib(race, title, body)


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


def _waiting_bib(info, today):
    race, label, day = info
    said = "Upcoming" if day > today else "No time yet"
    return _bib(race, f"{escape(label)} \u00b7 {_date(day)}", f'<div class="num">{said}</div>', " waiting")


def _countdown_bib(ticked, today):
    """One faded bib for a weekend that hasn't started: the days to go, and which races on which day."""
    days = (min(day for _, _, day in ticked) - today).days
    said = "Tomorrow" if days == 1 else f"{days} days"
    races = " \u00b7 ".join(f"{escape(label)} {day:%a}" for _, label, day in ticked)
    return f'<div class="racebib waiting soon"><div class="band">Coming up</div><div class="num">{said}</div><p>{races}</p></div>'


def _weekend_bibs(i, weekend, runner, results, choices, today):
    key = weekend["key"]
    ticked = [info for info in weekend["races"] if info[0] in runner["weekends"][key]["races"]]
    body, asks, found = "", "", False
    if ticked and all(day > today for _, _, day in ticked):
        body = _countdown_bib(ticked, today)
    else:
        for info in ticked:
            result = result_key(runner["name"], key, info[0])
            saved = results.get(result)
            if saved:
                found = True
                body += _found_bib(info, saved)
            else:
                body += _waiting_bib(info, today)
                asks += _choices(f"pick_{i}_{key}_{info[0]}", choices.get(result))
    about = "".join(f"<dt>{escape(k)}</dt><dd>{escape(v)}</dd>" for k, v in ABOUT)
    mark = (
        f'<details class="about"><summary aria-label="About these numbers">{icon("info")}</summary>'
        f"<dl>{about}</dl></details>"
        if found
        else ""
    )
    return (
        f'<div class="wk"><div class="wk-title"><h3>{escape(weekend["name"])}</h3>{mark}</div>'
        f'<p class="wk-dates">{_dates(weekend)}</p>{asks}'
        f'<div class="bibs">{body or "<p class=empty>No races picked.</p>"}</div></div>'
    )


def view(i, runner, results, weekends, today, choices):
    """A runner's weekends, oldest first, as bibs."""
    mine = [w for w in weekends if w["key"] in runner["weekends"]]
    return "".join(_weekend_bibs(i, w, runner, results, choices, today) for w in mine) or (
        '<p class="empty">No weekends yet. Press Edit to add one.</p>'
    )

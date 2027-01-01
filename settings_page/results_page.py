"""The Race results page (/results): who to follow, which races they ran, and the times found. Its own page and
form, saved to race_results.json (results_form.apply_results). No restart: the file is read when needed."""

from html import escape

from settings_page.page import _attr, _notice, _section, _topbar, document, notices
from settings_page.results_form import MAX_RUNNERS
from utils.race_results import MAX_DAYS, WEEKENDS, result_key


def _weekend(i, weekend, runner, results):
    key = weekend["key"]
    entry = runner["weekends"].get(key, {"bib": "", "races": []})
    boxes = []
    for race, label, _ in weekend["races"]:
        saved = results.get(result_key(runner["name"], key, race)) if runner["name"] else None
        time = f" <strong>{escape(saved['time'])}</strong>" if saved else ""
        checked = " checked" if race in entry["races"] else ""
        boxes.append(
            f'<label><input type="checkbox" name="race_{i}_{key}_{race}" value="1"{checked}> '
            f"{escape(label)}{time}</label> "
        )
    return (
        f"<fieldset><legend>{escape(weekend['name'])}</legend><p>{''.join(boxes)}</p>"
        f'<label>Bib number <input type="text" name="bib_{i}_{key}" value="{_attr(entry["bib"])}" '
        'inputmode="numeric" maxlength="12"></label></fieldset>'
    )


def _runner(i, runner, results):
    title = escape(runner["name"]) if runner["name"] else "Add a runner"
    return (
        f'<div class="runner"><h3>{title}</h3><label>Name <input type="text" name="name_{i}" '
        f'value="{_attr(runner["name"])}" maxlength="60" autocomplete="off"></label>'
        + "".join(_weekend(i, w, runner, results) for w in WEEKENDS)
        + "</div>"
    )


def results_page(data, problems=(), messages=(), saved=False, board=None, hotspot=None):
    """The page, filled from race_results.json (data). messages: what a Fetch found or couldn't."""
    shown = data["runners"][:MAX_RUNNERS]
    if len(shown) < MAX_RUNNERS:
        shown = [*shown, {"name": "", "weekends": {}}]
    card = _section(
        "results",
        "Race results",
        "Enter each runner's name as registered, tick the races they ran, and fetch their times. A bib number is "
        "only needed when a name matches more than one person. Empty a name to remove that runner.",
        f'<label>Show results for <input type="number" name="days" value="{data["days"]}" min="1" '
        f'max="{MAX_DAYS}"> days</label>' + "".join(_runner(i, r, data["results"]) for i, r in enumerate(shown)),
        "flask",
    )
    said = _notice("good", "<strong>Saved.</strong>") if saved else ""
    if messages:
        said += _notice("good", "<br>".join(escape(m) for m in messages))
    body = (
        _topbar(board, None, sign_out=not hotspot)
        + f'<div class="shell"><main>{notices(problems)}{said}<p><a href="/">Back to settings</a></p>'
        + f'<form method="post" action="/results"><div class="stack">{card}</div>'
        + '<p><button type="submit" name="action" value="save">Save</button> '
        + '<button type="submit" name="action" value="fetch">Save and fetch results</button></p></form></main></div>'
    )
    return document("Race results", body)

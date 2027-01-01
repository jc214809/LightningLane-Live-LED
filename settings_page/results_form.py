"""The Race results page's form: what Save stores in race_results.json. No HTTP or HTML here."""

from utils.race_results import MAX_DAYS, WEEKENDS, result_key

MAX_RUNNERS = 10


def _one(form, name):
    return (form.get(name) or [""])[0].strip()


def apply_results(data, form):
    """(the new data, [problems]) from the posted page. A runner with an empty name is removed. Saved times stay
    with their runner, but a changed bib drops that weekend's, which may have been someone else's."""
    problems = []
    days = data["days"]
    text = _one(form, "days")
    if text:
        if text.isdigit() and 1 <= int(text) <= MAX_DAYS:
            days = int(text)
        else:
            problems.append(f"Show results for 1 to {MAX_DAYS} days.")
    old = {r["name"].casefold(): r for r in data["runners"]}
    runners, dropped, seen = [], set(), set()
    for i in range(MAX_RUNNERS):
        name = _one(form, f"name_{i}")
        if not name or name.casefold() in seen:
            continue
        seen.add(name.casefold())
        weekends = {}
        for weekend in WEEKENDS:
            key = weekend["key"]
            bib = _one(form, f"bib_{i}_{key}")
            races = [race for race, _, _ in weekend["races"] if form.get(f"race_{i}_{key}_{race}")]
            before = old.get(name.casefold(), {}).get("weekends", {}).get(key, {})
            if before.get("bib", "") != bib:
                dropped.update(result_key(name, key, race) for race, _, _ in weekend["races"])
            if bib or races:
                weekends[key] = {"bib": bib, "races": races}
        runners.append({"name": name, "weekends": weekends})
    results = {k: v for k, v in data["results"].items() if k.split("|")[0] in seen and k not in dropped}
    return {"days": days, "runners": runners, "results": results}, problems

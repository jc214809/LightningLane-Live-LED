"""The Race results page's form: what Save stores in race_results.json. No HTTP or HTML here."""

from utils.race_results import MAX_DAYS, WEEKENDS, result_key

MAX_RUNNERS = 10


def _one(form, name):
    return (form.get(name) or [""])[0].strip()


def _runner_weekends(form, i, name, before, results, weekends):
    """(one posted runner's {weekend key: entry}, {result keys a changed bib drops}). before: the runner's saved
    entries. A weekend the list no longer has isn't on the page, so its entry is kept as it was."""
    known = {w["key"] for w in weekends}
    kept = {key: entry for key, entry in before.items() if key not in known}
    dropped = set()
    for weekend in weekends:
        key = weekend["key"]
        if not form.get(f"on_{i}_{key}"):  # switched off or removed: its bibs, races and times all go
            dropped.update(result_key(name, key, race) for race, _, _ in weekend["races"])
            continue
        races = [race for race, _, _ in weekend["races"] if form.get(f"race_{i}_{key}_{race}")]
        bibs = {}
        for race, _, _ in weekend["races"]:
            # "This is me" beside one of several matches wins over what's in the box.
            bib = _one(form, f"pick_{i}_{key}_{race}") or _one(form, f"bib_{i}_{key}_{race}")
            if bib:
                bibs[race] = bib
            found = result_key(name, key, race)
            if race not in races:  # unticking a race clears what was found for it
                dropped.add(found)
            # The page fills an empty box with the bib that was found, so that one coming back is no change.
            old = before.get(key, {}).get("bibs", {}).get(race) or results.get(found, {}).get("bib")
            if str(old or "") != bib:
                dropped.add(found)
        kept[key] = {"races": races, "bibs": bibs}
    added = _one(form, f"add_{i}")  # the "Add a weekend" list, when the page's script didn't add it in place
    if added in known:
        kept.setdefault(added, {"races": [], "bibs": {}})
    return kept, dropped


def apply_results(data, form, weekends=WEEKENDS):
    """(the new data, [problems]) from the posted page. A runner marked Remove, or with an empty name, is removed.
    A found time goes when its race is unticked or its bib changes."""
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
        if not name or name.casefold() in seen or form.get(f"remove_{i}"):
            continue
        seen.add(name.casefold())
        before = old.get(name.casefold(), {}).get("weekends", {})
        entries, changed = _runner_weekends(form, i, name, before, data["results"], weekends)
        dropped |= changed
        runners.append({"name": name, "weekends": entries})
    results = {k: v for k, v in data["results"].items() if k.split("|")[0] in seen and k not in dropped}
    notify = {"notify_on": True, "notify_off": False}.get(_one(form, "action"), data["notify"])
    auto = {"auto_on": True, "auto_off": False}.get(_one(form, "action"), data["auto"])
    new = {"days": days, "runners": runners, "results": results, "notify": notify, "auto": auto}
    return data | new, problems

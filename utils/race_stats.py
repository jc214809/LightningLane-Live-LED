"""What the race results screens work out from a saved result: times, pace per stretch between splits, places out
of the field and short division names. Every function takes what Track Shack may leave empty or oddly spelled."""

import re

MILES_PER_K = 0.621371
HALF_MILES, MARATHON_MILES = 13.1094, 26.2188


def seconds(time):
    """ "3:06:35" or "51:15" in seconds, None when it isn't a time."""
    parts = str(time).split(":")
    if not 2 <= len(parts) <= 3 or not all(part.isdigit() for part in parts):
        return None
    total = 0
    for part in parts:
        total = total * 60 + int(part)
    return total


def clock(total):
    """Seconds as "3:06:35", or "31:42" under an hour."""
    hours, minutes, secs = total // 3600, total // 60 % 60, total % 60
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"


def miles(label):
    """The distance a race or split label names ("Half marathon", "15K", "7 Mile"), None when it names none."""
    text = str(label).casefold()
    if "half" in text:
        return HALF_MILES
    if "marathon" in text or text.strip() == "full":
        return MARATHON_MILES
    match = re.search(r"(\d+(?:\.\d+)?)[\s-]*(mile|k)", text)
    if not match:
        return None
    distance = float(match[1]) * (1.0 if match[2] == "mile" else MILES_PER_K)
    return distance or None


def _short(label, at):
    match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)[\s-]*(mile|k)\w*\s*", str(label).casefold())
    if match:
        return f"{match[1]}{match[2][0].upper()}"
    return "HALF" if "half" in str(label).casefold() else str(int(at))


def pace(result, race_miles):
    """Seconds a mile over the whole race, None when either is unknown."""
    total = seconds(result.get("time"))
    return total / race_miles if total and race_miles else None


def stretches(result, race_miles):
    """[(miles at its end, seconds a mile, its name)] between one split and the next, the finish ("END") last. A
    name is the split's, shortened to fit under a bar ("3M", "15K", "HALF"). Splits are running
    totals. [] when there's no usable split; one that doesn't move forward is left out."""
    total = seconds(result.get("time"))
    if not total or not race_miles:
        return []
    marks: list[tuple[float, int, str]] = [(0.0, 0, "")]
    splits = result.get("splits")
    for split in splits if isinstance(splits, list) else []:
        if not isinstance(split, dict):
            continue
        at, when = miles(split.get("label")), seconds(split.get("time"))
        if at and when and marks[-1][0] < at < race_miles and marks[-1][1] < when < total:
            marks.append((at, when, _short(split["label"], at)))
    if len(marks) < 2:
        return []
    marks.append((race_miles, total, "END"))
    return [
        (end, (t1 - t0) / (end - start), name)
        for (start, t0, _), (end, t1, name) in zip(marks, marks[1:], strict=False)
    ]


def place_of(result, place_key, field_key):
    """(the place, how many finished or None), or None when there's no place."""
    place, field = result.get(place_key), result.get(field_key)
    if type(place) is not int or place < 1:
        return None
    return place, field if type(field) is int and field >= place else None


def beaten_percent(result):
    """The share of the field finishing behind, 0 to 99, None when the place or the field is unknown."""
    overall = place_of(result, "place", "finishers")
    if not overall or not overall[1]:
        return None
    return min(99, round(100 * (overall[1] - overall[0]) / overall[1]))


def division_name(division):
    """ "WOMEN -- 35 THROUGH 39" as "W 35-39", "MEN -- OPEN" as "MEN OPEN"."""
    text = " ".join(str(division or "").strip("* ").upper().split())
    ages = re.fullmatch(r"(WO)?MEN -- (\d+) (?:THROUGH|TO) (\d+)", text)
    if ages:
        return f"{'W' if ages[1] else 'M'} {ages[2]}-{ages[3]}"
    return text.replace(" -- ", " ") or "DIVISION"

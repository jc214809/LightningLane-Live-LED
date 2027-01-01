"""
Look up a runner's runDisney results on Track Shack, the race timer.

    python3 tools/race_results.py "First Last" "Other Runner" --year 2026
    python3 tools/race_results.py 12345 --year 2026    # a bib number

--weekend picks another weekend by Track Shack's code; wd is Wine & Dine.
It asks the site's own JSON endpoints, which aren't a published API and can change without notice.
"""

import argparse
import json
import logging
import os
import ssl
import urllib.parse
import urllib.request

SITE = "https://www.trackshackresults.com"
HEADERS = {"User-Agent": "results-lookup"}
TIMEOUT_S = 20
SYSTEM_CERTS = "/etc/ssl/cert.pem"  # a Mac's python.org Python doesn't read it by itself

log = logging.getLogger("race_results")


def get(path, **query):
    """The JSON at one of the site's endpoints."""
    url = SITE + path + ("?" + urllib.parse.urlencode(query) if query else "")
    context = ssl.create_default_context()
    if os.path.exists(SYSTEM_CERTS):
        context.load_verify_locations(SYSTEM_CERTS)
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=TIMEOUT_S, context=context) as response:
        return json.load(response)


def search(runner, year, weekend):
    """(race name, date, matching result rows) for each race of one runDisney weekend series and year."""
    for race in get("/api/directory", code=weekend, year=year):
        if race.get("weekendCode") != weekend or str(race.get("weekendYear")) != str(year) or not race.get("id"):
            continue
        try:
            found = get("/api/results/" + urllib.parse.quote(str(race["id"])), q=runner, page=1)
            rows = found["rows"]
        except (OSError, ValueError, KeyError, TypeError) as error:
            log.error("%s: couldn't read its results (%s)", race.get("name"), error)
            continue
        yield race.get("name"), race.get("date"), rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("runners", nargs="+", metavar="runner", help="names or bib numbers")
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--weekend", default="wd", help="Track Shack's code for the weekend (wd: Wine & Dine)")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    for runner in args.runners:
        try:
            races = list(search(runner, args.year, args.weekend))
        except (OSError, ValueError) as error:
            log.error("Couldn't reach %s: %s", SITE, error)
            return 1
        log.info("\n%s", runner)
        if not races:
            log.info("No races listed for %s %s.", args.weekend, args.year)
        for name, date, rows in races:
            log.info("== %s (%s): %d match", name, date, len(rows))
            for row in rows:
                log.info("%s", json.dumps(row))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

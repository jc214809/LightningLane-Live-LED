#!/usr/bin/env python3
"""
Play the ride-down alerts now, with made-up rides, to check them without waiting for one to go down:
each full screen in turn, then each strip along the bottom of some ride screens.

    python3 tools/play_ride_down.py --emulated --led-cols=64 --led-rows=32       # in the emulator
    python3 tools/play_ride_down.py --only monorail --emulated --led-cols=64

On a board, from the app's folder, with the app stopped (they can't share the panel):

    sudo systemctl stop LightningLane-Live-LED.service
    sudo venv/bin/python3 tools/play_ride_down.py
    sudo systemctl start LightningLane-Live-LED.service

The panel's settings come from config.json, as the app's do; any other flag is one of disney.py's.
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

MK, DHS = "Magic Kingdom", "Hollywood Studios"
DOWN = [({"name": "Space Mountain", "waitTime": 65}, MK),
        ({"name": "Seven Dwarfs Mine Train", "waitTime": 80}, MK),
        ({"name": "Star Wars: Rise of the Resistance", "waitTime": 95}, DHS)]
RUNNING = [{"name": name, "waitTime": wait, "status": "OPERATING"}
           for name, wait in (("Haunted Mansion", 35), ("Peter Pan's Flight", 50), ("Jungle Cruise", 25))]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], add_help=False)
    parser.add_argument("--only", choices=("lights_out", "news_desk", "station_board", "extra_edition",
                                           "monorail", "news_crawl"))
    args, panel = parser.parse_known_args(argv)

    import driver
    import disney
    from cli import arguments, led_matrix_options, model_defaults
    from display.display import initialize_fonts
    from utils.config import load_config

    config = load_config()
    model, defaults, _ = model_defaults(config.get("pi_model"))
    options = arguments(panel, matrix=config.get("matrix"), defaults=defaults, model=model)
    if options.emulated:
        driver.set_mode(driver.DriverMode.SOFTWARE_EMULATION)
    matrix = driver.RGBMatrix(options=led_matrix_options(options))
    initialize_fonts(matrix.height)
    play(disney, matrix, args.only)
    matrix.Clear()


def play(disney, matrix, only=None):
    """Each alert once (or just `only`), through the app's own code."""
    for i, (name, (screen, hold_s)) in enumerate(disney.FULL_SCREENS.items()):
        if only in (None, name):
            disney.show_screen(matrix, screen(*DOWN[i % len(DOWN)]), hold_s)
    for name, strip_class in disney.STRIPS.items():
        if only not in (None, name):
            continue
        strip = strip_class(DOWN[:2], matrix.width, matrix.height)
        while strip.running:
            for ride in RUNNING:
                if strip.running:
                    disney.show_ride(matrix, {"name": MK}, ride, strip)


if __name__ == "__main__":
    main()

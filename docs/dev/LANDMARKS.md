# Race-day landmarks

Read before adding or changing a runDisney race-day landmark. How the main loop plays landmarks, and the other kinds
(parks, parties), are in `docs/dev/DISPLAY.md`.

A race-day landmark is a short scene that plays before a park's title on one date, in that park's local time. The
examples to copy are `display/landmarks/marathon.py` (Marathon Weekend: one shared class, six races) and, for a
single race with its own animation, `wine_and_dine.py`, `three_caballeros.py`, `penguin_waiters.py` and `grumpy.py`.

## Before drawing

Ask the owner, all in one go:

- Which weekend, which races and challenges, their dates and start times. Check them against runDisney's page: they
  change every year.
- Which characters each race has, and the official theme art or a pixel chart to copy from. Don't draw a character
  from scratch: hand-drawn ones have been rejected as generic.
- Which park shows each one. Several on one day either go to different parks or share one park, picked at random.
- The words on the screen, and any colour or detail the art doesn't have.
- Still, or which movement.

## The art

- Make the characters as big and readable as each board allows before adding words or motion.
- Trace the official art with a few hand-picked LED colours per character and the outlines thinned to one pixel, then
  fix faces (eyes, mouths, teeth) a pixel at a time. Fix single pixels; don't redraw an approved face.
- Draw 64x32 and 64x64 separately where shrinking by half comes out muddy. A pair that only fits the width can use one
  drawing on both.
- Black is an unlit LED. On a coloured background black ears and outlines read; on a black one they disappear.
- Show every revision beside the one the owner saw last, at both sizes. A pixel the owner edited stays as they left it.
- A theme image in `docs/references/` follows that folder's naming and README rows.

The art lives as rows of letters: see `marathon_art_32.py` and `marathon_art_64.py`. Per race: `sky` (background),
`colors` (letter to RGB; `K` is black, `.` is see-through) and `parts`, one `(x, y, rows)` per character, so each can
move on its own.

## The words

- Each screen should say which race, which day and when it starts (a challenge: its name and miles).
- No words over the art. Give them their own card, as Marathon Weekend does, or their own space.
- The small fonts' N reads as an M on the LEDs: use your own glyph (`OWN_GLYPHS` in `marathon.py`).
- The words, dates included, are written into the class (`CARD`). Next year's race needs them changed, not only the
  date in `DATED_LANDMARKS`.

## Timing

`SCREEN_S` is the whole screen, including the sweep and wipe (about 1.2 s) around the scene. Leave the finished card
up long enough to read: `tests/display/landmarks/test_marathon.py` holds it to the end of the scene. Aim for at least
3 seconds after the last movement, counted after the wipe.

## Adding one

1. The class, in `display/landmarks/<name>.py`. For another weekend shaped like Marathon Weekend (characters, hop,
   transition, card), subclass `MarathonLandmark` with a `RACE` and a `CARD` instead of copying the scene. Its
   `build()` reads only `marathon_art_32.ART` and `marathon_art_64.ART`, so either add the new art there under new
   `RACE` names, or first let the class name its own art modules. Any new shared base sets `ABSTRACT = True`, so
   `tools/frame_hashes.py` skips the base and still hashes each race.
2. Import it in `display/landmarks/__init__.py` **and** `display/landmarks/screen.py`. `landmark_for()` looks the class
   up by name in `screen.py`; once the date entry is in, `test_every_dated_landmark_exists` fails without it.
3. Add a `DATED_LANDMARKS` entry per race in `utils/special_events.py`: `date` (`YYYY-MM-DD`), `park` (lower case,
   matched loosely) and `landmark` (the class name, or a list to pick from).
4. For the race results screens to show the same characters, add `(weekend code, race key)` to `RACE_ART` in
   `display/race_art.py`. Codes so far: `wdw` Marathon Weekend, `wd` Wine & Dine, `pr` Princess, `sts` Springtime
   Surprise; races: `5k`, `10k`, `half`, `marathon`. The drawing must fit a 64x32 box; black fill there needs a dark
   grey (`CHARCOAL`).
5. Tests, in `tests/display/landmarks/`: copy `test_marathon.py` (characters whole on the board, words fit, the scene
   ends on the words with time to read them), at both sizes.
6. Rebuild generated files if their tests ask (`tools/build_sprite_editor.py` for art a module lists in
   `EDITOR_SPRITES`).
7. Docs: the weekend's line in `ROADMAP.md` (#14).
8. Watch it in the emulator at both sizes, then on a board before race week. Boards update themselves only once the
   change is merged, so merge a few days early.

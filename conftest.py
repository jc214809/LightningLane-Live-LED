import os
import tempfile

# Redirect utils.debug's log file into a throwaway temp directory before any
# test module can import utils.debug (that import wires up a RotatingFileHandler
# pointed at the real logs/app.log). Without this, running pytest alongside a
# live app instance interleaves test fixture data into the real log and can
# even trip live logic that reacts to log-derived state (e.g. the WebSocket
# watchdog's message counter).
os.environ.setdefault("LLL_LOG_DIR", tempfile.mkdtemp(prefix="lll-test-logs-"))


import pytest


@pytest.fixture(autouse=True)
def _no_sound_watch():
    # The sound badge's watch is process-wide too; main() sets it.
    import utils.sound as sound

    sound._watched = sound._found = sound._checked_at = None
    yield
    sound._watched = sound._found = sound._checked_at = None


@pytest.fixture(autouse=True)
def _network_ok():
    # The network flag is process-wide; a test that fails a fetch would otherwise
    # leave the badge drawn over every later test's frames.
    import updater.shared as shared

    shared._network_issues = False
    shared.note_live_feed_down()
    yield
    shared._network_issues = False
    shared.note_live_feed_down()


@pytest.fixture(autouse=True)
def _no_ride_news():
    # The queue of rides that went down is process-wide: one test's would play in another's ride loop.
    from updater.ride_news import forget_ride_news

    forget_ride_news()
    yield
    forget_ride_news()


@pytest.fixture(autouse=True)
def _no_brightness_schedule():
    # main() sets the schedule process-wide; the next test's canvases would follow it.
    import utils.brightness as brightness

    brightness.use(None)
    yield
    brightness.use(None)


@pytest.fixture(autouse=True)
def _no_settings_pin(tmp_path, monkeypatch):
    # The PIN overlay reads a /run file every second and caches it process-wide: point it at a file
    # that isn't there, so a board running the tests never draws its own PIN into them.
    import utils.settings_pin as settings_pin

    monkeypatch.setattr(settings_pin, "PIN_FILE", str(tmp_path / "no-pin"))
    settings_pin._cache.update(at=None, pin=None, expires=0.0)
    yield
    settings_pin._cache.update(at=None, pin=None, expires=0.0)


@pytest.fixture(autouse=True)
def _no_heartbeat(tmp_path, monkeypatch):
    # The app writes a heartbeat after each screen: keep the tests' out of a board's real /run file,
    # which the updater reads to judge an update's health.
    import utils.heartbeat as heartbeat

    monkeypatch.setattr(heartbeat, "HEARTBEAT_FILE", str(tmp_path / "lll-health"))
    heartbeat._last_problem = None


def pytest_addoption(parser):
    parser.addoption("--shard", help="i/n: run only every nth test, from the ith (CI splits the suite this way)")


def pytest_collection_modifyitems(config, items):
    spec = config.getoption("--shard")
    if not spec:
        return
    index, _, count = spec.partition("/")
    if not (index.isdigit() and count.isdigit() and 1 <= int(index) <= int(count)):
        raise pytest.UsageError(f"--shard wants i/n with 1 <= i <= n, not {spec!r}")
    # Alternating, not in blocks: the slow display tests sit together and would all land in one half.
    items[:] = items[int(index) - 1 :: int(count)]

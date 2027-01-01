"""conftest.py's --shard, which CI uses to split the suite over two jobs."""

import importlib.util
import types
from pathlib import Path

import pytest

_spec = importlib.util.spec_from_file_location("root_conftest", Path(__file__).parent.parent / "conftest.py")
root_conftest = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(root_conftest)


def _run(shard):
    items = list(range(7))
    root_conftest.pytest_collection_modifyitems(types.SimpleNamespace(getoption=lambda name: shard), items)
    return items


def test_the_shards_together_run_every_test_once():
    assert sorted(_run("1/2") + _run("2/2")) == list(range(7))
    assert _run("1/2") == [0, 2, 4, 6]


def test_no_shard_runs_everything():
    assert _run(None) == list(range(7))


@pytest.mark.parametrize("bad", ["0/2", "3/2", "1", "a/b"])
def test_a_bad_shard_is_refused(bad):
    with pytest.raises(pytest.UsageError):
        _run(bad)

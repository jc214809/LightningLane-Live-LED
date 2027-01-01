"""The pull request docs check: code without documentation needs a reason."""

import io

import pytest

from tools.check_pr_docs import excused, main, needs_docs

TEMPLATE = '## Docs\n<!-- Which notes, or "None needed" and why. -->\n'


@pytest.mark.parametrize(
    "files, needed",
    [
        (["display/race_results.py"], True),
        ([".github/workflows/coverage.yml"], True),
        (["display/race_results.py", "docs/dev/DISPLAY.md"], False),
        (["settings_page/server.py", "README.md"], False),
        (["tests/test_disney.py", "tests/stubs/requests.py"], False),
        (["docs/hardware/configurator.html"], False),
        (["assets/logo.png"], False),
        (["utils/names.py", "tests/notes.md"], True),
    ],
)
def test_which_changes_need_documentation(files, needed):
    assert needs_docs(files) is needed


@pytest.mark.parametrize(
    "body, ok",
    [
        (None, False),
        (TEMPLATE, False),
        (TEMPLATE + "None needed\n", False),
        (TEMPLATE + "None needed: a rename only.\n", True),
        (TEMPLATE + "None needed, tests only\n", True),
        ("## Summary\nNone needed: wrong section\n" + TEMPLATE, False),
    ],
)
def test_a_reason_excuses_it(body, ok):
    assert excused(body) is ok


@pytest.mark.parametrize(
    "files, env, code",
    [
        ("a.py\n", {"PR_BODY": TEMPLATE}, 1),
        ("a.py\nREADME.md\n", {"PR_BODY": TEMPLATE}, 0),
        ("a.py\n", {"PR_BODY": "## Docs\nNone needed: internal\n"}, 0),
        ("a.py\n", {"PR_HEAD": "develop-beta"}, 0),
        ("", {}, 1),
    ],
)
def test_main(files, env, code):
    assert main(env, io.StringIO(files)) == code

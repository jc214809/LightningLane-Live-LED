"""Fails a pull request that changes code but no documentation, unless its "## Docs" section says
"None needed" and why. Run by .github/workflows/release-notes.yml with PR_BODY, PR_HEAD and the changed files'
names on stdin, one a line."""

import logging
import os
import re
import sys

log = logging.getLogger(__name__)

CODE = (".py", ".sh", ".js", ".css", ".yml", ".json", ".html", ".toml", ".txt", ".service")
RELEASE_HEAD = "develop-beta"  # a release PR only carries changes already checked


def needs_docs(files):
    """True when code changed and no .md file did. Tests and docs/ pages aren't code."""
    ours = [f for f in files if not f.startswith("tests/")]
    if any(f.endswith(".md") for f in ours):
        return False
    return any(f.endswith(CODE) and not f.startswith("docs/") for f in ours)


def excused(body):
    """True when the "## Docs" section says "None needed" followed by a reason. The template's comment says
    those words too, so comments don't count."""
    text = re.sub(r"<!--.*?-->", "", body or "", flags=re.DOTALL)
    section = re.search(r"^## Docs\s*$(.*?)(?=^## |\Z)", text, flags=re.MULTILINE | re.DOTALL)
    return bool(section and re.search(r"none needed\W+\w+", section.group(1), flags=re.IGNORECASE))


def main(environ=os.environ, stdin=sys.stdin):
    files = [line.strip() for line in stdin if line.strip()]
    if not files:
        log.error("No changed files were given, so the docs can't be checked.")
        return 1
    if environ.get("PR_HEAD") == RELEASE_HEAD or not needs_docs(files) or excused(environ.get("PR_BODY")):
        return 0
    log.error(
        "This changes code but no documentation. Update the topic note in docs/dev/ (CLAUDE.md lists them), and "
        'the README if someone using a board would notice; or write "None needed: <why>" under "## Docs".'
    )
    return 1


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(main())

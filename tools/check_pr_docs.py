"""Fails a pull request that changes code but no documentation, unless its "## Docs" section says
"None needed: " and why, on one line. Run by .github/workflows/release-notes.yml with PR_BODY, PR_HEAD and the changed files'
names on stdin, one a line."""

import logging
import os
import re
import sys

log = logging.getLogger(__name__)

CODE = (".py", ".sh", ".js", ".css", ".yml", ".json", ".html", ".toml", ".txt", ".service")
# Templates a board's settings are made from (config.json-example, .git-config-template): a new option is a change.
CODE += ("-example", "-template")
RELEASE_HEAD = "develop-beta"  # a release PR only carries changes already checked
# What counts as documentation; ROADMAP.md and other .md files don't. A name ending in "/" is a folder.
DOCS = (
    "README.md",
    "CLAUDE.md",
    "docs/dev/",
    "docs/hardware/",
    "docs/shows/",
    "docs/references/README.md",
    "sounds/README.md",
    "display/CHARACTERS.md",
)


def needs_docs(files):
    """True when code changed and nothing in DOCS did. Tests and docs/ pages aren't code."""
    ours = [f for f in files if not f.startswith("tests/")]
    if any(f == doc or (doc.endswith("/") and f.startswith(doc)) for f in ours for doc in DOCS):
        return False
    return any(f.endswith(CODE) and not f.startswith("docs/") for f in ours)


def excused(body):
    """True when the "## Docs" section says "None needed:" and a reason on the same line. The template's comment
    says those words too, so comments don't count, and neither does its "<why>" placeholder."""
    text = re.sub(r"<!--.*?-->", "", body or "", flags=re.DOTALL)
    section = re.search(r"^## Docs\s*$(.*?)(?=^## |\Z)", text, flags=re.MULTILINE | re.DOTALL)
    return bool(section and re.search(r"none needed:(?![ \t]*<why>).*\w", section.group(1), flags=re.IGNORECASE))


def main(environ=os.environ, stdin=sys.stdin):
    files = [line.strip() for line in stdin if line.strip()]
    if not files:
        log.error("No changed files were given, so the docs can't be checked.")
        return 1
    if environ.get("PR_HEAD") == RELEASE_HEAD or not needs_docs(files) or excused(environ.get("PR_BODY")):
        return 0
    log.error(
        "This changes code but no documentation. Update the topic note in docs/dev/ (CLAUDE.md lists them), and "
        'the README if someone using a board would notice; or write "None needed: <why>" on one line under "## Docs". '
        "Documentation means: %s.",
        ", ".join(DOCS),
    )
    return 1


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(main())

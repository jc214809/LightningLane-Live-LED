"""The Race results card: a link to its own page."""

from settings_page.markup import _section, icon


def results_card():
    return _section(
        "results",
        "Race results",
        "Your runners' runDisney finish times: who to follow and which races they ran.",
        f'<a class="btn secondary" href="/results">{icon("runner")}<span>Runners and races</span></a>',
        "runner",
    )

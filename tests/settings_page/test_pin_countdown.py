"""The sign-in page's wait before a PIN can be sent to a phone again: the seconds left, and the button's countdown."""

import json
import shutil
import subprocess

import pytest

from settings_page.page import pin_page
from settings_page.page_script import PIN_COUNTDOWN
from settings_page.pins import SEND_EVERY_S, PinGate


def test_the_wait_runs_down_from_a_send(tmp_path):
    now = [1000.0]
    gate = PinGate(str(tmp_path / "pin"), lambda: now[0])
    assert gate.send_wait() == 0
    gate.send_pin(lambda pin, left: None)
    assert gate.send_wait() == SEND_EVERY_S
    now[0] += 18.5
    assert gate.send_wait() == SEND_EVERY_S - 18.5
    now[0] += 100
    assert gate.send_wait() == 0


def test_the_button_carries_the_seconds_left_and_stays_usable_without_the_script():
    assert '<button type="submit" class="secondary" data-wait="42">' in pin_page(phone=True, wait_s=41.2)
    assert 'data-wait="' not in pin_page(phone=True)
    assert "disabled" not in pin_page(phone=True, wait_s=30).split('action="/pin/send"')[1].split("</form>")[0]


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_the_countdown_ticks_then_gives_the_button_back():
    script = (
        """
let now = 0, tick, stopped = false;
Date.now = () => now;
global.setInterval = f => { tick = f; return 1; };
global.clearInterval = () => { stopped = true; };
const button = {dataset: {wait: '2'}, innerHTML: 'Send', disabled: false,
  set textContent(t) { this.innerHTML = t; }};
const said = {textContent: 'in a minute'};
global.document = {querySelector: () => button, getElementById: () => said};
const seen = [];
const look = () => seen.push([button.innerHTML, button.disabled, said.textContent, stopped]);
"""
        + PIN_COUNTDOWN
        + """
look(); now = 1000; tick(); look(); now = 2000; tick(); look();
console.log(JSON.stringify(seen));
"""
    )
    out = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == [
        ["Send again in 2 s", True, "in 2 seconds", False],
        ["Send again in 1 s", True, "in 1 second", False],
        ["Send", False, "now", True],
    ]

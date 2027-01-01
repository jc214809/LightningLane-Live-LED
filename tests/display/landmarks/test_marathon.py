"""The Marathon Weekend 2027 landmarks: characters, a hop, a random transition and the race's card."""

import random

import pytest

import display.landmarks as landmarks
from display.landmarks import marathon
from tests.display.landmarks.support import _scene_s

BOARDS = [(64, 32), (64, 64)]
RACES = [
    landmarks.Pluto5KLandmark,
    landmarks.ChipAndDale10KLandmark,
    landmarks.DonaldAndDaisyHalfLandmark,
    landmarks.MickeyAndMinnieMarathonLandmark,
    landmarks.GoofyChallengeLandmark,
    landmarks.DopeyChallengeLandmark,
]
PAIRS = {"chipdale", "half", "marathon"}


class Pick(random.Random):
    """A Random that always picks the named transition."""

    def __init__(self, how):
        super().__init__(3)
        self.how = how

    def choice(self, seq):
        return self.how


def _scene(cls, w, h, how="peek"):
    return cls(w, h, Pick(how))


@pytest.mark.parametrize("w, h", BOARDS)
@pytest.mark.parametrize("cls", RACES)
def test_the_characters_are_whole_on_the_board(cls, w, h):
    scene = _scene(cls, w, h)
    assert len(scene.parts) == (2 if cls.RACE in PAIRS else 1)
    for part in scene.parts:
        assert all(0 <= x < w and 0 <= y < h for x, y in part)


@pytest.mark.parametrize("w, h", BOARDS)
@pytest.mark.parametrize("cls", RACES)
def test_the_card_fits_the_board(cls, w, h):
    for font, text, top, rgb in cls.CARD[h]:
        glyphs = marathon.OWN_GLYPHS.get(font)
        pixels = marathon._text_pixels(font, text, w / 2, top, rgb, own_glyphs=glyphs)
        assert all(0 <= x < w and 0 <= y < h for x, y in pixels), text


@pytest.mark.parametrize("w, h", BOARDS)
@pytest.mark.parametrize("cls", RACES)
def test_the_hop_loses_a_row_at_most(cls, w, h):
    scene = _scene(cls, w, h)
    for part in scene.parts:
        offsets = scene.hop_offsets(part)
        assert min(offsets) < 0, "it does hop"
        top = min(y for _, y in part)
        assert all(top + dy >= -1 for dy in offsets)


@pytest.mark.parametrize("w, h", BOARDS)
@pytest.mark.parametrize("how", marathon.TRANSITION_NAMES)
@pytest.mark.parametrize("cls", RACES)
def test_every_transition_ends_on_the_card_with_time_to_read_it(cls, how, w, h):
    scene = _scene(cls, w, h, how)
    assert len(scene.steps) / marathon.FPS <= _scene_s(cls) - 2.5
    for step in range(len(scene.steps)):
        frame = scene.frame(step / marathon.FPS)
        assert len(frame) == w * h, step
    assert scene.frame(_scene_s(cls)) == scene.card


@pytest.mark.parametrize("w, h", BOARDS)
def test_the_characters_show_before_the_card(w, h):
    for how in marathon.TRANSITION_NAMES:
        scene = _scene(landmarks.ChipAndDale10KLandmark, w, h, how)
        picture = scene._picture()
        assert picture != scene.card
        assert any(step() == picture for step in scene.steps), how


def test_the_transition_is_picked_at_random_each_showing():
    rng = random.Random(1)
    picks = {landmarks.Pluto5KLandmark(64, 32, rng).how for _ in range(40)}
    assert picks == set(marathon.TRANSITION_NAMES)


def test_the_half_says_half_marathon():
    for size in (32, 64):
        words = [text for _, text, *_ in landmarks.DonaldAndDaisyHalfLandmark.CARD[size]]
        assert "HALF" in words and "MARATHON" in words

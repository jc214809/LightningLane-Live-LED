"""
Short animated landmark scenes shown before each park's title screen.

Split by landmark: scene.py (the Landmark base), castle.py, spaceship_earth.py,
tower_of_terror.py, tree_of_life.py, pumpkins.py (the Halloween-party jack-o'-lanterns),
wine_and_dine.py (the Wine & Dine 5K's Marie, for its race day),
three_caballeros.py (the Wine & Dine 10K's Three Caballeros, for theirs),
penguin_waiters.py (the half marathon's penguin waiters), grumpy.py (the Two Course Challenge's Grumpy,
the same day), santa_train.py (the Very Merry Christmas Party's Santa train), jollywood_tower.py (Jollywood Nights'
decked-out Tower of Terror), marathon.py (Marathon Weekend's six races, their art in
marathon_art_32.py and marathon_art_64.py), and
screen.py (landmark_for and landmark_screen). Everything is re-exported here, so
`from display import landmarks` and `landmarks.X` work as they did when this was one file.
"""

from display.display import loaded_fonts  # noqa: F401
from display.landmarks.castle import (  # noqa: F401
    CastleLandmark,
)
from display.landmarks.grumpy import (  # noqa: F401
    GrumpyTwoCourseLandmark,
)
from display.landmarks.jollywood_tower import (  # noqa: F401
    JollywoodTowerLandmark,
)
from display.landmarks.marathon import (  # noqa: F401
    ChipAndDale10KLandmark,
    DonaldAndDaisyHalfLandmark,
    DopeyChallengeLandmark,
    GoofyChallengeLandmark,
    MickeyAndMinnieMarathonLandmark,
    Pluto5KLandmark,
)
from display.landmarks.penguin_waiters import (  # noqa: F401
    PenguinWaitersHalfLandmark,
)
from display.landmarks.pumpkins import (  # noqa: F401
    FriendlyJackOLanternLandmark,
    ScaryJackOLanternLandmark,
)
from display.landmarks.santa_train import (  # noqa: F401
    SantaTrainLandmark,
)
from display.landmarks.scene import (  # noqa: F401
    LANDMARK_S,
    SKY_RGB,
    TITLE_SHADOW_RGB,
    Landmark,
    _noise,
)
from display.landmarks.screen import (  # noqa: F401
    LANDMARKS,
    landmark_for,
    landmark_screen,
)
from display.landmarks.spaceship_earth import (  # noqa: F401
    SpaceshipEarthLandmark,
)
from display.landmarks.three_caballeros import (  # noqa: F401
    ThreeCaballeros10KLandmark,
)
from display.landmarks.tower_of_terror import (  # noqa: F401
    TowerOfTerrorLandmark,
)
from display.landmarks.tree_of_life import (  # noqa: F401
    TreeOfLifeLandmark,
)
from display.landmarks.wine_and_dine import (  # noqa: F401
    WineAndDine5KLandmark,
)

# Shared objects the tests patch attributes of (graphics.DrawText, loaded_fonts[...]).
from driver import graphics  # noqa: F401
from utils.special_events import DATED_LANDMARKS, SPECIAL_EVENTS  # noqa: F401  (tests check every party's and day's landmark exists)

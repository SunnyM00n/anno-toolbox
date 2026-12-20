"""The UI tests run with the synthetic menu's two missions on the mission map's whitelist (the real one is empty until a
mission's map is tested in the game: ``menudata2070.TESTED_MISSIONS``); a test of the empty default undoes it."""

import pytest


SYNTHETIC_MISSIONS = frozenset({3001000, 3003000})  # ``tests.ui.menufakes`` MISSION_ONE and MISSION_TWO



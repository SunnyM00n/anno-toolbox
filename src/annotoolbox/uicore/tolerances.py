"""The tolerances of the layout checks (``framerules``, ``overlapcheck``) and the share a picture comparison needs.
Each is a choice of our own [I], since no game states what counts as a fault; a tolerance never gets looser, and a
test pins each.
"""

from __future__ import annotations

TEXT_FIT_PX = 1.5  # [I] 1080p pixels a text may pass its box: a file's rounding and a font's rounded metrics
OUTSIDE_FRAME_PX = 8.0  # [I] a picture this far past the frame is more than a glow
OVERLAP_PX = 2.0  # [I] 1080p pixels two pieces may share at an edge: a file's rounding, a frame's soft rim
SHOWN_ALPHA = 0.05  # [I] an item fainter than this is not seen (a hover glow at rest)
# [I] the share of compared elements that pass for a scene to pass (``pixelcompare``): room for a world behind a
# see-through edge, none for a wrong frame; no game states one
SCENE_SHARE = 0.95

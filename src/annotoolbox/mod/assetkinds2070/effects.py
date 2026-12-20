"""The effect and feedback kinds of 2070's asset sheet: what the island shows and does on its own.

The feedback objects are the figures and effects a building sends out; the ambient sets, the info layer icons and the
targets are the scenery and the markers of the view (docs/reference/asset-patterns.md, "Anno 2070").
"""

from __future__ import annotations

from ..patternkind2070 import kind

AREA = "effects"

KINDS = (
    kind(
        "effect-feedback-object",
        AREA,
        "a feedback object: figures, effects and dying objects",
        "FeedbackMetaObject",
        "SimpleFeedbackBuilding",
        "SimpleFeedbackObject",
        "DyingObject",
    ),
    kind("effect-ambient", AREA, "an ambient set: the light and the atmosphere", "Ambient"),
    kind("effect-infolayer", AREA, "an info layer icon or layer", "InfoLayerIcon", "SimpleInfolayer"),
    kind("effect-target", AREA, "a target marker", "Target"),
    kind("effect-flotsam", AREA, "flotsam on the water", "Flotsam"),
    kind("effect-video", AREA, "an object that plays a video", "SimpleVideoObject"),
)

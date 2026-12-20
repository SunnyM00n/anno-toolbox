"""The scenery kinds of 2205's asset sheet: props and visual objects, the editor's areas and paths, the sound emitters.

None of these has game rules; they place a model, a sound or an area on the ground.
"""

from __future__ import annotations

from ..patternkind2205 import kind

AREA = "scenery"

KINDS = (
    kind("scenery-prop", AREA, "a prop or a visual object of the ground", "Prop", "VisualObject", "VisualObjectEditor"),
    kind(
        "scenery-sound-emitter",
        AREA,
        "a sound emitter of the scenery or the atmosphere",
        "VisualSoundEmitter",
        "AtmosphereSoundEmitter",
    ),
    kind(
        "scenery-area",
        AREA,
        "an area the editor paints: ambient, music, fog, water blockers, lakes and rivers with their paths",
        "AmbientArea",
        "MusicArea",
        "FogBank",
        "BezierPath",
        "Lake",
        "River",
        "RemovableWaterBlocker",
        "StaticBlockingObject",
    ),
    kind(
        "scenery-camera",
        AREA,
        "a camera, a camera sequence marker and the meta sequences, and a comment box of the editor",
        "Camera",
        "CameraSequenceMarker",
        "CameraSequenceMeta",
        "CommentBox",
    ),
    kind(
        "scenery-feedback-object",
        AREA,
        "an object that gives feedback and the object that dies",
        "FeedbackController",
        "FeedbackObject",
        "Dying",
        "Portrait",
    ),
)

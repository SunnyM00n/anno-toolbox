"""The scenery system of 2205's reference sheet: props, feedback objects, sound emitters, areas and cameras.

What a session's map places besides buildings, and the objects the city traffic's feedback shows
(docs/system-patterns-2205.md, "What no system covers yet"). Nothing here was run in the game.
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "scenery",
        "scenery",
        "Props and visual objects, feedback objects, sound emitters, the map's areas and the cameras",
        features=(
            SSelector("Prop"),
            SSelector("VisualObject"),
            SSelector("VisualObjectEditor"),
            SSelector("FeedbackController"),
            SSelector("FeedbackObject"),
            SSelector("Dying"),
            SSelector("Portrait"),
            SSelector("VisualSoundEmitter"),
            SSelector("AtmosphereSoundEmitter"),
            SSelector("AmbientArea"),
            SSelector("MusicArea"),
            SSelector("FogBank"),
            SSelector("BezierPath"),
            SSelector("Lake"),
            SSelector("River"),
            SSelector("RemovableWaterBlocker"),
            SSelector("StaticBlockingObject"),
            SSelector("Camera"),
            SSelector("CameraSequenceMarker"),
            SSelector("CameraSequenceMeta"),
            SSelector("CommentBox"),
        ),
        kinds=(
            "scenery-prop",
            "scenery-feedback-object",
            "scenery-sound-emitter",
            "scenery-area",
            "scenery-camera",
        ),
        facts=(
            "A visual object (VisualObject 291, VisualObjectEditor 26) and a prop (Prop 62) are the ground's models: a"
            " mesh placement (on water, on a slope), an object position (dynamic or unmanaged) and a default sequence"
            " (walk, work or fight).",
            "The feedback objects are the people and things the traffic shows (FeedbackController 3, FeedbackObject 3,"
            " Dying 1) and the portraits of the speakers (Portrait, 32, with an ambient name).",
            "A sound emitter is placed (VisualSoundEmitter 4) or an atmosphere (AtmosphereSoundEmitter 10); the areas are"
            " the ambient area, the music area, two fog banks, a bezier path with a lake and a river, a water blocker and"
            " four static blocking objects.",
            "The cameras are a camera (1), a sequence marker (1), five sequence metas and a comment box for the editor.",
        ),
    ),
)

"""The feedback actor, effect, sequence and character kinds of the asset reference sheet.

Each kind picks 117's assets by template. 117 has no ``Audio`` or ``SoundBank`` asset, so the sound assets have no
kind (docs/reference/asset-patterns.md).
"""

from __future__ import annotations

from ..patternkind117 import SKind, SSelector

AREA = "actors"

KINDS = (
    SKind(
        "actor-inhabitant",
        AREA,
        "an inhabitant: the walking, driving or sailing figure of a feedback unit (a resident, a cart, a worker)",
        (SSelector("Inhabitant"),),
    ),
    SKind(
        "actor-traffic-unit",
        AREA,
        "a traffic feedback unit: the street figure a residence or a market sends out",
        (SSelector("TrafficFeedbackUnit"),),
    ),
    SKind(
        "actor-unit-class",
        AREA,
        "a feedback unit class: how many figures of which sort a building group sends out",
        (SSelector("FeedbackUnitClass"),),
    ),
    SKind(
        "actor-building-group",
        AREA,
        "a feedback building group: the buildings a feedback unit class is tied to",
        (SSelector("FeedbackBuildingGroup"),),
    ),
    SKind(
        "actor-bird",
        AREA,
        "a bird: a flying figure",
        (SSelector("Bird"),),
    ),
    SKind(
        "actor-land-animal",
        AREA,
        "a land animal",
        (SSelector("LandAnimal"),),
    ),
    SKind(
        "actor-narrative-character",
        AREA,
        "a narrative character: a participant that owns no objects and speaks in sequences",
        (SSelector("Participant Narrative Character (Can Not Own Objects)"),),
    ),
    SKind(
        "actor-pamsy-base",
        AREA,
        "a PaMSy master template: the voice, portrait and sequence set of a kind of participant",
        (SSelector("PaMSy_Base"),),
    ),
    SKind(
        "actor-third-person",
        AREA,
        "a third person character the player walks in a scene",
        (SSelector("ThirdPersonCharacter"),),
    ),
    SKind(
        "effect-effect",
        AREA,
        "an effect: a timed change of a value or a state",
        (SSelector("Effect"),),
    ),
    SKind(
        "effect-visual-config",
        AREA,
        "a visual effect configuration: particles bound to a scene object",
        (SSelector("VisualEffectConfig"),),
    ),
    SKind(
        "effect-dummy",
        AREA,
        "a dummy effect: a smoke or a fire that stands on an object",
        (SSelector("EffectDummy"),),
    ),
    SKind(
        "sequence-sequence",
        AREA,
        "a sequence: the timed steps (a cue, a camera, a line) of a notification or a quest",
        (SSelector("Sequence"),),
    ),
    SKind(
        "sequence-speech-bubble",
        AREA,
        "a speech bubble sequence over an object",
        (SSelector("SequenceSpeechBubble"),),
    ),
    SKind(
        "sound-audio-spot",
        AREA,
        "an audio spot: a placed ambient sound",
        (SSelector("AudioSpots"),),
    ),
    SKind(
        "sound-visual-emitter",
        AREA,
        "a visual sound emitter: a sound that follows a scene object",
        (SSelector("VisualSoundEmitter"),),
    ),
)

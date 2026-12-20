"""What one frame of the model view shows (``SViewState``): the look, the switches, the time and which parts, lights
and effects show at it. The window changes it, ``modelrender.CModelRenderer`` draws it. No Qt."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from ..render import nativelook
from .modellights import under
from .states import SStates


@dataclass
class SViewState:
    """What a frame shows: the look, shadows, the ground, wireframe, effects, the time (seconds into the sequence or
    animation), the parts hidden and selected (config node paths: a node hides or selects every part below it)."""

    look: str = nativelook.PLAIN
    scheme: str = "light"
    shadows: bool = True
    ground: bool = True
    wireframe: bool = False
    particles: bool = True
    # an effect a sequence starts shows only in its windows; False in views with no sequence player
    gate_effects: bool = True
    time: float = 0.0
    animation: dict = field(default_factory=dict)  # part node -> (file, the time it started at, scale, loops)
    hidden: frozenset = frozenset()
    selected: str | None = None
    night: bool = False  # the game's look at night: its lights shine
    switches: dict = field(default_factory=dict)  # the own-shader frame's parts switched off (nativelook.FEATURES)
    states: SStates = field(default_factory=SStates)  # the condition bits the sequence holds (modelkit.states)
    cloth: bool = False  # cloths simulated (modelkit.clothplay), else drawn at rest
    torn: bool = False  # the object damaged: a cloth that may tear lets its white pins go
    quality: object = None  # the rendering quality of 117 and 1800 (render.quality.SQuality; None: the best)
    # the view's clock (monotonic seconds) this frame and when ``night`` last switched: the time slices' fade
    now: float = 0.0
    night_changed: float = -math.inf
    clock: tuple[int, int, int] | None = None  # the local hour, minute, second (the clock alignments); None: 12:00:00

    def shows(self, thing) -> bool:
        """Whether a part, effect, light or decal shows this frame: not hidden, its masks met, its time slices'
        fade above 0, an effect a sequence starts inside one of its windows."""
        started = self._started_slot(thing)
        return (
            not under(thing.node, self.hidden)
            and self.states.shown(thing.when)
            and self.fade(thing) > 0
            and (started < 0 or self.states.effect_age(started) is not None)
        )

    def _started_slot(self, thing) -> int:
        """The slot a sequence starts ``thing`` by, -1 for a thing no sequence starts or where none is played."""
        return getattr(thing, "started", -1) if self.gate_effects else -1

    def effect_seconds(self, effect) -> float:
        """The seconds into an effect's play: the view's time, or for one a sequence starts the time since its
        element began (``SStates.effect_age``)."""
        started = self._started_slot(effect)
        age = self.states.effect_age(started) if started >= 0 else None
        return self.time if age is None else age

    def fade(self, thing) -> float:
        """How far a thing's time slices let it show (0..1): its fade after the last switch of ``night``
        (``modelkit.states``; the light's colour and an effect's alpha are scaled by it)."""
        return self.states.day_night(thing.times, self.night, self.now - self.night_changed)

    def fading(self, longest: float) -> bool:
        """Whether a switch of ``night`` may still be fading (``longest``: the scene's longest ``FadeTime``)."""
        return self.now - self.night_changed < longest

    def light_color(self, lamp) -> tuple[float, float, float]:
        """A config light's colour this frame: its graph's at ``time``, faded by its time slices."""
        k = self.fade(lamp)
        red, green, blue = lamp.color_at(self.time)
        return float(red) * k, float(green) * k, float(blue) * k

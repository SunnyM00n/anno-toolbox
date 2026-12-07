"""The ``BackgroundController`` component: a scene's request for a blurred or darkened backdrop. It computes no
property; ``hint`` and ``hint_of`` read what it asks for (where the blur and the darken scene go, how dark).
``uiengine.backdrop`` puts those scenes under the scene in the preview (docs/ui/117/world-effects.md).
"""

from __future__ import annotations

from dataclasses import dataclass

from .core import SComponentKind, SComponentView
from .interaction import value

BACKGROUND_CONTROLLER_GUID = "db640228"
DARKEN_POSITION, DARKEN_INTENSITY, BLUR_POSITION = 0x7CE9808B, 0x72829E54, 0x7F0C8839
# the entries of the engine's BackgroundPosition and Rating enums (docs/formats/enums-117.md)
INVALID, NO_LEVEL = 0x52C37961, 0x531F5663
POSITIONS = {INVALID: "Invalid", 0x5675499D: "UnderThisScene", 0x5FE2A205: "UnderLastScene"}
LEVELS = {NO_LEVEL: 0, 0x51792804: 1, 0x5F324A5B: 2, 0x5F03B5A8: 3, 0x5ABE26ED: 4}  # None, Level1 .. Level4


@dataclass(frozen=True)
class SBackgroundHint:
    """What a scene asks of its backdrop: the position names ("Invalid" asks for none) and the darken level 0 to 4."""

    darken_position: str
    darken_level: int
    blur_position: str

    @property
    def asks_for_backdrop(self) -> bool:
        return self.darken_position != "Invalid" or self.blur_position != "Invalid"


def _named(darken, level, blur) -> SBackgroundHint | None:
    if not (isinstance(darken, int) and isinstance(level, int) and isinstance(blur, int)):
        return None
    darken_name, level_number, blur_name = POSITIONS.get(darken), LEVELS.get(level), POSITIONS.get(blur)
    if darken_name is None or level_number is None or blur_name is None:
        return None
    return SBackgroundHint(darken_name, level_number, blur_name)


def hint(view: SComponentView) -> SBackgroundHint | None:
    """The request as the scene holds it (written, stored or declared); None where a value is none of the enum's."""
    return _named(*(view.held(pid) for pid in (DARKEN_POSITION, DARKEN_INTENSITY, BLUR_POSITION)))


def hint_of(hit, uid: int) -> SBackgroundHint | None:
    """The request of the component ``uid`` on a placed widget (what a binding wrote, else what the file stores, else
    the declared ``Invalid`` and ``None``: no instance of the game stores a value); None for a value of no entry."""
    return _named(
        value(hit, uid, DARKEN_POSITION, INVALID), value(hit, uid, DARKEN_INTENSITY, NO_LEVEL),
        value(hit, uid, BLUR_POSITION, INVALID),
    )  # fmt: skip


def level_entry(level: int) -> int:
    """The ``Rating`` entry of a darken level 0 to 4 (what the darken scene's intensity takes)."""
    return next(entry for entry, number in LEVELS.items() if number == level)


KIND = SComponentKind(BACKGROUND_CONTROLLER_GUID)  # no output: the component is read through ``hint``

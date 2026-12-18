"""What a value of a UI property is: its kind and its unit, whatever the source calls it.

``SValueType`` is the type of one property; the source keeps its own stored form and maps it at its boundary.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class EValueKind(Enum):
    """The kinds of value a property holds."""

    NUMBER = "number"
    BOOL = "bool"
    TEXT = "text"
    COLOR = "color"
    VECTOR = "vector"
    PICTURE = "picture"
    FONT = "font"
    ENUM = "enum"
    REFERENCE = "reference"
    EVENT = "event"


class EUnit(Enum):
    """What a number is counted in; ``REFERENCE_PX`` is in the pixels of the source's reference size."""

    NONE = "none"
    REFERENCE_PX = "reference_px"
    FRACTION = "fraction"
    DEGREES = "degrees"
    SECONDS = "seconds"


@dataclass(frozen=True)
class SValueType:
    """A property's type: its kind, its unit, the names of an enum's items and the reference size a pixel is of."""

    kind: EValueKind
    unit: EUnit = EUnit.NONE
    enum_names: tuple[str, ...] = ()
    reference_px: tuple[float, float] | None = None

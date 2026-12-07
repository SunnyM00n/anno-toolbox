"""The ``Math`` component: ``SquareRoot`` and ``Square`` of its ``Value``. Start at ``KIND``."""

from __future__ import annotations

import math

from .core import SComponentKind, SComponentView

MATH_GUID = "243b4a0e"
VALUE, SQUARE_ROOT, SQUARE = 0x7DB04108, 0x71B4D9F5, 0x7C1F6B7D


def _value(view: SComponentView) -> float | None:
    found = view.given(VALUE)
    return float(found) if isinstance(found, (int, float)) else None


def square_root(view: SComponentView) -> float | None:
    """The root of a positive ``Value``, 0 for any other (docs/ui/117/components.md "Computed components")."""
    value = _value(view)
    return None if value is None else (math.sqrt(value) if value > 0 else 0.0)


def square(view: SComponentView) -> float | None:
    value = _value(view)
    return None if value is None else value * value


KIND = SComponentKind(MATH_GUID, {SQUARE_ROOT: square_root, SQUARE: square})

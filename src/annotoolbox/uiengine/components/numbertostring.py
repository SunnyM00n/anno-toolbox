"""The ``NumberToString`` component: ``EntryFloat`` written as ``ReturnString``. Start at ``KIND``."""

from __future__ import annotations

import math
import struct

from .core import SComponentKind, SComponentView

NUMBER_TO_STRING_GUID = "3cfe5969"
RETURN_STRING, ENTRY_FLOAT, PRECISION, IGNORE_PRECISION = 0x7E203657, 0x7AB17C97, 0x7EAA01CD, 0x78DB86F9
MAX_PRECISION = 64  # the game writes nothing above it


def return_string(view: SComponentView) -> str | None:
    """The number as C's ``%d`` (a whole one with ``IgnorePrecisionIfInteger``) or ``%.*f`` writes it: a decimal
    point and no thousands separator, whatever the language."""
    value = view.given(ENTRY_FLOAT)
    if not isinstance(value, (int, float)) or not math.isfinite(value) or abs(value) > 3.4e38:
        return None
    value = struct.unpack("<f", struct.pack("<f", value))[0]  # the property is a 32-bit float
    if view.held(IGNORE_PRECISION) and value.is_integer():
        return f"{int(value)}"
    found = view.held(PRECISION)
    precision = int(found) if isinstance(found, (int, float)) else 0
    return f"{value:.{precision}f}" if 0 <= precision <= MAX_PRECISION else None


KIND = SComponentKind(NUMBER_TO_STRING_GUID, {RETURN_STRING: return_string})

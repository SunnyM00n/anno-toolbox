"""A sequence file of 2070's interface played: the part an event starts and each property's value at a time.

Start at ``part_of`` (the stretch of a sequence an event plays) and ``value_at`` (a property at a time of the
sequence, 0 to 1). The reader is ``gui2070.parse_sequence``. How the program interpolates the keys is not read: the
handles and the time they are measured in are [I] (docs/ui/old-gui-engine.md §1.7, "As built").
"""

from __future__ import annotations

from dataclasses import dataclass

from ..sources.assetdb import decimal
from .gui2070 import SSequence

Value = float | tuple[float, float, float]  # a number, or an RGB colour (``RGBColor``) as fractions


@dataclass(frozen=True)
class SPart:
    """The stretch of a sequence an event plays: from its marker to the next one [I], in sequence time (0 to 1)."""

    start: float
    end: float
    is_looping: bool = False


def part_of(sequence: SSequence, event: str) -> SPart | None:
    """What ``event`` plays: from the marker of that name to the next marker's time, else to the end; None without
    such a marker. [I] A looping marker plays its part over and over."""
    found = next((marker for marker in sequence.markers if marker.name.lower() == event.lower()), None)
    if found is None:
        return None
    later = [marker.time for marker in sequence.markers if marker.time > found.time]
    return SPart(found.time, min(later, default=1.0), found.is_looping)


def properties(sequence: SSequence) -> list[str]:
    """The properties a sequence animates, in the order its tracks name them."""
    return list(dict.fromkeys(name for track in sequence.tracks for _, keys in track for name in keys))


def _key_value(entry: object, base: Value) -> Value | None:
    """A key's entry as a value: ``valueabs``, or ``base`` plus ``valueoffset`` (``valuetype`` 0), or an RGB colour."""
    if not isinstance(entry, dict):
        return None
    if "R" in entry:
        return tuple(decimal(entry.get(channel), 0.0) for channel in "RGB")  # type: ignore[return-value]
    if str(entry.get("valuetype", "")).strip() == "0":
        return (base if isinstance(base, (int, float)) else 0.0) + decimal(entry.get("valueoffset"), 0.0)
    return decimal(entry.get("valueabs"), 0.0)


def _bezier(first: float, second: float, u: float) -> float:
    """A cubic Bezier from 0 to 1 with the middle control values ``first`` and ``second``."""
    return 3 * (1 - u) ** 2 * u * first + 3 * (1 - u) * u * u * second + u**3


def shaped(out_handle: tuple[float, float], in_handle: tuple[float, float], share: float) -> float:
    """The share of the value reached at the share ``share`` of a segment's time. ``out_handle`` is the earlier key's
    (outX, outY), ``in_handle`` the later key's (inX, inY), both as shares of the segment [I]; without a handle the
    control point lies on the straight line, so two empty ones give a straight line."""
    if out_handle == (0.0, 0.0) and in_handle == (0.0, 0.0):
        return share
    first = out_handle if out_handle != (0.0, 0.0) else (1 / 3, 1 / 3)
    second = (1.0 + in_handle[0], 1.0 + in_handle[1]) if in_handle != (0.0, 0.0) else (2 / 3, 2 / 3)
    first_x, second_x = (max(0.0, min(1.0, point[0])) for point in (first, second))
    low, high = 0.0, 1.0
    for _ in range(40):  # [I] the Bezier's x is the time: solve it for the curve's parameter
        middle = (low + high) / 2
        low, high = (middle, high) if _bezier(first_x, second_x, middle) < share else (low, middle)
    return _bezier(first[1], second[1], (low + high) / 2)


def _mixed(first: Value, second: Value, share: float) -> Value:
    if isinstance(first, tuple) and isinstance(second, tuple):
        return tuple(a + (b - a) * share for a, b in zip(first, second, strict=True))  # type: ignore[return-value]
    if isinstance(first, tuple) or isinstance(second, tuple):
        return second
    return first + (second - first) * share


def _track_keys(sequence: SSequence, index: int, name: str, base: Value) -> list[tuple[float, Value, tuple]]:
    """One track's keys of a property: (time, value, handles), in time order."""
    handles = sequence.handles[index] if index < len(sequence.handles) else []
    out = []
    for position, (time, keys) in enumerate(sequence.tracks[index]):
        value = _key_value(keys.get(name), base)
        if value is not None:
            own = handles[position].get(name) if position < len(handles) else None
            out.append((time, value, own or (0.0, 0.0, 0.0, 0.0)))
    return sorted(out, key=lambda key: key[0])


def value_at(sequence: SSequence, name: str, time: float, base: Value = 0.0) -> Value | None:
    """Property ``name`` at ``time`` (0 to 1): between its two keys, held before the first and after the last. ``base``
    is the widget's value when the sequence started (an offset key counts from it). [I] Several tracks with the same
    property: the last track that has it counts. None when no key names it."""
    found = None
    for index in range(len(sequence.tracks)):
        keys = _track_keys(sequence, index, name, base)
        if not keys:
            continue
        before = [key for key in keys if key[0] <= time]
        after = [key for key in keys if key[0] > time]
        if not before or not after:
            found = (before[-1] if before else after[0])[1]
            continue
        (start, first, first_handles), (end, second, second_handles) = before[-1], after[0]
        share = (time - start) / (end - start) if end > start else 1.0
        found = _mixed(first, second, shaped(first_handles[2:], second_handles[:2], share))
    return found

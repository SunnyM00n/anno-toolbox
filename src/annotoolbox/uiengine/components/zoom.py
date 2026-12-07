"""``Zoom``: pan and zoom of a map area, the minimap's and the macro map's (components.md "Zoom"). The game moves
``Scale`` towards ``ScaleTarget`` by 2 a second and keeps it within ``MinimumScale`` and ``MaximumScale``; at rest
``Scale`` is the target. What sets the target (the wheel, ``CycleZoomSteps``) lies in code the preview cannot read, so
[I] the wheel over the widget changes the scale by ``MouseWheelZoomStep`` per notch, ``Position`` moves so that the point
under the pointer stays under it, and ``CycleZoomSteps`` goes to the next step and, from the largest, back to the
smallest. ``LocalCursorPosition`` is the pointer in the widget's units. A step sets ``ScaleTarget`` and starts a
``SGlide``: ``step`` moves ``Scale`` to it by ``GLIDE_SPEED`` a second [E] and ``Position`` with it,
so that the anchor point stays under the pointer all the way.
"""

from __future__ import annotations

from dataclasses import dataclass

from .interaction import is_true, value

GUID = "73bbbbdc"
GLIDE_SPEED = 2.0  # scale units a second (Anno117.exe, round 8: the same for every Zoom)
MIN_SCALE, MAX_SCALE, STEP, ZOOM_SPEED = 0x7FA7936D, 0x7702E46B, 0x7B324125, 0x75E690C4
CURSOR, POSITION, SCALE, UNSCALED = 0x70304622, 0x7A863A6C, 0x700A52A6, 0x783B135D
CYCLE, ORIGIN_CENTRE, IS_FOCUSED, SCALE_TARGET = 0x7CF8706E, 0x79E5F182, 0x7A73F5B8, 0x7AAC66BA


def _scale(hit, uid: int) -> float | None:
    held = value(hit, uid, SCALE)
    return float(held[0]) if isinstance(held, (tuple, list)) and held else None


def _limits(hit, uid: int) -> tuple[float, float, float] | None:
    low, high, step = (value(hit, uid, property_id) for property_id in (MIN_SCALE, MAX_SCALE, STEP))
    if low is None or high is None or step is None:
        return None
    return float(low), float(high), float(step)


def cursor(hit, uid: int, fraction: tuple[float, float]) -> tuple[float, float, float]:
    """The pointer in the widget's units from its place as a fraction of the widget's box (the centre is the origin
    where ``OriginIsCenter``)."""
    width, height = value(hit, uid, UNSCALED, hit.size) or hit.size
    shift = 0.5 if is_true(hit, uid, ORIGIN_CENTRE, False) else 0.0
    return ((fraction[0] - shift) * float(width), (fraction[1] - shift) * float(height), 0.0)


def zoomed(hit, uid: int, scale: float, fraction: tuple[float, float]) -> dict | None:
    """The values (property id -> value) that stand the widget at ``scale`` (kept within its limits) with the point
    under ``fraction`` of its box fixed; None where nothing changes or the widget lacks a scale or limits."""
    held, limits = _scale(hit, uid), _limits(hit, uid)
    if held is None or limits is None or held == 0:
        return None
    new = min(max(scale, limits[0]), limits[1])
    if abs(new - held) < 1e-9:
        return None
    point, factor = cursor(hit, uid, fraction), new / held
    old = (*value(hit, uid, POSITION, (0.0, 0.0, 0.0)), 0.0, 0.0)
    position = (point[0] - (point[0] - old[0]) * factor, point[1] - (point[1] - old[1]) * factor, float(old[2]))
    depth = (*value(hit, uid, SCALE, (1.0, 1.0, 1.0)), 1.0, 1.0)[2]
    return {SCALE: (new, new, float(depth)), POSITION: position, SCALE_TARGET: new}


def _aimed(hit, uid: int) -> float | None:
    """Where the zoom is heading: its ``ScaleTarget`` while a glide runs, else its ``Scale``."""
    target = value(hit, uid, SCALE_TARGET)
    if isinstance(target, (int, float)) and not isinstance(target, bool) and target > 0:
        return float(target)
    return _scale(hit, uid)


def wheeled(hit, uid: int, steps: int, fraction: tuple[float, float]) -> dict | None:
    """``zoomed`` after the wheel turned ``steps`` notches over the point ``fraction`` of the widget's box, counted
    from the target a glide is heading for."""
    held, limits = _aimed(hit, uid), _limits(hit, uid)
    if held is None or limits is None:
        return None
    return zoomed(hit, uid, held + steps * limits[2], fraction)


def cycled(hit, uid: int) -> dict | None:
    """``zoomed`` to the next step of ``CycleZoomSteps``, about the widget's centre; past the last it goes back to the
    smallest scale."""
    held, limits = _aimed(hit, uid), _limits(hit, uid)
    if held is None or limits is None:
        return None
    following = held + limits[2] if limits[2] > 0 and held + limits[2] <= limits[1] + 1e-9 else limits[0]
    return zoomed(hit, uid, following, (0.5, 0.5))


@dataclass
class SGlide:
    """A zoom under way: the point of the widget that stays under the pointer (``anchor``, in its units), where
    ``Position`` and ``Scale`` were when it began, the scale it moves to and the limits it stays within."""

    anchor: tuple[float, float]
    origin: tuple[float, float, float]
    scale: float
    target: float
    limits: tuple[float, float]


def begin(hit, uid: int, end: dict, fraction: tuple[float, float]) -> SGlide | None:
    """The glide to the end state ``end`` (what ``zoomed`` returned), None where the widget has no scale or limits."""
    held, limits = _scale(hit, uid), _limits(hit, uid)
    if held is None or limits is None or held == 0:
        return None
    point = cursor(hit, uid, fraction)
    old = (*value(hit, uid, POSITION, (0.0, 0.0, 0.0)), 0.0, 0.0)
    return SGlide((point[0], point[1]), (float(old[0]), float(old[1]), float(old[2])), held, end[SCALE_TARGET],
                  (limits[0], limits[1]))  # fmt: skip


def step(glide: SGlide, now: float, seconds: float, depth: float = 1.0) -> tuple[dict, bool]:
    """The values (property id -> value) after ``seconds`` more of gliding from the scale ``now``, and whether it has
    arrived. ``Scale`` moves by ``GLIDE_SPEED`` a second, snapping once it is closer than a step, within the limits;
    ``Position`` keeps the anchor where it was."""
    reach = GLIDE_SPEED * max(0.0, seconds)
    gap = glide.target - now
    new = glide.target if abs(gap) <= reach else now + (reach if gap > 0 else -reach)
    new = min(max(new, glide.limits[0]), glide.limits[1])
    factor = new / glide.scale
    x, y = glide.anchor
    position = (x - (x - glide.origin[0]) * factor, y - (y - glide.origin[1]) * factor, glide.origin[2])
    return {SCALE: (new, new, float(depth)), POSITION: position}, abs(glide.target - new) < 1e-9

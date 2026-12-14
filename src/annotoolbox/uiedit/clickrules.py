"""Whether a widget takes a click in Anno 117, and which flag shows it: the answers the UI editor's Inspector gives
for the selected widget, with the reason and its evidence mark. No Qt.

``takes_clicks(found)`` is the verdict in the order of the game's hit test (docs/ui/117/input.md, "The hit test");
the rules are asked of the UI engine (``playstate.is_scale_zero``, ``hitarea.shape_of``, ``playinput``), not written
again. ``flags_of`` lists the flag bindings that write a widget's ``Visible`` or ``Scale``; ``flag_key`` finds the
sample value a flag reads. docs/ui-editor.md, "Visibility and input".
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from types import SimpleNamespace

from ..formats import phoenixedit
from ..infra.i18n import N_
from ..uiengine import arrange, bindings, elements, fields, layout, placeholders, playstate, scope
from ..uiengine.components import hitarea
from ..uiengine.playstate import SHit

FILE, PROGRAM, OURS = "F", "E", "I"  # the evidence marks a line shows (docs/evidence.md)
YES, NO, PART = "yes", "no", "part"
EDGE = 1e-6  # a box that ends this close to a parent's edge lies inside it
VISIBLE, SCALE = phoenixedit.BUILTIN["Visible"], phoenixedit.BUILTIN["Scale"]
ALPHA = phoenixedit.BUILTIN["AlphaTint"]
SHAPES = {hitarea.RECT: "Rect", hitarea.ROUNDED: "RoundedRect", hitarea.CIRCLE: "Circle", hitarea.NONE: "None"}


@dataclass(frozen=True)
class SVerdict:
    """An answer of the "Takes clicks?" line: ``answer`` (``YES``, ``NO``, ``PART``), the reason as a string id with
    its ``fields``, and the evidence mark of the rule that decided."""

    answer: str
    why: str
    mark: str
    fields: dict = field(default_factory=dict)


@dataclass(frozen=True)
class SFound:
    """What the verdict reads: the selected ``element``, the widgets above it nearest first (its file's, then the
    containers that place its file), the layout's record of it (``playstate.SHit`` of ``frame.picks``, None where
    nothing of it was laid out) and the records of what lies above it, by trail."""

    element: elements.SElement
    above: tuple = ()
    record: SHit | None = None
    records: dict = field(default_factory=dict)


def _is_shown(element: elements.SElement) -> bool:
    return bool(fields.get(element.node, "Visible", True))


def kid_of(record) -> SimpleNamespace:
    """A layout record as the engine's rules read a placed child (its element and the values it was placed with)."""
    return SimpleNamespace(overrides=record.values, element=record.element)


def area_is_none(record) -> bool:
    """Whether the recorded widget's ``HitArea`` is of shape none (the engine's reading of the shape)."""
    uid = arrange.components(record.element.node).get(hitarea.GUID)
    return uid is not None and hitarea.shape_of(record.values, uid) == hitarea.NONE


def _cut_above(found: SFound, record: SHit) -> SVerdict | None:
    """The widget above the record that keeps the input from it: a ``Scale`` of 0, or a container's ``HitArea`` of
    none; the nearest one."""
    trail = record.trail
    for length in range(len(trail) - 1, 0, -1):
        above = found.records.get(trail[:length])
        if above is None:
            continue
        name = {"name": getattr(above.element, "name", "") or ""}
        if playstate.is_scale_zero(kid_of(above)):
            return SVerdict(NO, N_("ui.clicks_no_parent_scale"), PROGRAM, name)
        if area_is_none(above):
            return SVerdict(NO, N_("ui.clicks_no_parent_area"), PROGRAM, name)
    return None


def _name_of(found: SFound, record: SHit, box: tuple) -> str:
    """The name of the widget above ``record`` whose box is ``box`` (matrix, size): found among the records above
    it by that box, "" where the layout left no record of it (the boxes above and the widgets above are two lists)."""
    for length in range(len(record.trail) - 1, 0, -1):
        above = found.records.get(record.trail[:length])
        if above is not None and (above.matrix, tuple(above.size)) == (box[0], tuple(box[1])):
            return getattr(above.element, "name", "") or ""
    return ""


def _outside(found: SFound, record: SHit) -> SVerdict | None:
    """What the boxes above do to the record's box: no point of it is reached where it does not touch one of them
    (the nearest such box decides), and only a part of it where it reaches past one."""
    left, top, right, bottom = layout.bounds(record.matrix, *record.size)
    partly = None
    for box in reversed(record.reach):  # the nearest box first
        box_left, box_top, box_right, box_bottom = layout.bounds(box[0], *box[1])
        name = _name_of(found, record, box)
        if right < box_left or left > box_right or bottom < box_top or top > box_bottom:
            why = N_("ui.clicks_no_outside") if name else N_("ui.clicks_no_outside_unnamed")
            return SVerdict(NO, why, PROGRAM, {"name": name} if name else {})
        is_inside = (
            left >= box_left - EDGE
            and top >= box_top - EDGE
            and right <= box_right + EDGE
            and bottom <= box_bottom + EDGE
        )
        if not is_inside and partly is None:
            why = N_("ui.clicks_partly") if name else N_("ui.clicks_partly_unnamed")
            partly = SVerdict(PART, why, PROGRAM, {"name": name} if name else {})
    return partly


def takes_clicks(found: SFound) -> SVerdict:
    """Whether the game's hit test reaches the widget, by the first rule that decides (the module's docstring). A
    widget the layout placed is judged by what it was placed with: one the file hides and a binding shows in this
    preview is shown, as the preview draws it; the file's ``Visible`` decides only where nothing of it was laid out."""
    record = found.record
    if record is None:
        if not _is_shown(found.element):
            return SVerdict(NO, N_("ui.clicks_no_hidden"), PROGRAM)
        hidden = next((above for above in found.above if not _is_shown(above)), None)
        if hidden is not None:
            return SVerdict(NO, N_("ui.clicks_no_parent_hidden"), PROGRAM, {"name": hidden.name})
        return SVerdict(NO, N_("ui.clicks_not_placed"), OURS)
    if record.values.get((VISIBLE,), True) is False:  # written so by a binding, and recorded all the same
        return SVerdict(NO, N_("ui.clicks_no_hidden"), PROGRAM)
    if playstate.is_scale_zero(kid_of(record)):
        return SVerdict(NO, N_("ui.clicks_no_scale"), PROGRAM)
    if area_is_none(record):
        return SVerdict(NO, N_("ui.clicks_no_area"), PROGRAM)
    if record.is_cut:
        return _cut_above(found, record) or SVerdict(NO, N_("ui.clicks_no_parent_cut"), PROGRAM)
    outside = _outside(found, record)
    if outside is not None:
        return outside
    if found.element.kind == "container":
        return SVerdict(PART, N_("ui.clicks_container"), OURS)
    if record.clips:
        return SVerdict(PART, N_("ui.clicks_masked"), OURS)
    alpha = record.values.get((ALPHA,), fields.get(found.element.node, "AlphaTint", 1.0))
    if isinstance(alpha, (int, float)) and not isinstance(alpha, bool) and alpha <= 0:
        return SVerdict(YES, N_("ui.clicks_yes_alpha"), PROGRAM)
    return SVerdict(YES, N_("ui.clicks_yes"), PROGRAM)


@dataclass(frozen=True)
class SFlag:
    """A flag binding that writes a widget's ``Visible`` or ``Scale``: the property's name, the flag's end and the
    operator's name; ``shown_when`` is the flag's state that shows the widget where the file says so (constants are
    written), else None."""

    target: str
    end: bindings.SEnd
    operator: str
    shown_when: bool | None = None


def _shown_when(binding: bindings.SBinding) -> bool | None:
    """The flag state at which a binding of constants writes true (the widget shows), None where it writes no
    constants or the same for both states."""
    values = [
        end.value[1] if end.kind == "constant" and isinstance(end.value, tuple) else None for end in binding.sources
    ]
    if binding.op_name == "IfTrueFalseAssign":
        on, off = (values + [None, None])[:2]
        return bool(on) if isinstance(on, bool) and isinstance(off, bool) and on != off else None
    written = values[0] if values else None
    if not isinstance(written, bool):
        return None
    return written if binding.op_name == "IfTrueAssign" else not written


def flags_of(graph: bindings.SGraph, guid: str | None) -> list[SFlag]:
    """The flag bindings of ``graph`` that write the ``Visible`` or the ``Scale`` of the instance ``guid``."""
    found = []
    for binding in graph.touching(guid) if guid else ():
        at = placeholders.condition_input(binding.op_name) if binding.op_name in scope.FLAG_OPERATORS else None
        if at is None or at >= len(binding.sources):
            continue
        for end in binding.targets:
            name = "Visible" if list(end.ids) == [VISIBLE] else "Scale" if list(end.ids) == [SCALE] else None
            if name is not None and end.instance == guid:
                when = _shown_when(binding) if name == "Visible" else None
                found.append(SFlag(name, binding.sources[at], binding.op_name, when))
    return found


def flag_key(seen: Callable[[], list[str]] | list[str], end: bindings.SEnd) -> str | None:
    """The sample value a flag's end reads, among the keys the last layout read: the one whose field ids are the
    end of the flag's path [I]; None where none or several fit (an own property, a binding that was not reached)."""
    keys = seen() if callable(seen) else seen
    ids = [f"{uid:08x}" for uid in end.ids] if end.kind == "path" else []
    fits = []
    for key in keys:
        tail = key.split("/")[1:]
        if tail and len(tail) <= len(ids) and ids[-len(tail) :] == tail:
            fits.append((len(tail), key))
    if not fits:
        return None
    longest = max(length for length, _key in fits)
    best = [key for length, key in fits if length == longest]
    return best[0] if len(best) == 1 else None

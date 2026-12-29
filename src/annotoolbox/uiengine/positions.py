"""The components that take a widget's place: ``PositionConverter`` (a point converted between its widget's own units
and the window's pixels through the widget's full transform) and ``Positioning`` (a shown target takes the first
source's pivot point, in its parent's units). Bindings run before widgets are placed, so ``layout.place`` places,
converts through each owner's world matrix (``collect``, ``resolved``) and places again with the outputs
(``CPositions``) until they hold.

docs/ui/117/layout.md "PositionConverter" and "Positioning".
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field

from ..formats import phoenixedit, phoenixfields
from ..uicore.matrices import Matrix, apply, invert
from .components import positioning
from .components.core import SComponentView, components_of
from .scopevalues import SGivenObject

GUID = "01e5a43d"
PIVOT = phoenixedit.BUILTIN["PivotPoint"]
ANNOUNCES, WANTS = "announces", "wants"  # the last part of a ``Positioning`` record's key: a source, a target
CONVERSION, GLOBAL_CONVERSION, INPUT, OUTPUT = 0x7F2C6701, 0x7CC07CF4, 0x7FDE2700, 0x7436492F
LOCAL_TO_GLOBAL, GLOBAL_TO_LOCAL = 0x54DBC889, 0x5F418813  # halo.PositionConversionType
PLACED = 0x0FFFFFF3  # the key of a file's inputs that holds its conversions' outputs (below every id the files use)
PASSES = 4  # [I] placings more than the first at most, for outputs that feed another conversion's input


class CPositions:
    """The conversions' outputs by the placing they were computed at (``playstate.Trail``), kept from the last
    placing: the game recomputes them every frame."""

    def __init__(self) -> None:
        self.m_values: dict[
            tuple, tuple
        ] = {}  # trail -> (((target GUID or None, component id, property id or None, copy index or None), output), ...)
        self.m_key: str | None = None  # the open file they belong to
        # id(node) -> (node, its ``PositionConverter`` ids, its ``Positioning`` ids)
        self.m_owners: dict[int, tuple[dict, list[int], list[int]]] = {}

    def clear(self) -> None:
        """Forget every output and owner: the files or the view changed."""
        self.m_values.clear()
        self.m_owners.clear()
        self.m_key = None

    def opened(self, key: str) -> None:
        """The file being placed: another file's outputs and owners are dropped (an owner keeps its node alive)."""
        if key != self.m_key:
            self.m_values.clear()
            self.m_owners.clear()
            self.m_key = key

    def _held(self, node: dict) -> tuple[dict, list[int], list[int]]:
        hit = self.m_owners.get(id(node))  # pattern: ok (the node is kept beside and compared)
        if hit is None or hit[0] is not node:
            found = components_of(node)
            conversions = [uid for guid, uid in found if guid == GUID]
            positioners = [uid for guid, uid in found if guid == positioning.POSITIONING_GUID]
            hit = self.m_owners[id(node)] = (node, conversions, positioners)  # pattern: ok (the same)
        return hit

    def owners(self, node: dict) -> list[int]:
        """The ids of the ``PositionConverter`` components on a widget."""
        return self._held(node)[1]

    def positioners(self, node: dict) -> list[int]:
        """The ids of the ``Positioning`` components on a widget."""
        return self._held(node)[2]

    def given(self, memo, trail: tuple | None, inputs: dict) -> dict:
        """``inputs`` with the outputs for the file placed at ``trail`` (None: a measure, which has no place); what
        is being computed depends on them."""
        if trail is None:
            return inputs
        memo.note(("placed", trail))
        found = self.m_values.get(trail)
        return {**inputs, PLACED: found} if found else inputs

    def keep(self, memo, found: dict[tuple, dict]) -> bool:
        """Take the outputs a placing computed; True where any differs, then what read it is dropped."""
        new = {trail: tuple(sorted(values.items(), key=repr)) for trail, values in found.items() if values}
        changed = [trail for trail in {*new, *self.m_values} if new.get(trail) != self.m_values.get(trail)]
        self.m_values = new
        for trail in changed:
            memo.forget(("placed", trail))
        return bool(changed)


def seed(writes: dict, inputs: dict, slot=None) -> None:
    """The outputs among a file's inputs as written into their components, before its bindings run
    (``scope.CScope``; ``slot``: the list item it is a copy of, None for the file itself and a list's first item). A key
    is (target, component id, property id or None for a converter's ``Output``, the copy's index)."""
    index = slot.index if slot is not None else None
    for (target, uid, property_id, copy), value in inputs.get(PLACED, ()):
        if copy == index or target is None:  # the file's own components are one set for every copy
            writes.setdefault(target, {})[(uid, OUTPUT if property_id is None else property_id)] = value


def _held(view: SComponentView, property_id: int):
    """``view.held``; for a file's own component also what the placing instance stores for it (117's files give a
    root's conversion its type so)."""
    passed = view.scope.m_inputs.get(view.uid) if view.target is None else None
    if isinstance(passed, SGivenObject) and view.written(property_id) is None:
        stored = dict(passed.local).get((property_id,))
        if stored is not None:
            return stored
    return view.held(property_id)


def converted(view: SComponentView, world: Matrix, window_factor: float) -> tuple[float, float, float] | None:
    """A ``PositionConverter``'s output for its widget's ``world`` matrix (reference space; ``window_factor``: pixels per
    reference unit), None where its type converts nothing. A value that is not finite is (0, 0, 0)."""
    kind = _held(view, CONVERSION)
    if kind not in (LOCAL_TO_GLOBAL, GLOBAL_TO_LOCAL):
        return None
    point = _held(view, INPUT)
    point = tuple(point) if isinstance(point, (tuple, list)) else ()
    x, y, z = (float(point[i]) if i < len(point) and isinstance(point[i], (int, float)) else 0.0 for i in range(3))
    # the scene root stands at the window's corner here, so both global modes have no offset (the same section)
    if kind == LOCAL_TO_GLOBAL:
        out_x, out_y = apply(world, x, y)
        out_x, out_y = out_x * window_factor, out_y * window_factor
    else:
        determinant = world[0] * world[3] - world[1] * world[2]
        if not determinant or not window_factor:
            return (0.0, 0.0, 0.0)
        out_x, out_y = apply(invert(world), x / window_factor, y / window_factor)
    if not all(math.isfinite(value) for value in (out_x, out_y, z)):
        return (0.0, 0.0, 0.0)
    return (round(out_x, 4), round(out_y, 4), z)  # rounded so that a repeated placing compares equal


@dataclass(frozen=True)
class SPlace:
    """Where a widget stands as it is placed: its ``world`` matrix (reference space), its parent's (None for a file's
    root), what its bindings wrote into its built-in properties, and whether it is shown."""

    world: Matrix
    parent: Matrix | None = None
    overrides: Mapping = field(default_factory=dict)
    is_visible: bool = True


def _pivot(node: dict, overrides: Mapping) -> tuple[float, float]:
    """The widget's pivot point in its own units, as written or stored [I: a container's proportional pivot is not
    taken into account]."""
    point = overrides.get((PIVOT,))
    point = point if point is not None else phoenixfields.get(node, "PivotPoint", (0.0, 0.0, 0.0))
    point = tuple(point) if isinstance(point, (tuple, list)) else ()
    x, y = (float(point[i]) if i < len(point) and isinstance(point[i], (int, float)) else 0.0 for i in range(2))
    return (x, y) if math.isfinite(x) and math.isfinite(y) else (0.0, 0.0)


def _announced(view: SComponentView, place: SPlace) -> tuple[str, tuple] | None:
    """A ``Positioning`` component's record: ``(ANNOUNCES, (ID, the source's pivot point in the reference space))`` for
    a source, ``(WANTS, (ID, the world matrix of the target's parent))`` for a shown target, None for the rest. A source
    registers when it is added, shown or not; a target follows its widget's visibility."""
    ident, kind = view.held(positioning.ID), view.held(positioning.TYPE)
    if ident in (None, positioning.INVALID_ID):
        return None
    if kind == positioning.SOURCE:
        return ANNOUNCES, (ident, apply(place.world, *_pivot(view.node, place.overrides)))
    if kind == positioning.TARGET and place.is_visible and place.parent is not None:
        return WANTS, (ident, place.parent)
    return None


def collect(placer, scope, target: str | None, node: dict, place: SPlace) -> None:
    """The outputs of the ``PositionConverter`` components on ``node`` (``target``: its GUID in ``scope``'s file, None
    for the file itself), shown at ``place``, and the ``Positioning`` records, into ``placer.m_found`` (``resolved``
    turns the records into outputs). Nothing in a measure. A list's copy of its item has its own records (its
    index is the last part of the key), as each copy is a widget of its own."""
    if placer.m_trail is None:
        return
    found = placer.m_found
    positions = placer.m_ctx.m_positions
    index = scope.m_slot.index if scope.m_slot is not None and target is not None else None
    if place.is_visible:
        for uid in positions.owners(node):
            value = converted(SComponentView(scope, target, node, uid), place.world, placer.m_ctx.window_factor())
            if value is not None:
                found.setdefault(placer.m_trail, {})[(target, uid, None, index)] = value
    for uid in positions.positioners(node):
        record = _announced(SComponentView(scope, target, node, uid), place)
        if record is not None:
            found.setdefault(placer.m_trail, {})[(target, uid, record[0], index)] = record[1]


def _into(parent: Matrix, point: tuple[float, float]) -> tuple[float, float, float] | None:
    """``point`` (reference space) in the units of a widget whose world matrix is ``parent``; None where that matrix
    has no inverse."""
    if not parent[0] * parent[3] - parent[1] * parent[2]:
        return None
    x, y = apply(invert(parent), *point)
    return (round(x, 4), round(y, 4), 0.0) if math.isfinite(x) and math.isfinite(y) else None


def resolved(found: dict[tuple, dict]) -> dict[tuple, dict]:
    """``found`` (what a placing collected, by placing instance) as outputs: the ``Positioning`` records become each
    target's ``SourcePosition``, from the first source of its ``ID`` in the order they were met. A target without a
    source gets nothing, so it keeps its value. ``found`` itself is not changed (a kept placing shares it)."""
    sources: dict = {}
    for values in found.values():
        for key, value in values.items():
            if key[2] == ANNOUNCES:
                sources.setdefault(value[0], value[1])
    out: dict[tuple, dict] = {}
    for trail, values in found.items():
        kept: dict[tuple, tuple] = {}
        for key, value in values.items():
            if key[2] is None:
                kept[key] = value
            elif key[2] == WANTS and value[0] in sources:
                local = _into(value[1], sources[value[0]])
                if local is not None:
                    kept[(key[0], key[1], positioning.SOURCE_POSITION, key[3])] = local
        if kept:
            out[trail] = kept
    return out

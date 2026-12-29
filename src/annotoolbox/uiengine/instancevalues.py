"""The values an instance is placed with, in their order: what it stores, what its own widget file writes into it, what
the placing file's bindings write, a list item's fill, the baseline and the live game's values.

``values(placer, element, scope)`` is the entry (``layout.CPlacer.own``). The order is layout.md "A file places
itself".
"""

from __future__ import annotations

from ..formats import phoenixedit, phoenixfields
from . import baseline, bindings, elements, listlayout
from .arrange import vector
from .components import indexexposer
from .layoutrules import settled
from .scopeinfo import root_info
from .scopevalues import ALPHA, FADED, SIZE, inputs_of, with_axis

# the built-in properties a file that places itself may write
SELF_PLACED = tuple(
    phoenixedit.BUILTIN[name]
    for name in ("Position", "PivotPoint", "RotationAngle", "Size", "ColorTint", "AlphaTint", "Visible", "Scale",
                 "ZIndex", "ConsiderSize")
)  # fmt: skip


def values(placer, element: elements.SElement, scope, is_self_written: bool = True) -> dict:
    """``element``'s values as ``scope``'s file places it; ``is_self_written`` False: without what its own file writes
    (what that file is given)."""
    filled = placer.m_filled.get(element.guid or "", {})
    slot = scope.m_slot
    if slot is not None and element.guid == slot.item:  # what the list's index updater writes into its item
        filled = {**indexexposer.item_values(scope, element, slot, settled(scope, scope.m_inputs)), **filled}
    writes = scope.m_writes.get(element.guid, {})
    mine = {**placer.m_ctx.values(element.node), **writes, **filled}
    if is_self_written:
        itself = self_written(placer, element, scope, mine)
        mine = {**mine, **itself, **writes, **filled}
        writes = {**itself, **writes}
    open_axes = scope.m_unsized.get(element.guid)
    if open_axes and element.kind in ("container", "image", "video") and (SIZE,) in writes:
        mine[(SIZE,)] = _with_placed_axes(placer, element, scope, mine, open_axes)
    found = _baseline(placer, element, scope, mine, writes, is_self_written)
    return {**mine, **found, **placer.m_ctx.live_of(element)}


def _with_placed_axes(placer, element: elements.SElement, scope, mine: dict, open_axes: set[int]) -> tuple:
    """A written ``Size`` with the axes nobody wrote or stores taken from the size the widget is placed at (its
    natural size times its scale): one component written keeps the other (layout.md "Scale is the size")."""
    unsized = {path: value for path, value in mine.items() if path != (SIZE,)}
    natural = placer.natural_size(element, unsized, inputs_of(unsized, element.node), f"{scope.m_key}:{element.guid}")
    scales = vector(placer.drawn_scale(element.node, unsized), (1.0, 1.0))
    written = mine[(SIZE,)]
    return tuple(natural[i] * scales[i] if i in open_axes else written[i] for i in (0, 1))


def _baseline(placer, element: elements.SElement, scope, mine: dict, writes: dict, is_whole: bool) -> dict:
    """What the game's baseline fills in ``mine`` (``baseline.CBaseline.apply``): in Play mode, whose values are the
    input's, only a list's item count. A computed visibility it held otherwise is noted (``is_whole``: with what the
    file itself writes, so that the computed value is the shown one)."""
    ctx = placer.m_ctx
    base = ctx.m_baseline
    crc = elements.crc_key(element)
    if base is None or crc is None:
        return {}
    top = root_info(ctx, scope.m_root).top
    if not top.guid:
        return {}
    context = placer.m_placing if placer.m_stack and placer.m_stack[-1] == scope.m_key else ""
    found = base.apply(ctx, top.guid, crc[4:], context, element.kind, mine, writes)
    if ctx.m_play is not None:
        return {path: value for path, value in found.items() if path == (listlayout.RECORDED,)}
    conflict = base.disagreement(top.guid, crc[4:], context, mine, writes) if is_whole else None
    if conflict is not None:
        ctx.note_conflict(conflict)
    if element.kind == "label" and baseline.per_hover(scope, element.guid):
        found.pop(baseline.BASELINE_TEXT, None)
    return found


def writes_itself(ctx, root: dict) -> bool:
    """Whether a binding of the file ``root`` writes a built-in property of the widget that places it."""
    return any(
        end.kind == "path" and end.mode == bindings.SELF and len(end.ids) == 1 and end.ids[0] in SELF_PLACED
        for binding in root_info(ctx, root).graph.bindings
        for end in binding.targets
    )


def self_written(placer, element: elements.SElement, scope, given: dict) -> dict[tuple[int, ...], object]:
    """The properties of the container ``element`` its widget file writes, over ``given`` (what the placing file gives
    it): one part written keeps the others as given."""
    if element.kind != "container" or not element.template:
        return {}
    root = placer.m_ctx.root(element.template)
    if root is None or not writes_itself(placer.m_ctx, root):
        return {}
    placed = placer.placed_scope(element.node, scope)
    if placed is None:
        return {}
    out = {}
    for path, value in placed.m_writes.get(None, {}).items():
        if len(path) != 1 or path[0] not in SELF_PLACED:
            continue
        if path[0] == ALPHA and placer.m_ctx.m_is_design_view and isinstance(value, (int, float)) and value < FADED:
            continue  # an animation's start: the design view keeps what the instance stores
        parts = placed.m_self_axes.get(path[0]) or {1}
        if 1 in parts or not isinstance(value, (tuple, list)):
            out[path] = value
            continue
        kept = given.get(path)
        if kept is None:
            builtin = phoenixfields.BUILTIN_BY_ID.get(path[0])
            kept = phoenixfields.get(element.node, builtin.name) if builtin else None
        for part in sorted(parts):
            kept = with_axis(kept, part, value[part - 2])
        out[path] = kept
    return out

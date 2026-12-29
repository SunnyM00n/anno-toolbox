"""``DynamicInteractiveWidgetIndexUpdater`` on a list or grid writes each item's place into the
``DynamicInteractiveWidgetIndexExposer`` the item carries. Start at ``item_values``.
"""

from __future__ import annotations

from ...formats import phoenixfields
from .. import listlayout
from .core import components_of

UPDATER, EXPOSER = "3346b986", "339a34b3"
DISPLAY_INDEX, DATA_SOURCE_INDEX = 0x7E1E8486, 0x71C4877B


def data_index(slot) -> int:
    """The element's index in the full list: the number its sample key ends with, else its place among those made."""
    last = slot.element.key.rsplit("/", 1)[-1]
    if len(last) == 8 and int(last, 16) >= listlayout.ELEMENT:
        return int(last, 16) - listlayout.ELEMENT
    return slot.index


def display_index(kind: str, settings: dict, index: int) -> tuple[float, float]:
    """[I] (column, row) of a grid's item in its lines, (index, 0) in a list; hidden items are not skipped."""
    if kind != "grid":
        return (float(index), 0.0)
    horizontal = bool(settings.get(listlayout.GRID_HORIZONTAL))
    count = settings.get(listlayout.GRID_ROWS if horizontal else listlayout.GRID_COLUMNS, 2)
    per_line = max(1, int(count)) if isinstance(count, (int, float)) else 2
    line, place = divmod(index, per_line)
    return (float(line), float(place)) if horizontal else (float(place), float(line))


def item_values(scope, element, slot, settings: dict) -> dict[tuple[int, ...], object]:
    """What the updater of the scope's list gives its item ``element`` for ``slot``: the exposer on the item's own
    instance or on the root of the widget file it places. ``settings``: what the list is laid out by
    (``layoutrules.settled``). Empty without both."""
    if all(template != UPDATER for template, _ in components_of(scope.m_root)):
        return {}
    found = [uid for template, uid in components_of(element.node) if template == EXPOSER]
    placed = scope.m_ctx.root(phoenixfields.get(element.node, "Template")) if element.kind == "container" else None
    if placed is not None:
        found += [uid for template, uid in components_of(placed) if template == EXPOSER]
    if not found:
        return {}
    kind = listlayout.list_kind(scope.m_ctx, scope.m_root) or "list"
    index = data_index(slot)
    place = display_index(kind, settings, index)
    out: dict[tuple[int, ...], object] = {}
    for uid in found:
        out[(uid, DISPLAY_INDEX)] = place
        out[(uid, DATA_SOURCE_INDEX)] = index
    return out

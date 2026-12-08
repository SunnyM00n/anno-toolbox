"""The measured rules of lists, grids, wheels and tabs: where each copy of a list's item goes, which items a scrolled
grid makes and what the game gives all items of a list at once. Their numbers and switches are ``measured.lists``.

Start at ``offsets``; ``grid_offsets``, ``scrolled`` and ``made_count`` are a grid's, ``sectors`` a wheel's,
``compared`` and ``selected`` what every item is given. ``listlayout`` reads the list file and its property ids
(docs/ui/117/layout.md "Lists, grids and loaders").
"""

from __future__ import annotations

import math
from collections.abc import Callable

from .. import listlayout
from ..arrange import components
from . import value


def opens_selected(index: int) -> bool:
    """Whether the ``index``-th entry of a list or group is selected as it opens: the first only."""
    return index == 0 and value("lists.first_entry_selected")


def selected(placed_root: dict | None, index: int) -> dict:
    """What the game gives the ``index``-th item of a list whose item file is a tab (a ``TabElement`` on its root):
    ``IsSelected`` on the first only, as a list opens on its first entry (layout.md "A list opens on its first
    entry"). Empty for any other item."""
    comp = components(placed_root).get(listlayout.TAB_ELEMENT) if placed_root is not None else None
    if comp is None:
        return {}
    return {(comp, listlayout.TAB_SELECTED): opens_selected(index)}


def compared(values: list) -> tuple[tuple, tuple] | None:
    """The smallest and the largest of the items' ``MyValue`` vectors, per axis (None without any): what the game
    gives each item's ``ValueCompare`` as ``MinValue`` and ``MaxValue`` (layout.md "Lists, grids and loaders")."""
    vectors = [tuple(float(x) for x in vector) for vector in values if isinstance(vector, (tuple, list)) and vector]
    if not vectors or not value("lists.value_compare_over_all_items"):
        return None
    length = min(len(vector) for vector in vectors)
    return tuple(min(vector[i] for vector in vectors) for i in range(length)), tuple(
        max(vector[i] for vector in vectors) for i in range(length)
    )


def _number(inputs: dict, uid: int, default: float) -> float:
    given = inputs.get(uid)
    return float(given) if isinstance(given, (int, float)) and not isinstance(given, bool) else default


def offsets(kind: str, inputs: dict, item_count: int, item: tuple[float, float]) -> list[tuple[float, float]]:
    """The place of each of ``item_count`` copies of an item of size ``item``: a list along its axis (its visible
    count caps how many are made), a grid by ``grid_offsets`` with every copy of that size."""
    if kind in listlayout.RADIAL:
        return _arc(kind, inputs, item_count)
    if kind == "grid":
        return grid_offsets(inputs, [item] * item_count)
    space = _number(inputs, listlayout.LIST_SPACE, 0.0)
    visible = int(_number(inputs, listlayout.LIST_VISIBLE, 0))
    count = min(item_count, visible) if visible > 0 else item_count
    horizontal = bool(inputs.get(listlayout.LIST_HORIZONTAL))
    step = (item[0] + space, 0.0) if horizontal else (0.0, item[1] + space)
    return [(step[0] * i, step[1] * i) for i in range(count)]


def grid_offsets(inputs: dict, sizes: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """The place of each item of a grid, one per element (the visible counts do not cap them), packed by its own size:
    a line holds the visible column count of items (rows when horizontal), each after the one before plus the
    spacing; the next line starts past the line's largest item plus the spacing. ``StaticElementSize`` makes every
    item one size, and the centred ``Alignment`` centres a short line. ``ReversedOrder`` packs the items from the
    last one on; ``Wrapping`` changes no place. All measured: ``measured.lists``."""
    cell = inputs.get(listlayout.CELL)
    if isinstance(cell, (tuple, list)) and len(cell) >= 2 and cell[0] and cell[1]:  # a bound value may be short
        sizes = [(float(cell[0]), float(cell[1]))] * len(sizes)
    if not value("lists.grid_packs_own_sizes"):
        sizes = sizes[:1] * len(sizes)
    if inputs.get(listlayout.REVERSED) and value("lists.grid_reversed_from_last"):
        return _packed(inputs, sizes[::-1])[::-1]
    return _packed(inputs, sizes)


def _packed(inputs: dict, sizes: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """``grid_offsets`` in the given order."""
    horizontal = bool(inputs.get(listlayout.GRID_HORIZONTAL))
    space = (_number(inputs, listlayout.GRID_SPACE_X, 0.0), _number(inputs, listlayout.GRID_SPACE_Y, 0.0))
    along, across = (1, 0) if horizontal else (0, 1)  # a line runs along x in a vertical grid
    # one item a line where neither the grid nor its type gives a count [I]: every shipped grid type declares one
    per_line = max(1, int(_number(inputs, listlayout.GRID_ROWS if horizontal else listlayout.GRID_COLUMNS, 1)))
    lines = [sizes[i : i + per_line] for i in range(0, len(sizes), per_line)]
    extents = [sum(size[along] for size in line) + space[along] * (len(line) - 1) for line in lines]
    widest = max(extents, default=0.0)
    is_centred = inputs.get(listlayout.GRID_ALIGNMENT) == listlayout.CENTRED and value("lists.grid_centres_short_line")
    out, line_start = [], 0.0
    for line, extent in zip(lines, extents, strict=True):
        cursor = (widest - extent) / 2 if is_centred else 0.0
        for size in line:
            point = [0.0, 0.0]
            point[along], point[across] = cursor, line_start
            out.append((point[0], point[1]))
            cursor += size[along] + space[along]
        line_start += max(size[across] for size in line) + space[across]
    return out


def first_visible(inputs: dict, count: int) -> int:
    """The element a scrolled grid starts at, its ``FirstVisibleIndex`` within ``count``: the game makes the items
    from there on and puts the first at the grid's origin (measured: ``measured.lists``)."""
    if not value("lists.grid_first_visible_at_origin"):
        return 0
    return max(0, min(int(_number(inputs, listlayout.FIRST_VISIBLE, 0)), count - 1))


def scrolled(inputs: dict, count: int, element: Callable[[int], str]) -> tuple[int, Callable[[int], str]]:
    """A grid's elements from its ``first_visible`` one on: (count left, element key by made index)."""
    first = first_visible(inputs, count)
    if first <= 0:
        return count, element
    return count - first, lambda i: element(first + i)


def made_count(inputs: dict, count: int) -> int:
    """How many of ``count`` elements (from the first visible one) a grid makes: its visible lines of items, and a
    vertical grid with ``HasDynamicItemSize`` or a ``StaticVisibleSize`` height one line more, all of them where
    scrolling is off (measured: ``measured.lists``). All of them too where a visible count is not given [I]."""
    columns, rows = inputs.get(listlayout.GRID_COLUMNS), inputs.get(listlayout.GRID_ROWS)
    is_cut = value("lists.grid_makes_visible_lines") and not inputs.get(listlayout.DISABLE_SCROLLING)
    if not is_cut or not isinstance(columns, (int, float)) or not isinstance(rows, (int, float)):
        return count
    horizontal = bool(inputs.get(listlayout.GRID_HORIZONTAL))
    per_line, lines = (int(rows), int(columns)) if horizontal else (int(columns), int(rows))
    static = inputs.get(listlayout.STATIC_VISIBLE)
    has_static = isinstance(static, (tuple, list)) and len(static) >= 2 and bool(static[1])
    one_more = value("lists.grid_one_line_more")
    extra = one_more if not horizontal and (inputs.get(listlayout.DYNAMIC_SIZE) or has_static) else 0
    return max(0, min(count, per_line * (lines + extra)))


def _group_sizes(groups: list[tuple], count: int) -> list[int]:
    """How many of ``count`` items each group takes: a group with a ``GroupItemCount`` that many (at least its minimum),
    a group without one its minimum, and the first such group the rest (measured: ``measured.lists``)."""
    sizes = [max(int(group[1] or 0), int(group[2] or 0)) for group in groups]
    open_groups = [i for i, group in enumerate(groups) if not int(group[1] or 0)]
    if not value("lists.radial_open_group_takes_rest"):
        return sizes
    if open_groups:
        sizes[open_groups[0]] += max(count - sum(sizes), 0)
    return sizes


def _grouped(count: int, groups: list[tuple], start: float, total: float, radius: float):
    """``sectors`` of a wheel whose items stand in groups: each group's ``BeginPadding`` and ``EndPadding`` (degrees)
    are kept free, the rest of ``total`` is shared by the items, and a group's ``RadiusOffset`` moves its items out.
    Measured from the minimap wheel alone (``measured.lists``); where the first item stands is open."""
    padding = sum(float(group[3] or 0.0) + float(group[4] or 0.0) for group in groups)
    step = (total - padding) / count if count else 0.0
    out, angle, index = [], start, 0
    for group, size in zip(groups, _group_sizes(groups, count), strict=True):
        angle += float(group[3] or 0.0)
        for _ in range(size):
            if index >= count:
                break
            out.append(_point(angle, radius + float(group[5] or 0.0), step))
            angle, index = angle + step, index + 1
        angle += float(group[4] or 0.0)
    while index < count:  # items past every group follow the last one
        out.append(_point(angle, radius, step))
        angle, index = angle + step, index + 1
    return out


def _point(angle: float, radius: float, step: float) -> tuple[float, float, float, float]:
    angle_rad = math.radians(angle)
    return (radius * math.sin(angle_rad), -radius * math.cos(angle_rad), angle, step)


def _arc(kind: str, inputs: dict, count: int) -> list[tuple[float, float]]:
    """The copies of a radial list on its arc: the first at ``StartAngle``, the rest spread over ``TotalAngle`` (a
    full circle leaves its end free), the angle from straight up, clockwise: the game's selection wheels (layout.md
    "Lists, grids and loaders in the game"; a radial list's step is open there)."""
    return [(x, y) for x, y, _, _ in sectors(kind, inputs, count)]


def sectors(kind: str, inputs: dict, count: int, groups: tuple = ()) -> list[tuple[float, float, float, float]]:
    """Each copy's segment of a radial list: its point on the arc (x, y), its angle and the angle each item spans, as
    the game fills the item's ``SectorInfo`` (``listlayout.SECTOR``: a file that binds it to its own place and
    rotation is turned by it; layout.md "Lists, grids and loaders in the game"); ``groups``: its
    ``listlayout.radial_groups``."""
    fields_of, defaults = listlayout.RADIAL[kind]
    start, total, radius = (_number(inputs, uid, default) for uid, default in zip(fields_of, defaults, strict=True))
    if groups and value("lists.radial_groups_keep_paddings"):
        return _grouped(count, list(groups), start, total, radius)
    if total < 360.0 and value("lists.radial_list_steps_between"):
        step = total / (count - 1) if count > 1 else 0.0
    else:
        step = total / count if count else 0.0  # no copies: no step to take
    return [_point(start + step * i, radius, step) for i in range(count)]

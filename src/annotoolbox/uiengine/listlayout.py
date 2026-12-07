"""Lists and grids in the preview: a widget file whose widget type is one of the dynamic widgets places its one item
child once per element of its data source, along an axis (a list) or in rows (a grid), each copy bound to its
element.

``list_kind(files, root)`` tells a list file; ``element_count(samples, owner)`` how many elements the sample values
hold for one; ``offsets(kind, inputs, n, item)`` where each copy goes, ``grid_offsets`` a grid's items by their own
sizes (``first_visible`` and ``made_count`` the ones a scrolled grid makes) and ``sectors`` a wheel's, in its
``radial_groups``. docs/ui/117/lists-grids-tabs-pages.md.
"""

from __future__ import annotations

import math

from ..formats import phoenixedit
from . import fields
from .arrange import components
from .scopevalues import DATA_SOURCE
from .viewmodels import CSamples

# the widget types a list file names (or extends), by their GUID's first part
LIST, GRID, DYNAMIC = "dbcf9d78", "af18fdbb", "10997baf"
KINDS = {LIST: "list", GRID: "grid", DYNAMIC: "list", "6ca90344": "list", "07dcf4d8": "list",
         "f67963fe": "radial-game", "277a7512": "radial-list", "9eb9b942": "radial-wheel"}  # fmt: skip
# the radial widgets' StartAngle, TotalAngle and Radius (the Widget Library's UniqueIds) and their defaults
RADIAL = {
    "radial-game": ((0x38677509, 0x3EB7FC2F, 0x3D5E2825), (0.0, 180.0, 50.0)),
    "radial-list": ((0x3C1898AF, 0x3A606D94, 0x37B56040), (0.0, 180.0, 50.0)),
    "radial-wheel": ((0x3D6EA808, 0x3AFA1D66, 0x3D4CBCB7), (0.0, 360.0, 100.0)),
}
PLACEHOLDER_ITEMS = 1  # elements shown for a list nothing is known of: the one item its file stores
RECORDED = 0x0FFFFFF2  # what the baseline passes into a list: the items the game held (below the files' ids)
# the list and grid properties (the Widget Library's UniqueIds)
LIST_HORIZONTAL, LIST_SPACE, LIST_VISIBLE = 0x38700F5E, 0x3FFDE5EF, 0x374A4E11
GRID_HORIZONTAL, GRID_SPACE_X, GRID_SPACE_Y = 0x3641914A, 0x31757E14, 0x33C30462
GRID_COLUMNS, GRID_ROWS, CELL = 0x331E7ED6, 0x35E3D8E7, 0x39BFC470  # CELL: the game grid's StaticElementSize
GRID_ALIGNMENT, CENTRED = 0x3015B7BA, 1450513303  # the game grid's Alignment; the value that centres a short line
# the scrollable grid's ReversedOrder, Wrapping, DisableScrolling, StaticVisibleSize, FirstVisibleIndex and
# HasDynamicItemSize (the widget types' own declarations)
REVERSED, WRAPPING, DISABLE_SCROLLING = 0x37645EF8, 0x3F8928C2, 0x3329735E
STATIC_VISIBLE, FIRST_VISIBLE, DYNAMIC_SIZE = 0x3518CB14, 0x344F4426, 0x3B550143
# RadialGroupLayout on a wheel: BeginIndex, GroupItemCount, MinGroupItemCount, BeginPadding, EndPadding, RadiusOffset
RADIAL_GROUP = "28ee1403"
GROUP_FIELDS = (0x703EDA24, 0x791B72BD, 0x766076B3, 0x77C03B86, 0x72A451D9, 0x7E62B5EA)
TOTAL_ITEMS = 0x3E50D33B  # TotalItemCount: the game fills it with the data source's count
# SectorInfo, the component the game fills on a radial list's item: Position, Rotation, AngleSize
SECTOR, SECTOR_POSITION, SECTOR_ROTATION, SECTOR_SIZE = "5065a655", 0x77B097F0, 0x70937B58, 0x795500AB
ELEMENT = 0x90000000  # the data source's element i is 0x90000000 + i in the files' preview values
# ValueCompare on a list's item: each item reports MyValue, the game gives every item the Min and Max of all of them
COMPARE, COMPARE_MINE, COMPARE_MIN, COMPARE_MAX = "cf1d5ae2", 0x7F71FFA6, 0x77A51626, 0x72E77949
TAB_ELEMENT, TAB_SELECTED = "f36d9167", 0x7F7463C9  # the TabElement component on an item's file, its IsSelected


def selected(placed_root: dict | None, index: int) -> dict:
    """What the game gives the ``index``-th item of a list whose item file is a tab (a ``TabElement`` on its root):
    ``IsSelected`` on the first only, as a list opens on its first entry (layout.md "A list opens on its first
    entry"). Empty for any other item."""
    comp = components(placed_root).get(TAB_ELEMENT) if placed_root is not None else None
    return {} if comp is None else {(comp, TAB_SELECTED): index == 0}


def compared(values: list) -> tuple[tuple, tuple] | None:
    """The smallest and the largest of the items' ``MyValue`` vectors, per axis (None without any): what the game
    gives each item's ``ValueCompare`` as ``MinValue`` and ``MaxValue`` (layout.md "Lists, grids and loaders")."""
    vectors = [tuple(float(x) for x in vector) for vector in values if isinstance(vector, (tuple, list)) and vector]
    if not vectors:
        return None
    length = min(len(vector) for vector in vectors)
    return tuple(min(vector[i] for vector in vectors) for i in range(length)), tuple(
        max(vector[i] for vector in vectors) for i in range(length)
    )


def type_chain(files, root: dict) -> list[str]:
    """The first parts of the GUIDs of a widget file's widget type and the types it extends, its own first."""
    wtype, seen, out = fields.get(root, "WidgetType"), set(), []
    while wtype and wtype not in seen:
        seen.add(wtype)
        out.append(wtype[:8])
        type_root = files.root(wtype)
        wtype = fields.get(type_root, "ParentWidgetType") if type_root is not None else None
    return out


def list_kind(files, root: dict) -> str | None:
    """ "list", "grid" or a "radial-..." kind for a widget file of a dynamic widget type (through the types it
    extends), else None."""
    return next((KINDS[type_name] for type_name in type_chain(files, root) if type_name in KINDS), None)


def element_count(samples: CSamples, owner: str, inputs: dict | None = None) -> int:
    """The elements of the list instance ``owner`` given ``inputs``: those a value set by hand names, else the count
    the game's recordings hold (``RECORDED``), else the rows the files store (preview values, and the placing
    instance's own below its data source), else ``PLACEHOLDER_ITEMS``."""
    recorded = (inputs or {}).get(RECORDED)
    given = (inputs or {}).get(DATA_SOURCE)
    stored = [path[0] - ELEMENT + 1 for path, _ in getattr(given, "local", ()) if path and path[0] >= ELEMENT]
    prefix = CSamples.key(owner, [DATA_SOURCE]) + "/"
    found, by_hand = set(), False
    for key in samples.given_under(prefix):  # made-up values fill elements, they do not add any
        part = key[len(prefix) :].split("/", 1)[0]
        if len(part) == 8 and int(part, 16) >= ELEMENT:
            found.add(part)
            by_hand = by_hand or key not in samples.m_seeded
    if recorded is not None and not by_hand:
        return int(recorded)
    if found:
        return max(int(hex_digits, 16) - ELEMENT for hex_digits in found) + 1
    return max(stored, default=PLACEHOLDER_ITEMS)


def element_key(owner: str, index: int) -> str:
    return CSamples.key(owner, [0x30000001, ELEMENT + index])


def _number(inputs: dict, uid: int, default: float) -> float:
    value = inputs.get(uid)
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else default


def offsets(kind: str, inputs: dict, item_count: int, item: tuple[float, float]) -> list[tuple[float, float]]:
    """The place of each of ``item_count`` copies of an item of size ``item``: a list along its axis (its visible
    count caps how many are made), a grid by ``grid_offsets`` with every copy of that size."""
    if kind in RADIAL:
        return _arc(kind, inputs, item_count)
    if kind == "grid":
        return grid_offsets(inputs, [item] * item_count)
    space = _number(inputs, LIST_SPACE, 0.0)
    visible = int(_number(inputs, LIST_VISIBLE, 0))
    count = min(item_count, visible) if visible > 0 else item_count
    horizontal = bool(inputs.get(LIST_HORIZONTAL))
    step = (item[0] + space, 0.0) if horizontal else (0.0, item[1] + space)
    return [(step[0] * i, step[1] * i) for i in range(count)]


def grid_offsets(inputs: dict, sizes: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """The place of each item of a grid, one per element (the visible counts do not cap them), packed by its own size:
    a line holds the visible column count of items (rows when horizontal), each after the one before plus the
    spacing; the next line starts past the line's largest item plus the spacing. ``StaticElementSize`` makes every
    item one size, and the centred ``Alignment`` centres a short line. ``ReversedOrder`` packs the items from the
    last one on; ``Wrapping`` changes no place (layout.md "Lists, grids and loaders in the game")."""
    cell = inputs.get(CELL)
    if isinstance(cell, (tuple, list)) and len(cell) >= 2 and cell[0] and cell[1]:  # a bound value may be short
        sizes = [(float(cell[0]), float(cell[1]))] * len(sizes)
    if inputs.get(REVERSED):
        return _packed(inputs, sizes[::-1])[::-1]
    return _packed(inputs, sizes)


def _packed(inputs: dict, sizes: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """``grid_offsets`` in the given order."""
    horizontal = bool(inputs.get(GRID_HORIZONTAL))
    space = (_number(inputs, GRID_SPACE_X, 0.0), _number(inputs, GRID_SPACE_Y, 0.0))
    along, across = (1, 0) if horizontal else (0, 1)  # a line runs along x in a vertical grid
    per_line = max(1, int(_number(inputs, GRID_ROWS if horizontal else GRID_COLUMNS, 2)))
    lines = [sizes[i : i + per_line] for i in range(0, len(sizes), per_line)]
    extents = [sum(size[along] for size in line) + space[along] * (len(line) - 1) for line in lines]
    widest = max(extents, default=0.0)
    out, line_start = [], 0.0
    for line, extent in zip(lines, extents, strict=True):
        cursor = (widest - extent) / 2 if inputs.get(GRID_ALIGNMENT) == CENTRED else 0.0
        for size in line:
            point = [0.0, 0.0]
            point[along], point[across] = cursor, line_start
            out.append((point[0], point[1]))
            cursor += size[along] + space[along]
        line_start += max(size[across] for size in line) + space[across]
    return out


def first_visible(inputs: dict, count: int) -> int:
    """The element a scrolled grid starts at, its ``FirstVisibleIndex`` within ``count``: the game makes the items
    from there on and puts the first at the grid's origin (layout.md "Lists, grids and loaders in the game")."""
    return max(0, min(int(_number(inputs, FIRST_VISIBLE, 0)), count - 1))


def scrolled(inputs: dict, count: int, element):
    """A grid's elements from its ``first_visible`` one on: (count left, element key by made index)."""
    first = first_visible(inputs, count)
    if first <= 0:
        return count, element
    return count - first, lambda i: element(first + i)


def made_count(inputs: dict, count: int) -> int:
    """How many of ``count`` elements (from the first visible one) a grid makes: its visible lines of items, and a
    vertical grid with ``HasDynamicItemSize`` or a ``StaticVisibleSize`` height one line more; all of them where
    scrolling is off or a visible count is not given [I] (layout.md "Lists, grids and loaders in the game")."""
    columns, rows = inputs.get(GRID_COLUMNS), inputs.get(GRID_ROWS)
    if inputs.get(DISABLE_SCROLLING) or not all(isinstance(n, (int, float)) for n in (columns, rows)):
        return count
    horizontal = bool(inputs.get(GRID_HORIZONTAL))
    per_line, lines = (int(rows), int(columns)) if horizontal else (int(columns), int(rows))
    static = inputs.get(STATIC_VISIBLE)
    has_static = isinstance(static, (tuple, list)) and len(static) >= 2 and bool(static[1])
    extra = 1 if not horizontal and (inputs.get(DYNAMIC_SIZE) or has_static) else 0
    return max(0, min(count, per_line * (lines + extra)))


def radial_groups(node: dict, values: dict, default) -> list[tuple]:
    """The ``RadialGroupLayout`` components of a wheel's placing instance, each as its fields' values (GROUP_FIELDS
    order) from ``values``, else ``default((uid, field))``; sorted by ``BeginIndex``. A wheel may hold several."""
    out = []
    for component in phoenixedit.objects(node, "Components"):
        if (fields.get(component, "ComponentTemplate") or "")[:8] != RADIAL_GROUP:
            continue
        uid = int(fields.get(component, "UniqueId", 0) or 0)
        found = [values.get((uid, pid)) for pid in GROUP_FIELDS]
        out.append(
            tuple(
                default((uid, pid)) if value is None else value for value, pid in zip(found, GROUP_FIELDS, strict=True)
            )
        )
    return sorted(out, key=lambda group: int(group[0] or 0))


def _group_sizes(groups: list[tuple], count: int) -> list[int]:
    """How many of ``count`` items each group takes: a group with a ``GroupItemCount`` that many (at least its minimum),
    a group without one its minimum, and the first such group the rest [I] (one wheel's dumps: layout.md)."""
    sizes = [max(int(group[1] or 0), int(group[2] or 0)) for group in groups]
    open_groups = [i for i, group in enumerate(groups) if not int(group[1] or 0)]
    if open_groups:
        sizes[open_groups[0]] += max(count - sum(sizes), 0)
    return sizes


def _grouped(count: int, groups: list[tuple], start: float, total: float, radius: float):
    """``sectors`` of a wheel whose items stand in groups: each group's ``BeginPadding`` and ``EndPadding`` (degrees)
    are kept free, the rest of ``total`` is shared by the items, and a group's ``RadiusOffset`` moves its items out.
    The step fits the minimap wheel's dumps (18 items, 5 groups: 18.611 degrees); where the first item stands is
    open (layout.md "Lists, grids and loaders in the game")."""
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
    the game fills the item's ``SectorInfo`` (``SECTOR``: a file that binds it to its own place and rotation is
    turned by it; layout.md "Lists, grids and loaders in the game"); ``groups``: its ``radial_groups``."""
    ids, defaults = RADIAL[kind]
    start, total, radius = (_number(inputs, uid, default) for uid, default in zip(ids, defaults, strict=True))
    if groups:
        return _grouped(count, list(groups), start, total, radius)
    # no copies: no step to take
    step = total / count if total >= 360.0 and count else (total / (count - 1) if count > 1 else 0.0)
    return [_point(start + step * i, radius, step) for i in range(count)]


def preview_values(top, key: str) -> dict[str, object]:
    """The preview values a file carries for a list's elements (``DataSource`` paths ``30000001 9000000i ...``),
    as sample keys under the instance that holds them; ``top`` is its element tree."""
    out = {}
    for element in top.walk():
        if not element.guid:
            continue
        for path, value in fields.property_values(element.node).items():
            if len(path) > 2 and path[0] == 0x30000001 and value is not None:
                out[CSamples.key(f"{key}:{element.guid}", path)] = value
    return out

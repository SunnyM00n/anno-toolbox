"""Lists and grids in the preview: a widget file whose widget type is one of the dynamic widgets places its one item
child once per element of its data source, each copy bound to its element. This module reads such a file.

``list_kind(files, root)`` tells a list file; ``element_count(samples, owner)`` how many elements the sample values
hold for one; ``declared_counts`` a grid's default visible counts, ``radial_groups`` a wheel's
groups; the property ids of lists, grids and wheels are named here. Where
the copies go is ``measured.listrules`` (docs/ui/117/lists-grids-tabs-pages.md).
"""

from __future__ import annotations

from ..formats import phoenixedit, phoenixfields
from . import bindings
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


def type_chain(files, root: dict) -> list[str]:
    """The first parts of the GUIDs of a widget file's widget type and the types it extends, its own first."""
    wtype, seen, out = phoenixfields.get(root, "WidgetType"), set(), []
    while wtype and wtype not in seen:
        seen.add(wtype)
        out.append(wtype[:8])
        type_root = files.root(wtype)
        wtype = phoenixfields.get(type_root, "ParentWidgetType") if type_root is not None else None
    return out


def list_kind(files, root: dict) -> str | None:
    """ "list", "grid" or a "radial-..." kind for a widget file of a dynamic widget type (through the types it
    extends), else None."""
    return next((KINDS[type_name] for type_name in type_chain(files, root) if type_name in KINDS), None)


def declared_counts(files, root: dict) -> dict[int, float]:
    """The visible column and row counts the widget type of a grid file (or a type it extends) declares as its
    defaults, by property id: what a grid without a count of its own is packed by. A type wins over its parent."""
    out: dict[int, float] = {}
    wtype, seen = phoenixfields.get(root, "WidgetType"), set()
    while wtype and wtype not in seen:
        seen.add(wtype)
        type_root = files.root(wtype)
        if type_root is None:
            break
        for entry in bindings.custom_properties(type_root):
            info = bindings.property_info(entry)
            default = info["default"][1] if isinstance(info["default"], tuple) else None
            if info["uid"] in (GRID_COLUMNS, GRID_ROWS) and isinstance(default, (int, float)):
                out.setdefault(info["uid"], default)
        wtype = phoenixfields.get(type_root, "ParentWidgetType")
    return out


def element_count(samples: CSamples, owner: str, inputs: dict | None = None) -> int:
    """The elements of the list instance ``owner`` given ``inputs``: those a given value names (by hand or by the
    files' preview values), else the rows the placing instance stores below its data source, else, where nothing
    is known, the count the game's recordings hold (``RECORDED``), else ``PLACEHOLDER_ITEMS``."""
    given = (inputs or {}).get(DATA_SOURCE)
    stored = [path[0] - ELEMENT + 1 for path, _ in getattr(given, "local", ()) if path and path[0] >= ELEMENT]
    prefix = CSamples.key(owner, [DATA_SOURCE]) + "/"
    found = set()
    for key in samples.given_under(prefix):  # made-up values fill elements, they do not add any
        part = key[len(prefix) :].split("/", 1)[0]
        if len(part) == 8 and int(part, 16) >= ELEMENT:
            found.add(part)
    if found:
        return max(int(hex_digits, 16) - ELEMENT for hex_digits in found) + 1
    if stored:
        return max(stored)
    recorded = (inputs or {}).get(RECORDED)
    return PLACEHOLDER_ITEMS if recorded is None else int(recorded)


def element_key(owner: str, index: int) -> str:
    return CSamples.key(owner, [0x30000001, ELEMENT + index])


def radial_groups(node: dict, values: dict, default) -> list[tuple]:
    """The ``RadialGroupLayout`` components of a wheel's placing instance, each as its fields' values (GROUP_FIELDS
    order) from ``values``, else ``default((uid, field))``; sorted by ``BeginIndex``. A wheel may hold several."""
    out = []
    for component in phoenixedit.objects(node, "Components"):
        if (phoenixfields.get(component, "ComponentTemplate") or "")[:8] != RADIAL_GROUP:
            continue
        uid = int(phoenixfields.get(component, "UniqueId", 0) or 0)
        found = [values.get((uid, pid)) for pid in GROUP_FIELDS]
        out.append(
            tuple(
                default((uid, pid)) if value is None else value for value, pid in zip(found, GROUP_FIELDS, strict=True)
            )
        )
    return sorted(out, key=lambda group: int(group[0] or 0))


def preview_values(top, key: str) -> dict[str, object]:
    """The preview values a file carries for a list's elements (``DataSource`` paths ``30000001 9000000i ...``),
    as sample keys under the instance that holds them; ``top`` is its element tree."""
    out = {}
    for element in top.walk():
        if not element.guid:
            continue
        for path, value in phoenixfields.property_values(element.node).items():
            if len(path) > 2 and path[0] == 0x30000001 and value is not None:
                out[CSamples.key(f"{key}:{element.guid}", path)] = value
    return out

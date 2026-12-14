"""The design view's pick: what lies under a point of a placed frame, and a selection that survives a new layout.

``areas(frame, top)`` reads once what a layout left (the open file's boxes and the areas recorded for the input);
``under`` is the stack at a point, ``click``, ``deepest``, ``below``, ``enter`` and ``leave`` the gestures on an
``SSelection``; ``resolve`` and ``crumbs`` find the element and the files of a path. Nothing here lays out.
docs/ui-editor.md, "Selecting in the preview".
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..uicore.matrices import Matrix
from . import elements, playinput
from .layout import apply, bounds, invert
from .playstate import SHit, Trail

# The placing instances from the open file down, the element last: each step (instance GUID, its list index).
Path = Trail


@dataclass(frozen=True, eq=False)
class SArea:
    """One element a frame shows, as the pick reads it: its ``path``, its box (``matrix``, ``size``; ``inverse`` and
    ``bounds`` kept for the test), the masks over it, and for an element of the open file the frame's key of its box
    (``box_key``) and its parent's matrix (a drag moves in the parent's units). ``values`` is None where the layout
    left no record of the element."""

    path: Path
    name: str
    kind: str
    template: str | None
    matrix: Matrix
    size: tuple[float, float]
    inverse: Matrix
    bounds: tuple[float, float, float, float]
    clips: tuple = ()
    parent: Matrix | None = None
    box_key: int | None = None
    is_pickable: bool = True
    values: dict | None = None  # what the layout placed it with (its stored values, what the bindings wrote)
    space: Matrix | None = None  # the matrix its children are placed in (a container's file, a group's instances)


@dataclass(frozen=True)
class SAreas:
    """A frame's areas in draw order and by path."""

    order: tuple[SArea, ...] = ()
    by_path: dict = field(default_factory=dict)


@dataclass(frozen=True)
class SSelection:
    """What is selected (``path``, None: nothing) inside which entered placing (``level``, empty: the open file)."""

    level: Path = ()
    path: Path | None = None


@dataclass(frozen=True)
class SCrumb:
    """One step of the way from the open file to an entered one: the file's key, the placing instance's name (""
    for the open file) and the level a click on it leaves to."""

    key: str
    name: str
    level: Path


EMPTY = SAreas()


def own_path(element: elements.SElement) -> Path | None:
    """The path of an element of the open file, None for the file itself or an instance without a GUID."""
    return ((element.guid, None),) if element.guid and element.kind != "template" else None


def _area(path: Path, element, matrix: Matrix, size, **more) -> SArea:
    size = (float(size[0]), float(size[1]))
    template = element.template if element.kind == "container" else None
    return SArea(
        path, element.name, element.kind, template, matrix, size, invert(matrix), bounds(matrix, *size), **more
    )


def areas(frame, top: elements.SElement | None) -> SAreas:
    """What the pick can reach in ``frame``, in draw order: the elements of the open file (``top``) by their boxes,
    and after each of them what the layout recorded inside the file it places."""
    if frame is None or top is None:
        return EMPTY
    inner: dict[str, list] = {}
    own_records: dict[str, SHit] = {}
    for hit in frame.picks or frame.hits:  # a frame made by hand may hold the input's areas only
        if not all(step[0] for step in hit.trail):
            continue
        if len(hit.trail) == 1:
            own_records[hit.trail[0][0]] = hit
        else:
            inner.setdefault(hit.trail[0][0], []).append(hit)
    drawn = {key: (place, box) for place, (key, box) in enumerate(frame.boxes.items())}
    own = []
    for element in top.walk():
        key = id(element.node)
        found = drawn.get(key)  # pattern: ok (the frame keys its boxes so; the tree outlives it)
        path = own_path(element)
        if found is not None and path is not None:
            own.append((*found, key, element, path))
    order: list[SArea] = []
    for _place, box, key, element, path in sorted(own, key=lambda entry: entry[0]):
        is_pickable = box.is_visible and not box.is_mask and min(box.size) > 0
        record = own_records.get(element.guid)
        order.append(_area(path, element, box.matrix, box.size, clips=record.clips if record else (),
                           parent=box.parent, box_key=key, is_pickable=is_pickable,
                           values=record.values if record else None, space=record.matrix if record else None))  # fmt: skip
        for hit in inner.get(element.guid, ()) if element.kind == "container" else ():
            order.append(_area(hit.trail, hit.element, hit.matrix, hit.size, clips=hit.clips,
                               is_pickable=min(hit.size) > 0, values=hit.values, space=hit.matrix))  # fmt: skip
    return SAreas(tuple(order), {area.path: area for area in order})


def drop_target(found: SAreas, stack: list[Path], level: Path) -> Path | None:
    """Where something dropped on the ``stack`` under the pointer lands while ``level`` is entered: the topmost
    group of the entered file under the pointer, else None, the entered file itself (the open one at the top)."""
    depth = len(level)
    for path in stack:
        area = found.by_path.get(path)
        if area is not None and area.kind == "group" and len(path) == depth + 1 and path[:depth] == level:
            return path
    return None


def drop_point(found: SAreas, holder: Path, x: float, y: float, root_scale=(1.0, 1.0)) -> tuple[float, float]:
    """A point of the reference space in the units of what is dropped into: ``holder`` is the group's path or the
    entered container's (empty: the open file, whose root the window stretches by ``root_scale``)."""
    area = found.by_path.get(holder) if holder else None
    if area is None or area.space is None:
        return x / (root_scale[0] or 1.0), y / (root_scale[1] or 1.0)
    return apply(invert(area.space), x, y)


def contains(area: SArea, x: float, y: float) -> bool:
    """Whether a point of the reference space reaches the area: in its box and in every mask over it."""
    left, top, right, bottom = area.bounds
    if not (area.is_pickable and left <= x <= right and top <= y <= bottom):
        return False
    local_x, local_y = apply(area.inverse, x, y)
    if not (0 <= local_x <= area.size[0] and 0 <= local_y <= area.size[1]):
        return False
    return not area.clips or playinput.in_clips(area.clips, x, y)


def under(found: SAreas, x: float, y: float) -> list[Path]:
    """The paths under a point, the topmost (drawn last) first, each once."""
    return list(dict.fromkeys(area.path for area in reversed(found.order) if contains(area, x, y)))


def candidates(stack: list[Path], level: Path) -> list[Path]:
    """What a click can select at ``level`` from the ``stack`` under the pointer: the elements of the entered file,
    the topmost first (what lies inside a file they place counts for them)."""
    depth = len(level)
    inside = (path[: depth + 1] for path in stack if len(path) > depth and path[:depth] == level)
    return list(dict.fromkeys(inside))


def click(stack: list[Path], selection: SSelection) -> SSelection:
    """A plain click: the topmost element of the entered file; on something outside it, the element of the nearest
    file around both (the levels below are left); on nothing, no selection."""
    found = candidates(stack, selection.level)
    if found:
        return SSelection(selection.level, found[0])
    if not stack:
        return SSelection(selection.level, None)
    depth = 0
    while depth < min(len(selection.level), len(stack[0]) - 1) and stack[0][depth] == selection.level[depth]:
        depth += 1
    return SSelection(stack[0][:depth], stack[0][: depth + 1])


def deepest(stack: list[Path], selection: SSelection) -> SSelection:
    """Ctrl and a click: the deepest element under the pointer, its file entered."""
    return SSelection(stack[0][:-1], stack[0]) if stack else SSelection(selection.level, None)


def below(stack: list[Path], selection: SSelection) -> SSelection:
    """Alt and a click, or a second click on one spot: the next element below the selected one, round to the top."""
    found = candidates(stack, selection.level)
    if not found:
        return click(stack, selection)
    place = found.index(selection.path) + 1 if selection.path in found else 0
    return SSelection(selection.level, found[place % len(found)])


def enter(found: SAreas, selection: SSelection) -> SSelection:
    """A double click on the selected container: the widget file it places is entered (the same selection where it
    places none)."""
    path = selection.path
    area = found.by_path.get(path) if path is not None else None
    return SSelection(path, None) if path is not None and area is not None and area.template else selection


def leave(selection: SSelection) -> SSelection:
    """Esc: up one level with the container left selected; at the top, no selection."""
    if selection.level:
        return SSelection(selection.level[:-1], selection.level)
    return SSelection()


def _file_of(files, element: elements.SElement) -> tuple[str, elements.SElement] | None:
    """The widget file a container places: its key and its element tree, None where it places none or none reads."""
    key = element.template if element.kind == "container" else None
    root = files.root(key) if key else None
    return (key, elements.tree(root, files.names_of(root))) if key and root is not None else None


def _descend(files, key: str, top: elements.SElement, level: Path) -> list[tuple[SCrumb, elements.SElement]] | None:
    """Each file on the way down ``level`` with its element tree, None where a step is no longer there."""
    out = [(SCrumb(key, "", ()), top)]
    for depth, (guid, _index) in enumerate(level):
        element = elements.by_guid(top, guid) if guid else None
        placed = _file_of(files, element) if element is not None else None
        if element is None or placed is None:
            return None
        key, top = placed
        out.append((SCrumb(key, element.name, level[: depth + 1]), top))
    return out


def crumbs(files, key: str, top: elements.SElement, level: Path) -> list[SCrumb] | None:
    """The files from the open one (``key``, ``top``) down to the one entered at ``level``, None where a step of the
    level is no longer there."""
    way = _descend(files, key, top, level)
    return [crumb for crumb, _top in way] if way is not None else None


def resolve(files, key: str, top: elements.SElement, selection: SSelection):
    """Where a selection stands: (the entered file's key, its element tree, the selected element or None); None
    where the level is no longer there."""
    way = _descend(files, key, top, selection.level)
    if way is None:
        return None
    crumb, top = way[-1]
    guid = selection.path[-1][0] if selection.path else None
    return crumb.key, top, elements.by_guid(top, guid) if guid else None

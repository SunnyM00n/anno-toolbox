"""What a design view's pick does with a placed frame's areas, whatever engine placed it.

``SArea`` is one element a frame shows (its path, box and masks), ``SAreas`` a frame's areas in draw order and by path.
``under`` is the stack of paths at a point; ``click``, ``deepest``, ``below``, ``enter`` and ``leave`` are the gestures
on an ``SSelection`` and ``drop_target`` and ``drop_point`` find where a dropped palette entry lands. An engine reads
its areas from its frame (``uiengine/designpick`` does for Phoenix files); nothing here lays out.
docs/apps/ui-editor.md, "Selecting in the preview".
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .matrices import Matrix, apply, invert

# The placing instances from the open file down, the element last: each step (instance GUID, its list index).
Path = tuple[tuple[str | None, int | None], ...]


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


EMPTY = SAreas()


def is_inside(matrix: Matrix, size: tuple[float, float], x: float, y: float) -> bool:
    """Whether a point of the reference space lies in a box (``matrix``, ``size``); an empty box holds none."""
    width, height = size
    if width <= 0 or height <= 0:
        return False
    local_x, local_y = apply(invert(matrix), x, y)
    return 0 <= local_x <= width and 0 <= local_y <= height


def in_clips(clips: tuple, x: float, y: float) -> bool:
    """Whether a point lies inside every mask of ``clips`` (an exclusive mask lets everything through)."""
    return all(
        (clip.soft or {}).get("ExclusiveMask")
        or any(is_inside(piece.matrix, piece.size, x, y) for piece in clip.pieces or (clip,))
        for clip in clips
    )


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
    return not area.clips or in_clips(area.clips, x, y)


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

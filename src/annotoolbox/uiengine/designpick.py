"""The design view's pick for Phoenix files: what a layout left as areas, and where a selection stands in the files.

``areas(frame, top)`` reads once what a layout left (the open file's boxes and the areas recorded for the input) into
``uicore.framepick``'s areas, which the gestures work on; ``resolve`` and ``crumbs`` find the element and the files of a
path. Nothing here lays out. docs/apps/ui-editor.md, "Selecting in the preview".
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from ..uicore.framepick import EMPTY, Path, SArea, SAreas, SSelection
from ..uicore.matrices import Matrix, bounds, invert
from . import bindings, elements
from .playstate import SHit


@dataclass(frozen=True)
class SCrumb:
    """One step of the way from the open file to an entered one: the file's key, the placing instance's name (""
    for the open file) and the level a click on it leaves to."""

    key: str
    name: str
    level: Path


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


def binding_rows(root: dict, describe: Callable, guid: str | None) -> list[tuple[str, str, str]]:
    """The bindings of a file's graph that name the element `guid` (none for the file itself), as (operator, sources,
    targets), each end named by `describe`."""
    if not guid:
        return []
    return [
        (
            binding.op_name,
            ", ".join(describe(end) for end in binding.sources),
            ", ".join(describe(end) for end in binding.targets),
        )
        for binding in bindings.read(root).touching(guid)
    ]

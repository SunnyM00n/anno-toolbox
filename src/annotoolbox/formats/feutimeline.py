"""A sprite's timeline played frame by frame: the stage in each frame, and the label ranges (a component's states).

``frames(tags)`` evaluates a sprite's tags (``STag.children``) or the movie's like a Flash player: a placement puts a
character on a depth or, with the move flag, changes what is there; a property it does not name is kept (the file
format description's reading, not checked in the game). ``label_ranges`` runs each frame label to the frame before
the next (docs/formats/anno2205-fire-runtime.md, "States"). Frame scripts are not run: the movies' code is in ``DoABC``.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, replace

from . import feuread
from .feuread import CFeuError, SColorTransform, SMatrix, SPlacement, STag


@dataclass(frozen=True)
class SStageObject:
    """What one depth shows in one frame."""

    depth: int
    char_id: int
    name: str | None = None
    matrix: SMatrix = SMatrix()
    cxform: SColorTransform | None = None
    ratio: int | None = None
    clip_depth: int = 0
    blend: int = 0
    visible: bool = True
    cache_as_bitmap: bool = False


@dataclass(frozen=True)
class SFrame:
    number: int  # 1-based, as Flash counts
    labels: tuple[str, ...]
    objects: tuple[SStageObject, ...]  # back to front


@dataclass(frozen=True)
class SLabelRange:
    label: str
    first: int  # frame numbers, 1-based, both included
    last: int


def _remove_depth(tag: STag) -> int:
    """RemoveObject (character id, depth) and RemoveObject2 (depth): the depth taken away."""
    try:
        return struct.unpack_from("<H", tag.body, 0 if tag.code == feuread.REMOVE_OBJECT2 else 2)[0]
    except struct.error:
        raise CFeuError("a remove tag is cut off") from None


def _apply(current: SStageObject | None, placement: SPlacement) -> SStageObject:
    """The object at a depth after a placement: a placement without the move flag starts a new object, with it only
    the properties it names change."""
    moved = bool(placement.flags & feuread.PLACE_MOVE)
    if current is None or not moved:
        if placement.char_id is None:
            raise CFeuError(f"depth {placement.depth} is placed without a character")
        current = SStageObject(placement.depth, placement.char_id)
    flags = placement.flags
    changes: dict[str, object] = {}
    if placement.char_id is not None:
        changes["char_id"] = placement.char_id
    if placement.name is not None:
        changes["name"] = placement.name
    if flags & feuread.PLACE_HAS_MATRIX and placement.matrix is not None:
        changes["matrix"] = placement.matrix
    if flags & feuread.PLACE_HAS_CXFORM:
        changes["cxform"] = placement.cxform
    if placement.ratio is not None:
        changes["ratio"] = placement.ratio
    if flags & feuread.PLACE_HAS_CLIP_DEPTH:
        changes["clip_depth"] = placement.clip_depth
    if flags & feuread.PLACE3_HAS_BLEND:
        changes["blend"] = placement.blend
    if placement.visible is not None:
        changes["visible"] = placement.visible
    if placement.cache_as_bitmap is not None:
        changes["cache_as_bitmap"] = placement.cache_as_bitmap
    return replace(current, **changes)


def frames(tags: list[STag]) -> list[SFrame]:
    """Every frame of a timeline. Raises ``CFeuError`` for a depth that is moved or removed while it is empty, or
    placed without a character."""
    stage: dict[int, SStageObject] = {}
    labels: list[str] = []
    out: list[SFrame] = []
    for tag in tags:
        if tag.code in (feuread.PLACE_OBJECT2, feuread.PLACE_OBJECT3):
            placement = feuread.read_placement(tag)
            current = stage.get(placement.depth)
            if current is None and placement.flags & feuread.PLACE_MOVE:
                raise CFeuError(f"depth {placement.depth} is moved while empty (frame {len(out) + 1})")
            stage[placement.depth] = _apply(current, placement)
        elif tag.code in (feuread.REMOVE_OBJECT, feuread.REMOVE_OBJECT2):
            if stage.pop(_remove_depth(tag), None) is None:
                raise CFeuError(f"depth {_remove_depth(tag)} is removed while empty (frame {len(out) + 1})")
        elif tag.code == feuread.FRAME_LABEL:
            labels.append(feuread.cstr(tag.body, 0)[0])
        elif tag.code == feuread.SHOW_FRAME:
            out.append(SFrame(len(out) + 1, tuple(labels), tuple(stage[depth] for depth in sorted(stage))))
            labels = []
    return out


def label_ranges(timeline: list[SFrame]) -> list[SLabelRange]:
    """Each label with the frames it covers: from its own frame to the frame before the next label (or the end)."""
    marks = [(label, frame.number) for frame in timeline for label in frame.labels]
    if not marks:
        return []
    ends = [mark[1] - 1 for mark in marks[1:]] + [len(timeline)]
    return [SLabelRange(label, first, max(first, end)) for (label, first), end in zip(marks, ends, strict=True)]


def objects_at(timeline: list[SFrame], label: str) -> tuple[SStageObject, ...]:
    """The objects on the stage at the first frame of a label; raises ``KeyError`` for a label the timeline lacks."""
    for frame in timeline:
        if label in frame.labels:
            return frame.objects
    raise KeyError(label)

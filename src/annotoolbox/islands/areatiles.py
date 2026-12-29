"""``AreaTiles`` of an island's ``.a7minfo``: how many tiles each area has, one pair per area record.

The game indexes it by the area's kind (``key >> KIND_SHIFT``: 0 the sea's 0x0001, 1 the island's 0x2001, 2 0x4001), each
entry the count of tiles that carry that area's id in ``AreaIDs``, in kind order; a vanilla island's ``AreaIDs`` gives
back its own ``AreaTiles`` byte for byte. Only an ``.a7minfo`` that has the tag (islands of 448 tiles and up) keeps it.
``expected`` counts, ``stored`` reads, ``mismatch`` names a difference, ``fill`` writes, and ``refresh`` keeps the tag in
step with an edit of ``AreaIDs``.
"""

from __future__ import annotations

import struct

import numpy as np

from ..formats import filedb
from .donor117 import area_keys
from .islandgrid import read_sparse

KIND_SHIFT = 13  # bits 13 to 15 of an area id are its kind
TAG = "AreaTiles"
MIN_GRID = 448  # the grids whose ``.a7minfo`` carries the tag


def expected(keys: list[int], area_ids) -> list[tuple[int, int]]:
    """(kind, tile count) of each area ``keys`` (``donor117.area_keys``) over ``area_ids`` (rows of tile ids), in kind
    order."""
    ids = np.asarray(area_ids)
    return sorted(
        ((key >> KIND_SHIFT, int((ids == key).sum())) for key in dict.fromkeys(keys)), key=lambda pair: pair[0]
    )


def stored(a7minfo: filedb.STag) -> list[tuple[int, int]] | None:
    """The (kind, tile count) pairs the ``.a7minfo`` holds; None when it has no ``AreaTiles`` tag. A kind not followed
    by a count is left out."""
    tag = a7minfo.find(TAG)
    if tag is None:
        return None
    pairs: list[tuple[int, int]] = []
    kind: int | None = None
    for child in tag.children:
        data = getattr(child, "data", b"")
        if len(data) == 2:
            kind = struct.unpack("<H", data)[0]
        elif len(data) == 4 and kind is not None:
            pairs.append((kind, struct.unpack("<I", data)[0]))
            kind = None
    return pairs


def mismatch(a7minfo: filedb.STag, keys: list[int], area_ids) -> str:
    """What the stored ``AreaTiles`` gets wrong against ``AreaIDs``, as text; empty when they agree or the island holds
    no ``AreaTiles`` (``stored`` None: ``lacks`` says whether it should)."""
    have = stored(a7minfo)
    if have is None:
        return ""
    want = expected(keys, area_ids)
    return "" if have == want else f"stored {have}, counted from AreaIDs {want}"


def fill(a7minfo: filedb.STag, keys: list[int], area_ids) -> bool:
    """Rewrite ``AreaTiles`` from ``area_ids`` (rows of tile ids): a kind and a count for each area ``keys`` has, in
    kind order. Only an ``.a7minfo`` that has the tag gets it (a smaller island's holds none); True when it was
    written."""
    tag = a7minfo.find(TAG)
    if tag is None:
        return False
    children: list = []
    for kind, count in expected(keys, area_ids):
        children += [
            filedb.SAttrib("#32768", struct.pack("<H", kind)),
            filedb.SAttrib("#32768", struct.pack("<I", count)),
        ]
    tag.children = children
    return True


def read_ids(session: filedb.STag | None) -> np.ndarray | None:
    """The island's ``AreaIDs`` as an array (rows z), None when the session has none."""
    tag = session.path("AreaIDs") if session is not None else None
    return None if tag is None else np.asarray(read_sparse(tag))


def refresh(a7minfo: filedb.STag, session: filedb.STag | None, before: np.ndarray | None) -> bool:
    """Keep ``AreaTiles`` in step with the edits: rewritten from the session's ``AreaIDs`` when they are not ``before``
    (``read_ids`` taken ahead of the edits). True when the tag was rewritten."""
    now = read_ids(session)
    if session is None or now is None or a7minfo.find(TAG) is None:
        return False
    if before is not None and np.array_equal(before, now):
        return False
    return fill(a7minfo, area_keys(session), now)


def lacks(a7minfo: filedb.STag, grid_tiles: int) -> bool:
    """Whether an island of ``grid_tiles`` should carry ``AreaTiles`` and the ``.a7minfo`` has none."""
    return grid_tiles >= MIN_GRID and a7minfo.find(TAG) is None

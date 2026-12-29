"""The shortest and longest street bridge, and the river crossings they allow.

``read_bridge_length`` reads the installed 117's two values, ``count_crossings`` judges an island's grids as the
street build mode does: a bridge's length is its run of ford tiles plus the two banks (docs/streets.md, "The
bridge test"). The island check (``islandchecks.check_rivers``) reports the counts.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Mapping
from dataclasses import dataclass, replace

import numpy as np

from ..mod import vanilla117
from ..sources import anno117

BALANCING = vanilla117.MESH_GRAPH_BALANCING  # MeshGraphBalancing: the bridge lengths of every street of a game
ASSETS = anno117.ASSETS_XML_PATH
PROPERTIES = "data/base/config/export/properties.xml"  # what a field holds when the asset does not set it
BANK_TILES = 2  # a bridge's length counts the bank tile at each end


@dataclass(frozen=True)
class SBridgeLength:
    """``MeshGraphBalancing/PerType/Street``'s two values, in tiles from bank to bank."""

    BridgeLengthMin: int
    BridgeLengthMax: int

    def with_values(self, values: Mapping[str, object]) -> SBridgeLength:
        """These lengths with a mod's ``min`` and ``max`` in place of them, where it gives a number."""
        given = {"BridgeLengthMin": values.get("min"), "BridgeLengthMax": values.get("max")}
        return replace(self, **{name: value for name, value in given.items() if isinstance(value, int)})


def _block(text: str, after: str, holding: str) -> ET.Element | None:
    """The ``MeshGraphBalancing`` element that follows ``after``, or with ``after`` "" the one around ``holding``."""
    if after:
        start = text.find("<MeshGraphBalancing>", text.find(after)) if after in text else -1
    else:
        start = text.rfind("<MeshGraphBalancing>", 0, text.find(holding)) if holding in text else -1
    end = text.find("</MeshGraphBalancing>", start) if start >= 0 else -1
    if end < 0:
        return None
    try:
        return ET.fromstring(text[start : end + len("</MeshGraphBalancing>")])
    except ET.ParseError:
        return None


def read_bridge_length(game) -> SBridgeLength | None:
    """The street bridge lengths of the installed 117 (``game.read(path)``): the balancing asset's values, else the
    property's defaults; None when the game does not give both."""
    try:
        assets = game.read(ASSETS).decode("utf-8", errors="replace")
        properties = game.read(PROPERTIES).decode("utf-8", errors="replace")
    except (OSError, KeyError, ValueError):  # not there, or not readable: another game's install
        return None
    own = _block(assets, f"<GUID>{BALANCING}</GUID>", "")
    default = _block(properties, "", "<BridgeLengthMin>")
    found = {}
    for name in ("BridgeLengthMin", "BridgeLengthMax"):
        for block, path in ((own, f"PerType/Street/{name}"), (default, f".//{name}")):
            text = block.findtext(path) if block is not None else None
            if text and text.strip().isdigit():
                found[name] = int(text)
                break
    return SBridgeLength(**found) if len(found) == 2 else None


@dataclass(frozen=True)
class SCrossings:
    """The straight runs of ford tiles, by what a bridge there meets."""

    bridgeable: int = 0
    outside: int = 0  # a bank tile outside the island's build area
    too_short: int = 0
    too_long: int = 0

    @property
    def total(self) -> int:
        return self.bridgeable + self.outside + self.too_short + self.too_long


def _judge(run_tiles: int, has_banks: bool, length: SBridgeLength) -> str:
    span = run_tiles + BANK_TILES
    if span < length.BridgeLengthMin:
        return "too_short"
    if span > length.BridgeLengthMax:
        return "too_long"
    return "bridgeable" if has_banks else "outside"


def count_crossings(river: np.ndarray, ford: np.ndarray, build: np.ndarray, length: SBridgeLength) -> SCrossings:
    """Every run of ford tiles along x and along z with dry ground on both sides, judged. ``ford``: the grid the
    game walks for a bridge; ``build``: the island's build area, where the banks must lie."""
    counts: dict[str, int] = {}
    for fords, rivers, area in ((ford, river, build), (ford.T, river.T, build.T)):
        for row in range(fords.shape[0]):
            edges = np.flatnonzero(np.diff(np.concatenate(([0], fords[row].astype(np.int8), [0]))))
            for start, end in zip(edges[::2], edges[1::2], strict=True):
                if start == 0 or end == fords.shape[1] or rivers[row, start - 1] or rivers[row, end]:
                    continue  # no bank at an end: the grid's edge, or the run leads on along the river
                kind = _judge(int(end - start), bool(area[row, start - 1] and area[row, end]), length)
                counts[kind] = counts.get(kind, 0) + 1
    return SCrossings(**counts)

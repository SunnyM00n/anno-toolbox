"""2070's camera sequence files (``<map>.seq``): named sequences of timed keys (docs/cutscene-mapping.md, "What 2070 has").

``read`` takes the file's bytes and gives its sequences by name. A sequence holds four tracks: the camera's keys, the
look-at target's keys, the script variables set at a time, and the actors' keys. A key's position is a short binary value
inside the XML (a four-byte header, then three little-endian floats: x, height, z); it can hold any byte, so ``read``
turns each into text before the XML is parsed. ``CSequenceError`` for a file that is not a sequence file.
"""

from __future__ import annotations

import math
import re
import struct
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from .errors import CFormatError

POSITION = re.compile(rb"CDATA\[(.{16})\]", re.S)  # the header and three floats
HEADER_BYTES = 4


class CSequenceError(CFormatError):
    """The file is not a camera sequence file."""


@dataclass(frozen=True)
class SKey:
    """One key of the camera or target track: ``time_ms``, the place (x, height, z in tiles), ``roll`` and ``fov`` and
    the two ease flags. ``roll`` is in radians and ``fov`` in radians (0 on a target key) [I, from the ranges of the 1,789 camera keys of
    the 30 sequence files: roll from -0.5236 to 0.5061, which is -30 to 29 degrees, and its values fall on
    whole degrees and tenths of a radian; fov from 0.05 to 1.0, 0.4 in 1,057 keys, which as degrees would be a sliver]."""

    time_ms: int
    x: float
    y: float
    z: float
    roll: float = 0.0
    fov: float = 0.0
    is_eased_in: bool = False
    is_eased_out: bool = False


@dataclass(frozen=True)
class SVariableKey:
    """A script variable set to ``value`` at ``time_ms``."""

    time_ms: int
    name: str
    value: int


@dataclass(frozen=True)
class SActorKey:
    """An actor: the model file (a 2070 cfg path), its place at ``time_ms`` and the animation number."""

    time_ms: int
    x: float
    y: float
    z: float
    model: str
    animation: int


@dataclass(frozen=True)
class SSequence:
    name: str
    camera: tuple[SKey, ...] = ()
    target: tuple[SKey, ...] = ()
    variables: tuple[SVariableKey, ...] = ()
    actors: tuple[SActorKey, ...] = ()

    @property
    def length_ms(self) -> int:
        """The time of the last key of any track."""
        times = [key.time_ms for track in (self.camera, self.target, self.variables, self.actors) for key in track]
        return max(times, default=0)


def _hex(match: re.Match[bytes]) -> bytes:
    return b"HEX:" + match.group(1).hex().encode()


def _place(text: str | None) -> tuple[float, float, float]:
    if not text or not text.startswith("HEX:") or len(text) != 4 + 32:
        return 0.0, 0.0, 0.0
    raw = bytes.fromhex(text[4:])
    return struct.unpack("<3f", raw[HEADER_BYTES:])  # pattern: ok (the text is 32 hex digits: 16 bytes, checked above)


def _number(parent: ET.Element, path: str, default: float = 0.0) -> float:
    try:
        value = float(parent.findtext(path) or default)
    except ValueError:
        return default
    return value if math.isfinite(value) else default


def _key(node: ET.Element) -> SKey:
    x, y, z = _place(node.findtext("Position/Position"))
    return SKey(
        int(_number(node, "Time")),
        x,
        y,
        z,
        _number(node, "Roll/Value"),
        _number(node, "Fov/Value"),
        node.findtext("EaseIn") == "1",
        node.findtext("EaseOut") == "1",
    )


def _keys(track: ET.Element | None) -> tuple[SKey, ...]:
    return (
        tuple(sorted((_key(node) for node in track.findall("i")), key=lambda key: key.time_ms))
        if track is not None
        else ()
    )


def _variables(track: ET.Element | None) -> tuple[SVariableKey, ...]:
    out = []
    for node in track.findall("i") if track is not None else ():
        name = (node.findtext("Variable") or "").strip()
        if name:
            out.append(SVariableKey(int(_number(node, "Time")), name, int(_number(node, "Value"))))
    return tuple(sorted(out, key=lambda key: key.time_ms))


def _actors(track: ET.Element | None) -> tuple[SActorKey, ...]:
    out = []
    for node in track.iter("i") if track is not None else ():
        model = (node.findtext("m_pcCFG") or "").strip()
        if model:
            x, y, z = _place(node.findtext("Position/Position"))
            out.append(SActorKey(int(_number(node, "Time")), x, y, z, model, int(_number(node, "m_iAnimation"))))
    return tuple(sorted(out, key=lambda key: key.time_ms))


def _sequence(name: str, node: ET.Element) -> SSequence:
    return SSequence(
        name,
        _keys(node.find("Camera")),
        _keys(node.find("Target")),
        _variables(node.find("Variable")),
        _actors(node.find("m_ObjectKeys")),
    )


def read(data: bytes) -> dict[str, SSequence]:
    """The sequences of a file by name; a name that occurs twice keeps its first entry (the engine's map does)."""
    try:
        root = ET.fromstring(POSITION.sub(_hex, data).decode("latin-1"))
    except ET.ParseError as error:
        raise CSequenceError(f"not a camera sequence file: {error}") from error
    sequences = root.find("Sequences")
    if root.tag != "CameraControl" or sequences is None:
        raise CSequenceError("not a camera sequence file: no CameraControl with Sequences")
    out: dict[str, SSequence] = {}
    children = list(sequences)
    for key, value in zip(children[0::2], children[1::2], strict=False):
        name = (key.text or "").strip()
        if key.tag == "k" and value.tag == "v" and name:
            out.setdefault(name, _sequence(name, value))
    return out

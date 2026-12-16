"""What a warm open kept from the last one: an effect's text digest and the water's decoded maps (build cache).

Each is behind an environment switch that is off until it has been checked (``ANNO_OPEN_DIGEST_MEMO``,
``ANNO_OPEN_WATER_MAPS``); ``ANNO_OPEN_VERIFY=1`` makes both build the answer afresh as well and raise on a
difference. Entry points: ``kept_digest`` and ``kept_float_level`` (docs/rendering/performance.md, 6.15).
"""

from __future__ import annotations

import json
import os
import struct
from collections.abc import Callable

import numpy as np

from ..formats import fxeffect
from ..infra import buildcache

DIGEST_ENV = "ANNO_OPEN_DIGEST_MEMO"
WATER_MAPS_ENV = "ANNO_OPEN_WATER_MAPS"
VERIFY_ENV = "ANNO_OPEN_VERIFY"
DIGEST_NAMESPACE = "shader-digests"
MAPS_NAMESPACE = "float-maps"
DIGEST_VERSION = 1  # bump when what a digest is made of changes (the include rules of ``fxeffect``, the header)
MAPS_VERSION = 1  # bump when the decoders' output changes
_MAP_HEAD = struct.Struct("<4sII")  # tag, height, width: then the float32 RGBA texels


class CKeptMismatch(AssertionError):
    """A kept answer differs from the one built afresh (``ANNO_OPEN_VERIFY``)."""


def is_on(name: str) -> bool:
    """Whether a switch of this module is set (``=1``)."""
    return os.environ.get(name, "") == "1"


def _is_verifying() -> bool:
    return is_on(VERIFY_ENV)


def digest_key(read: fxeffect.Read, path: str, header_digest: str, marker: str) -> str:
    """The key of an effect's digest: the content of every file its text is made of (``path``, what it includes and the
    intrinsics header) and the header the descriptions make, so that a changed file is a new key."""
    files = sorted(
        {path, fxeffect.INTRINSICS, *fxeffect.includes_of(read, path), *fxeffect.includes_of(read, fxeffect.INTRINSICS)}
    )
    # the include rules and the text's rewrites are ``fxeffect``'s: an edit to them is a new key
    parts: list[bytes | str | int | None] = [
        DIGEST_VERSION,
        buildcache.code_version("formats.fxeffect"),
        path,
        header_digest,
        marker,
    ]
    for name in files:
        parts += [name, read(name)]
    return buildcache.digest(*parts)


def kept_digest(
    read: fxeffect.Read,
    path: str,
    header_digest: str,
    marker: str,
    make: Callable[[], tuple[str, bool]],
) -> tuple[str, bool]:
    """``make()`` (an effect text's digest and whether it holds ``marker``), or what the build cache kept for the same
    files; without the switch it is ``make()``."""
    if not is_on(DIGEST_ENV):
        return make()
    key = digest_key(read, path, header_digest, marker)
    kept = _read_digest(key)
    if kept is not None and not _is_verifying():
        return kept
    made = make()
    if kept is not None and kept != made:
        raise CKeptMismatch(f"{path}: kept digest {kept} against {made}")
    if kept is None:
        buildcache.put(DIGEST_NAMESPACE, key, json.dumps({"digest": made[0], "marked": made[1]}).encode("utf-8"))
    return made


def _read_digest(key: str) -> tuple[str, bool] | None:
    blob = buildcache.get(DIGEST_NAMESPACE, key)
    if blob is None:
        return None
    try:
        found = json.loads(blob)
        if isinstance(found, dict) and isinstance(found["digest"], str) and isinstance(found["marked"], bool):
            return found["digest"], found["marked"]
    except (ValueError, KeyError):
        pass
    return None  # a damaged entry is a miss


def maps_key(path: str, data: bytes) -> str:
    """The key of a decoded map: the file's path and bytes, and the decoders' code (a changed decoder is a new key)."""
    return buildcache.digest(MAPS_VERSION, buildcache.code_version("models.textures.ddsdecode"), path, data)


def kept_float_level(path: str, data: bytes, decode: Callable[[], np.ndarray]) -> np.ndarray:
    """``decode()`` (level 0 of the DDS file ``data`` as float32 RGBA), or what the build cache kept for the same bytes;
    without the switch it is ``decode()``."""
    if not is_on(WATER_MAPS_ENV):
        return decode()
    key = maps_key(path, data)
    kept = _read_map(key)
    if kept is not None and not _is_verifying():
        return kept
    made = decode()
    if kept is not None and (kept.shape != made.shape or kept.tobytes() != made.tobytes()):
        raise CKeptMismatch(f"{path}: kept map differs from the decoded one")
    if kept is None:
        flat = np.ascontiguousarray(made, np.float32)
        buildcache.put(MAPS_NAMESPACE, key, _MAP_HEAD.pack(b"F32A", *flat.shape[:2]) + flat.tobytes())
    return made


def _read_map(key: str) -> np.ndarray | None:
    blob = buildcache.get(MAPS_NAMESPACE, key)
    if blob is None or len(blob) < _MAP_HEAD.size:
        return None
    tag, height_px, width_px = _MAP_HEAD.unpack_from(blob)
    if tag != b"F32A" or len(blob) != _MAP_HEAD.size + height_px * width_px * 16:
        return None  # a damaged entry is a miss
    return np.frombuffer(blob, np.float32, offset=_MAP_HEAD.size).reshape(height_px, width_px, 4).copy()

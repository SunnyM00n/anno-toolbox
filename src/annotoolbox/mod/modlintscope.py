"""``mod lint`` rule S01: no asset a mod adds is locked account-wide.

117 registers every asset whose ``Locked/Scope`` is Account or CrossPlatform in the account file at each start
(docs/profile-data-shim.md, 7.2), so an asset a mod adds leaves a permanent entry in every player's account file unless
it carries the scope Participant. ``lint_scope`` reads every ``.xml`` of the mod, takes the assets its adding
operations (and its bare ``Asset`` elements) bring, and names the ones that would be account-wide. A caller that owns a
GUID range registers it at ``features.GUID_RANGES`` to cover assets of that range in any operation too. ``lint_mod``
runs it; ``mod build --strict-lint`` fails on it.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Callable
from pathlib import Path

from ..suite.apps import features
from . import guidrange, lockscope
from .modlintfinding import SFinding

SHOWN = 3  # the assets a file's finding names
ADD_TYPES = frozenset({"add", "assets", "addnextsibling", "addafter", "addprevsibling", "addbefore"})
ADD_SHORTHANDS = ("Add", "Append", "Prepend")  # the loader's attributes that name the path to add at


def describe(found: list[lockscope.SAccountAsset]) -> str:
    """The message of one file's finding: the count, then the first assets with their reason."""
    shown = "; ".join(f"{asset.guid} ({asset.template}: {asset.reason})" for asset in found[:SHOWN])
    more = f" and {len(found) - SHOWN} more" if len(found) > SHOWN else ""
    return (
        f"{len(found)} asset(s) of the mod would be locked account-wide, so 117 records them in the account file at "
        f"every start: {shown}{more}; set Locked/Scope to Participant"
    )


def _is_adding(operation: ET.Element) -> bool:
    """Whether a ``ModOp`` brings new elements: an adding ``Type`` or one of the add shorthands, and not skipped."""
    if operation.get("Skip") is not None:
        return False
    if (operation.get("Type") or "").lower() in ADD_TYPES:
        return True
    return any(operation.get(name) is not None for name in ADD_SHORTHANDS)


def added(data: bytes) -> list[bytes]:
    """The texts of the parts of a ModOps file that add assets: each adding ``ModOp`` and each bare ``Asset`` or
    ``Assets`` child of the root. Text that is not XML gives none."""
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        return []
    parts = [child for child in root if child.tag in ("Asset", "Assets")]
    parts += [child for child in root.iter("ModOp") if _is_adding(child)]
    return [ET.tostring(part) for part in parts]


def _found(data: bytes, is_ours: Callable[[int], bool] | None) -> list[lockscope.SAccountAsset]:
    """The account-wide assets of one file: those an adding operation brings and, with ``is_ours``, those of the
    caller's range wherever they stand; one entry per GUID."""
    by_guid: dict[int, lockscope.SAccountAsset] = {}
    for part in added(data):
        for asset in lockscope.scan(part, lambda guid: True):
            by_guid.setdefault(asset.guid, asset)
    if is_ours is not None:
        for asset in lockscope.scan(data, is_ours):
            by_guid.setdefault(asset.guid, asset)
    return list(by_guid.values())


def in_ranges(guid: int) -> bool:
    """Whether ``guid`` lies in a range registered at ``features.GUID_RANGES``."""
    spans = (guidrange.span_of(registered) for registered in features.extensions(features.GUID_RANGES).values())
    return any(first <= guid <= last for first, last in spans)


def lint_scope(mod: Path, is_ours: Callable[[int], bool] | None = None) -> list[SFinding]:
    """S01 per file of ``mod`` (nested mods included) that holds an added asset with an account-wide lock; a file
    that is not XML is left to the lint's own X01. ``is_ours(guid)`` (default ``in_ranges``): a GUID range whose
    assets count in any operation."""
    is_ours = is_ours or in_ranges
    out: list[SFinding] = []
    for path in sorted(mod.rglob("*.xml")):
        try:
            found = _found(path.read_bytes(), is_ours)
        except (OSError, lockscope.CLockScopeError):
            continue
        if found:
            out.append(SFinding("S01", path.relative_to(mod).as_posix(), describe(found)))
    return out

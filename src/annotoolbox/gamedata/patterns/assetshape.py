"""The shape of an asset in one game's reference sheet: its kind, its systems, what it lacks, and a new one's skeleton.

``shape_of(game, template, blocks, names)`` says which kind and which systems an asset of that template belongs to
and which blocks the kind's assets carry that this one does not (``Missing``). ``skeleton(game, system)`` is the
template and blocks of a new asset of a system, with ``guid_band`` naming the 117 band a project numbers it in
(``mod/guidbands``). It reads the stored files of ``gamedata/data/patterns/<game>/`` for 117, 1800 and 2205; no game and no
Qt. docs/reference/asset-patterns.md, system-patterns.md.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from ...mod import guidbands
from .. import systemlist
from . import patterndata

GAMES = ("117", "1800", "2205")
CORE_SHARE = 0.9  # a block this share of a kind's assets carry belongs to its pattern (asset-patterns.md)


class CAssetShapeError(ValueError):
    """A game with no sheet, an unreadable pattern file, or a system the sheet does not hold."""


@dataclass(frozen=True)
class SKindShape:
    kind: str
    assets: int
    templates: tuple[str, ...]
    selectors: tuple[tuple[str, str], ...]  # (template, name pattern; "" for every asset of the template)
    core: tuple[str, ...]  # the blocks at least ``CORE_SHARE`` of the kind's assets carry
    defaults: dict[str, frozenset[str]]  # per template, the blocks its defaults give every asset anyway


@dataclass(frozen=True)
class SSystemShape:
    system: str
    summary: str
    templates: tuple[str, ...]  # the templates of its own assets, then its scenes
    kinds: tuple[str, ...]


@dataclass(frozen=True)
class SAssetShape:
    template: str
    kinds: tuple[str, ...]
    systems: tuple[str, ...]
    missing: tuple[str, ...]  # the blocks of the first kind's pattern the asset neither has nor gets from its template


@dataclass(frozen=True)
class SSkeleton:
    system: str
    template: str
    kind: str | None
    blocks: tuple[str, ...]  # what a new asset starts with: its template's defaults and the kind's core blocks
    guid_band: str | None  # the project band of 117 a new asset is numbered in (None: the game has no bands)


def _folder(game: str, what: str) -> Path:
    if game not in GAMES:
        raise CAssetShapeError(f"no reference sheet of {game!r} (one of {', '.join(GAMES)})")
    return patterndata.kinds_dir(game) if what == "kinds" else patterndata.systems_dir(game)


def _read(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise CAssetShapeError(f"{path} is not readable: {error}") from error
    if not isinstance(data, dict):
        raise CAssetShapeError(f"{path} is not an object")
    return data


def _kind(data: dict, path: Path) -> SKindShape:
    try:
        total = max(int(data["assets"]), 1)
        core = tuple(row["name"] for row in data["components"] if row["count"] / total >= CORE_SHARE)
        selectors = tuple((row["template"], row.get("names", "")) for row in data["selectors"])
        defaults = {template: frozenset(blocks) for template, blocks in data["template_defaults"].items()}
        return SKindShape(data["kind"], int(data["assets"]), tuple(data["templates"]), selectors, core, defaults)
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        raise CAssetShapeError(f"{path} is not a kind pattern: {error!r}") from error


def _system(data: dict, path: Path) -> SSystemShape:
    try:
        rows = [row["template"] for row in (*data["features"], *data["ui_features"])]
        return SSystemShape(data["system"], data["summary"], tuple(dict.fromkeys(rows)), tuple(data["kinds"]))
    except (KeyError, TypeError, AttributeError) as error:
        raise CAssetShapeError(f"{path} is not a system file: {error!r}") from error


@lru_cache(maxsize=8)
def kinds(game: str) -> tuple[SKindShape, ...]:
    """Every stored kind of ``game``, by name."""
    return tuple(_kind(_read(path), path) for path in sorted(_folder(game, "kinds").glob("*.json")))


@lru_cache(maxsize=8)
def systems(game: str) -> tuple[SSystemShape, ...]:
    """Every stored system of ``game``, by name."""
    return tuple(_system(_read(path), path) for path in sorted(_folder(game, "systems").glob("*.json")))


def reset() -> None:
    kinds.cache_clear()
    systems.cache_clear()


def kinds_of(game: str, template: str, name: str = "") -> tuple[SKindShape, ...]:
    """The kinds whose selectors take an asset of ``template`` with this ``name`` (any name when ``name`` is empty)."""
    found = []
    for kind in kinds(game):
        for selector_template, pattern in kind.selectors:
            if selector_template == template and (not pattern or not name or re.search(pattern, name)):
                found.append(kind)
                break
    return tuple(found)


def systems_of(game: str, template: str) -> tuple[str, ...]:
    """The systems that list ``template`` among their own assets or scenes. 117 asks the generated systems list."""
    if game == "117":
        return systemlist.systems_of(template)
    return tuple(system.system for system in systems(game) if template in system.templates)


def missing_blocks(kind: SKindShape, template: str, blocks) -> tuple[str, ...]:
    """The core blocks of ``kind`` that an asset of ``template`` holding ``blocks`` lacks and its template does not give."""
    held = set(blocks) | kind.defaults.get(template, frozenset())
    return tuple(block for block in kind.core if block not in held)


def shape_of(game: str, template: str, blocks=(), name: str = "") -> SAssetShape:
    """Where an asset belongs in ``game``'s sheet and what the first kind's pattern says it lacks."""
    found = kinds_of(game, template, name)
    lacks = missing_blocks(found[0], template, blocks) if found else ()
    return SAssetShape(template, tuple(kind.kind for kind in found), systems_of(game, template), lacks)


def skeleton(game: str, system: str) -> SSkeleton:
    """The start of a new asset of ``system``: the system's first own template, the blocks its kind's pattern shares and,
    for 117, the project band to number it in. A system with no template of its own raises ``CAssetShapeError``."""
    row = next((item for item in systems(game) if item.system == system), None)
    if row is None:
        raise CAssetShapeError(f"{game} has no system {system!r}")
    if not row.templates:
        raise CAssetShapeError(f"the system {system!r} of {game} lists no template of its own: nothing to start from")
    template = row.templates[0]
    kind = next(iter(kinds_of(game, template)), None)
    blocks = tuple(dict.fromkeys([*sorted(kind.defaults.get(template, ())), *kind.core])) if kind else ()
    band = None
    if game == "117":
        band = system if system in guidbands.SYSTEM_BANDS else guidbands.band_for_new(template)
    return SSkeleton(system, template, kind.kind if kind else None, blocks, band)

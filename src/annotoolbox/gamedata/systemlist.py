"""Anno 117's systems as a list: which templates, scenes and asset kinds belong to which system.

``read()`` gives one ``SSystemRow`` per system of ``data/systems117.json`` (written by ``scripts/systems117.py`` from
the stored system files, docs/reference/system-patterns.md). ``systems_of(template)`` names the systems that
list a template, which the GUID bands and the asset editor's system view start from. No Qt.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).parent / "data" / "systems117.json"


class CSystemListError(ValueError):
    """The systems list is not the JSON object the generator writes."""


@dataclass(frozen=True)
class SSystemRow:
    system: str  # the kebab-case name of the system (``population-needs``)
    area: str
    summary: str
    templates: tuple[str, ...]  # the templates of its own assets
    scenes: tuple[str, ...]  # the templates of the scenes that show it
    kinds: tuple[str, ...]  # the asset kinds of the asset patterns that belong to it
    doc: str | None  # the page and section that tell it, relative to the Toolbox's documents


def parse(text: str) -> tuple[SSystemRow, ...]:
    """The rows of a systems list's text; a text that is not the list raises ``CSystemListError``."""
    try:
        data = json.loads(text)
        rows = [
            SSystemRow(
                row["system"],
                row["area"],
                row["summary"],
                tuple(entry["template"] for entry in row["templates"]),
                tuple(entry["template"] for entry in row["scenes"]),
                tuple(row["kinds"]),
                row.get("doc"),
            )
            for row in data["systems"]
        ]
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise CSystemListError(f"the systems list is unreadable: {exc!r}") from exc
    return tuple(rows)


@lru_cache(maxsize=4)
def _read(path: Path) -> tuple[SSystemRow, ...]:
    try:
        return parse(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise CSystemListError(f"the systems list {path} cannot be read: {exc}") from exc


def read(path: Path | None = None) -> tuple[SSystemRow, ...]:
    return _read(path or DATA)


def reset() -> None:
    _read.cache_clear()


def systems_of(template: str, path: Path | None = None) -> tuple[str, ...]:
    """The names of the systems that list ``template`` among their templates or scenes (none for one no system names)."""
    return tuple(row.system for row in read(path) if template in row.templates or template in row.scenes)

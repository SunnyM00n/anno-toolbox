"""The GUIDs of islands a project saves as new ones: numbers from the project's own range, kept in the project.

``CProjectIslandGuids(path, range, earlier)`` hands out ``get(island)``. The registry file ``island-guids.json`` keeps
every number, so the same island has the same GUID in every build (a savegame holds it). A project whose file does
not exist yet but whose islands were already built before ran under ``earlier`` (the editor's own scheme); the first
build records those numbers as they were, so nothing is renumbered, and every island after that takes the next
number of the range's islands band (``guidbands``; derived, only the numbers are saved). A project made empty gets its
file at once (``Project.save``). docs/tool-suite.md, sections 18 and 22.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from ...infra.i18n import tr
from ...mod import guidbands
from ...mod.guidrange import CRangeAllocator
from .. import carry

FILE = "island-guids.json"
ISLAND_BAND = "islands"  # the project's band for island assets (``guidbands.SYSTEM_BANDS``)


class IIslandNumbering(Protocol):
    """What the island build asks of a numbering: the editor's own scheme and this one both answer it."""

    def get(self, source: str) -> int: ...

    def name_assets(self, xml: str) -> str: ...

    def save(self) -> None: ...


class _CRegistry(CRangeAllocator):
    """The range allocator, with the numbers of islands saved before the range (``legacy``) carried in the file."""

    def __init__(self, start: int, end: int, registry: Path) -> None:
        self.m_legacy: dict[str, int] = {}
        try:
            bands = guidbands.project_bands(start, end)
        except ValueError:
            bands = None  # a range too small for one GUID per system is numbered in order
        super().__init__(start, end, registry=registry, bands=bands)

    def read_extra(self, data: dict) -> None:
        self.m_legacy.update({str(k): int(guid) for k, guid in data.get("legacy", {}).items()})

    def extra(self) -> dict:
        return {"legacy": dict(sorted(self.m_legacy.items(), key=lambda kv: kv[1]))}


class CProjectIslandGuids:
    """Island GUIDs from a project's range; islands numbered before it keep the number ``earlier`` gave them."""

    def __init__(self, path: Path, guid_range: tuple[int, int], earlier: IIslandNumbering) -> None:
        self.m_earlier = earlier
        self.m_first_run = not Path(path).is_file()
        try:
            self.m_registry = _CRegistry(*guid_range, registry=Path(path))
        except ValueError as exc:
            raise ValueError(f"{exc} (the project's GUID range changed after islands were numbered?)") from exc

    def get(self, source: str) -> int:
        registry = self.m_registry
        if source in registry.m_legacy:
            return registry.m_legacy[source]
        if self.m_first_run and source not in registry.known:
            registry.m_legacy[source] = self.m_earlier.get(source)
            return registry.m_legacy[source]
        return registry.get(source, band=ISLAND_BAND if registry.m_bands else None)

    def name_assets(self, xml: str) -> str:
        return self.m_earlier.name_assets(xml)

    def save(self) -> None:
        self.m_registry.save()
        self.m_earlier.save()


def create(path: Path, guid_range: tuple[int, int]) -> None:
    """An empty registry for a new project: every island it ever builds takes its number from the range."""
    if not Path(path).is_file():
        _CRegistry(*guid_range, registry=Path(path)).save()


def held(path: Path) -> list[int]:
    """The GUIDs a project's registry file has handed out (none: no file). A file that does not read raises
    ``CProjectFileError``: a check against the numbers must not pass on a file it could not read."""
    doc = carry.open("islandguids", Path(path))
    try:
        return sorted(int(guid) for guid in doc.require().get("guids", {}).values())
    except (ValueError, AttributeError, TypeError) as exc:
        raise carry.CProjectFileError(tr("common.project_file_not_read", path=doc.path, error=exc)) from exc

"""The parts a project's mod is built from, without a window: ``build_parts(project)``, the older games'
``deliveries()`` and the import's ``round_trip``. A part whose libraries are missing fails the build
(``CMissingExtra``) when the project holds work for it; it is never left out. docs/mod-import.md, "The build".
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from ...infra.i18n import tr
from ...paths import PACKAGE_DIR
from ..apps import appfolders, appplugins, features
from ..settings import CSettings
from . import archivemodbuild, carriedpart
from . import project as projects
from .projectimport import import_mod

log = logging.getLogger(__name__)

EXTRA = "gui"  # the extra of pyproject.toml that has every library a part needs
# the built-in apps' keys (``suite.apps.apps.BUILTIN``, which needs Qt): an added app cannot take one
BUILTIN_KEYS = frozenset(
    "islands assets models viewer ui objects mods sound texts maps saves particles converter".split()
)


class CMissingExtra(ValueError):
    """The project holds work of a part whose libraries are not installed."""


def _assets() -> projects.SPart:
    from ...assetedit import projectpart

    return projectpart.PART


def _islands() -> projects.SPart:
    from ...editor import projectpart

    return projectpart.PART


def ui_part() -> projects.SPart:
    """The UI app's part: the engine's and the Flash editor's, with the old interface's edit passed in."""
    from ...guiold import oldedit
    from ...uiengine import projectpart

    return projectpart.ui_part(oldedit.PART)


def _sound() -> projects.SPart:
    from ...soundedit import projectpart

    return projectpart.PART


def _models() -> projects.SPart:
    from ...viewer import projectpart

    return projectpart.PART


def _objects() -> projects.SPart:
    from ...objbuild import projectpart

    return projectpart.PART


def _particles() -> projects.SPart:
    from ...particleedit import projectpart

    return projectpart.PART


def _texts() -> projects.SPart:
    from ...textedit import projectpart

    return projectpart.PART


def _maps() -> projects.SPart:
    from ...mapedit import projectpart

    return projectpart.PART


@dataclass(frozen=True)
class _SSource:
    """One app's part: how to import it, its name (a string id) and the project folders its work is saved in, which
    can be looked at when the part cannot be imported."""

    load: Callable[[], projects.SPart]
    title: str
    folders: tuple[str, ...]

    def has_saved(self, project: projects.CProject) -> bool:
        return any(path.is_file() for folder in self.folders for path in (project.folder / folder).rglob("*"))


# in the order the build merges them, after the imported mod's carried files
SOURCES = (
    _SSource(_islands, "common.islands", (projects.ISLAND_EDITS,)),
    _SSource(_assets, "common.assets", (projects.ASSET_EDITS,)),
    _SSource(ui_part, "common.ui", (projects.UI_EDITS, "gui-edits")),
    _SSource(_sound, "sound.sound", ("sound-edits",)),
    _SSource(_models, "viewer.imported_models", (projects.MODEL_EDITS,)),
    _SSource(_objects, "objects.object_builder", ("object-edits",)),
    _SSource(_particles, "islands.particles", ("particle-edits",)),
    _SSource(_texts, "ui.texts", ("text-edits", projects.ASSET_EDITS)),
    _SSource(_maps, "maps.maps", ("map-edits",)),
)


def _missing_library(error: ModuleNotFoundError) -> str:
    """The library ``error`` says is not installed; a missing module of this package is a bug and is raised."""
    library = (error.name or "").split(".")[0]
    if not library or library == PACKAGE_DIR.name:
        raise error
    return library


def _extensions_part() -> list[projects.SPart]:
    """When the extension package did not load, a part that stops the build and says why: the apps it adds are not
    there to be asked for their work, and a mod built without it would silently lack that work."""
    why = features.failure()
    if not why:
        return []

    def render(_project, _settings, _log):
        raise ValueError(tr("common.build_extensions_failed", error=why))

    return [projects.SPart("unloaded:extensions", tr("common.apps"), lambda _project: True, render)]


def every_part(taken: set[str] | frozenset[str] = BUILTIN_KEYS) -> list[projects.SPart]:
    """Every part in merge order, then the added apps' (``taken``: the keys they cannot have); needs every
    library."""
    return [
        carriedpart.PART,
        *(source.load() for source in SOURCES),
        *appplugins.parts(appplugins.loaded(taken)),
        *_extensions_part(),
    ]


def build_parts(project: projects.CProject, left_out: list[str] | None = None) -> list[projects.SPart]:
    """The parts the build of ``project`` merges. A part that cannot be imported is left out only when the project
    has nothing saved for it, and is then logged and added to ``left_out`` (the build's summary shows it); else
    ``CMissingExtra`` names every such part."""
    parts, needed, libraries = [carriedpart.PART], [], set()
    for source in SOURCES:
        try:
            parts.append(source.load())
        except ModuleNotFoundError as error:
            library = _missing_library(error)
            is_layered = source.load is _assets and appfolders.layered_record(project) is not None
            if is_layered or source.has_saved(project):
                needed.append(tr(source.title))
                libraries.add(library)
            else:
                note = tr("common.build_part_left_out", part=tr(source.title), library=library)
                log.warning(note)
                if left_out is not None:
                    left_out.append(note)
    if needed:
        raise CMissingExtra(
            tr(
                "common.build_needs_extra",
                parts=", ".join(needed),
                libraries=", ".join(sorted(libraries)),
                extra=EXTRA,
            )
        )
    return [*parts, *appplugins.parts(appplugins.loaded(BUILTIN_KEYS)), *_extensions_part()]


def deliveries() -> dict[str, projects.SDelivery]:
    """How the games that load archives take a project (``suite.project.project.SDelivery``): the islands' delivery, with the
    imported archive mods in front. Without the islands' libraries, the archive mods alone (``build_parts`` has
    already refused a project with islands)."""
    try:
        islands = _islands()
    except ModuleNotFoundError as error:
        _missing_library(error)
        return archivemodbuild.deliveries()
    return archivemodbuild.deliveries(islands.deliveries)


def round_trip(mod: Path, folder: Path, say: Callable[[str], None] = lambda _t: None) -> carriedpart.STreeDiff:
    """The import's round trip over a built mod: ``mod`` imported as a new project in
    ``folder`` (hard links, nothing of ``mod`` changed, no settings touched), built back with ``build_parts``, and the
    build compared with ``mod``. An identical result means the Toolbox opens the mod and loses no file."""
    import_mod(Path(mod), Path(folder), None, say, should_use_links=True, is_hashed=False)
    project = projects.CProject.open(Path(folder))
    left_out: list[str] = []
    projects.build(project, build_parts(project, left_out), CSettings(), say, notes=left_out)
    return carriedpart.compare_trees(Path(mod), project.build_dir, say)

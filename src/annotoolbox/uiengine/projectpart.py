"""The UI editor's share of a project's mod (``suite.project.project.SPart``): the changed and new UI files of the project's
game, kept whole under ``ui-edits/<game>/<game path>``, and the check that every file they name exists.

``ui_part(...)`` builds what ``suite.project.buildparts.ui_part`` lists (``PART``, the Flash editor's ``flashui.projectpart`` and the parts passed in);
``save_file`` and ``EDITS.saved_files`` are the window's; ``check`` runs the reference check (``mod.phxrefs``) on
what the project holds. docs/tool-suite.md section 20, "Writing".
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from ..formats import phoenix
from ..infra.i18n import N_
from ..mod import phxrefs
from ..suite.project.buildout import CFileRef
from ..suite.project.project import UI_EDITS, CProject, SEditsFolder, SPart
from . import innerrefs

EDITS = SEditsFolder(UI_EDITS, ("anno117", "anno1800", "anno1404", "anno1701"))
PART = EDITS.part("ui", N_("common.ui"), "UI")


def ui_part(*others: SPart) -> SPart:
    """The UI app's one part: the Phoenix files, the Flash movies' (``flashui``) and the ``others`` the caller passes in
    (the old interface's edit of ``guiold``, which the engine may not import); each holds work for its own games only."""
    from ..flashui import projectpart as flash

    parts = (flash.PART, *others, PART)

    def has_work(project: CProject) -> bool:
        return any(part.has_work(project) for part in parts)

    def render(project: CProject, settings, log: Callable[[str], None]) -> dict[str, bytes | CFileRef]:
        files: dict[str, bytes | CFileRef] = {}
        for part in parts:
            if part.has_work(project):
                files |= part.render(project, settings, log)
        return files

    return SPart("ui", N_("common.ui"), has_work, render)


def sidecar(project: CProject, game: str, name: str) -> Path:
    """A file of the editor's own beside the UI files (``names``, ``samples``)."""
    return project.folder / UI_EDITS / f"{game}-{name}.json"


def save_file(project: CProject, game: str, path: str, data: bytes) -> Path:
    """Keep a changed or new UI file in the project (whole or not at all)."""
    return EDITS.save_files(project, game, {path: data})[0]


def lint_references(mod: Path) -> list:
    """Lint rule U07 (registered at ``features.MOD_LINTS`` by the apps' composition and the extensions):
    what a widget file or a scene of the mod holds that points nowhere inside itself, as ``SFinding`` rows. Needs no
    117 install; an orphaned group template is not a finding (``innerrefs``)."""
    from ..mod.modlint import SFinding

    folder = mod / phoenix.GENERATED
    if not folder.is_dir():
        return []
    schema = phoenix.load_schema()
    return [
        SFinding("U07", f"{phoenix.GENERATED}{path.name}", issue.english())
        for path in sorted(entry for entry in folder.iterdir() if entry.is_file())
        for issue in innerrefs.check_bytes(path.read_bytes(), schema)
        if issue.level == innerrefs.ERROR
    ]


def check(project: CProject, game: str, has_base: Callable[[str], bool], schema: dict | None = None) -> list[str]:
    """Every reference of the project's UI files that neither the project nor the game has (as the loader lint's
    U01 says it after a build)."""
    root = EDITS.folder(project, game)
    if not (root / phoenix.GENERATED).is_dir():
        return []
    return [f"{where}: {what}" for where, what in phxrefs.missing_refs(root, has_base, schema)]

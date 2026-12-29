"""The map editor's share of a project's mod (``suite.project.project.SPart``): the files an edited map becomes, kept whole
under ``map-edits/<game>/<game path>``, and the growth reports under ``map-edits/reports/`` (not part of the mod).

``PART`` is what ``suite.apps.apps.parts`` lists; ``save`` is the window's. docs/apps/map-editor.md "Writing it".
"""

from __future__ import annotations

from pathlib import Path

from ..infra.buildcache import write_atomic
from ..infra.i18n import N_
from ..suite.project.project import CProject, SEditsFolder, SOpened

EDITS = SEditsFolder("map-edits", ("anno117", "anno1800", "anno2070", "anno1404", "anno1701"))
PART = EDITS.part("maps", N_("maps.maps"), "Maps")
REPORTS = "reports"


def save(
    project: CProject,
    game: str,
    files: dict[str, bytes],
    earlier: set[str] = frozenset(),
    report: str = "",
    opened: SOpened | None = None,
) -> list[Path]:
    """Keep ``files`` (game path -> bytes) in the project; what an earlier save of the same map made and ``files``
    lacks is taken out again, except a file the project held before the session, which gets its old copy back
    (``SEditsFolder.replace``, ``opened``). ``report``: a growth's report, kept beside (``reports/<template>.grow.json``)."""
    saved = EDITS.replace(project, game, files, set(earlier), SOpened() if opened is None else opened)
    if report:
        name = next((file for file in files if file.endswith((".a7tinfo", ".www"))), "map").rsplit("/", 1)[-1]
        folder = project.folder / EDITS.edits / REPORTS
        write_atomic(folder / f"{name.rsplit('.', 1)[0]}.grow.json", report.encode("utf-8"))
    return saved

"""The sound editor's share of a project's mod (``suite.project.project.SPart``): the banks and loose clips the edits made, kept
whole under ``sound-edits/<game>/<game path>`` (the mod's own paths), and the one announcement to the live link.

``PART`` is what ``suite.apps.apps.parts`` lists; ``save`` is the window's. docs/apps/sound-editor.md "Files".
"""

from __future__ import annotations

from ..infra.i18n import N_
from ..suite.link import linkannounce
from ..suite.link.livelink import BANKS
from ..suite.project.project import CProject, SEditsFolder, SOpened

EDITS = SEditsFolder("sound-edits", ("anno117", "anno1800", "anno2205", "anno2070", "anno1404", "anno1701"))
PART = EDITS.part("sound", N_("sound.sound"), "Sound")


def save(
    project: CProject,
    game: str,
    files: dict[str, bytes],
    earlier: set[str] = frozenset(),
    opened: SOpened | None = None,
) -> linkannounce.SNotice:
    """Keep ``files`` (game path -> bytes) in the project and tell the live link; the text is for the status line.
    ``earlier``: what a previous save of the same bank made; what it holds that ``files`` lacks goes, except a file
    the project held before the session, which gets its old copy back (``SEditsFolder.replace``, ``opened``)."""
    EDITS.replace(project, game, files, set(earlier), SOpened() if opened is None else opened)
    return linkannounce.announce((BANKS,), project.mod_id, sorted(files), is_deployed=False)

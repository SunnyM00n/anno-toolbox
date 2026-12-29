"""The Texts app's answer for a project's text lines, which other apps read and write through ``suite.textlines``:
the lines a project holds over a game's, and one line written into the project's ``text-edits/<game>.json`` at once.

``lines(page, project, game)`` and ``write(page, project, game, language, key, text)``; ``page`` is the Texts
window when it is made (it then shows the written line's row at once), else None: the file alone is read and
written. docs/apps/text-editor.md, "Lines other apps write".
"""

from __future__ import annotations

from ..gamedata.texts.editfile import CEditFile, SEdit
from . import projectpart


def _open_doc(page, game: str):
    """The Texts window's document when it has ``game`` open, else None."""
    doc = getattr(page, "doc", None)
    return doc if doc is not None and getattr(page, "m_key", "") == game else None


def lines(page, project, game: str) -> dict[str, dict[str, str]]:
    """The project's lines over ``game``'s by language and text id: the open Texts window's (with what it has not
    kept yet), else the project's file. ``ValueError`` where the file is no text edit file."""
    doc = _open_doc(page, game)
    edits = doc.m_edits if doc is not None else CEditFile.load(projectpart.edits_path(project, game), game)
    return {language: {key: edit.text for key, edit in found.items()} for language, found in edits.m_texts.items()}


def write(page, project, game: str, language: str, key: str, text: str | None) -> str | None:
    """Write one line into the project's file now (``text`` None: the project's line goes); the Texts window, when
    it has the game open, takes it too and shows its row. The project's text of the line before, None for none.
    ``OSError`` or ``ValueError`` where the file cannot be read or written; nothing is changed then."""
    path = projectpart.edits_path(project, game)
    kept = CEditFile.load(path, game)
    before = kept.get(language, key)
    edit = SEdit(text.replace("\r\n", "\n").replace("\r", "\n")) if text is not None else None
    kept.put(language, key, edit)
    kept.save(path)
    doc = _open_doc(page, game)
    if doc is not None:
        with doc.m_busy:  # its row lists run off the window's thread
            before = doc.m_edits.get(language, key)
            doc.m_edits.put(language, key, edit)
        page.show_line(key)
    return before.text if before is not None else None

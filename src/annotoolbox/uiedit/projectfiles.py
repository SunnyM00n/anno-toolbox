"""The UI editor's files in the open project (Qt): ``keep`` writes one document into ``ui-edits/<game>/`` and tells the
running game, ``revert`` drops a document's edits and the project's copy of it.

Both take the window (``uiwindow.CUiWindow``), whose ``save`` and ``revert`` are the entry points; the window's own
state they touch is ``game``, ``doc``, ``m_docs``, ``m_ctx``, ``m_mirror`` and the file list.
docs/apps/ui-editor.md, "Keeping a file".
"""

from __future__ import annotations

from PySide6.QtWidgets import QMessageBox

from ..infra.i18n import N_, tr
from ..suite.apps import appfolders
from ..suite.link import linkannounce, livelink
from ..suite.widgets import dialogs
from ..uiengine import projectpart, uidoc
from . import buildnote, doctabs, problems

TITLE = N_("ui.dialog_title")


def tell_refused(window, error: Exception) -> None:
    """Say that a project file was not saved because it must not be replaced (one that did not read, a newer
    Toolbox's, one changed meanwhile); what was changed stays in the window, and a later save tries again."""
    QMessageBox.warning(window, tr(TITLE), str(error))


def keep(window, doc: uidoc.CUiDoc) -> bool:
    """Write one document into the project; False (and the reason shown) when it could not be written."""
    entry = window.game.m_files.m_entries.get(doc.m_key)
    path = entry.path if entry else f"{window.game.m_files.m_prefix}{doc.m_key}"
    if problems.refuse_save(window, doc):  # never written: the game would load it wrongly
        return False
    try:
        data = doc.to_bytes()
        destination = buildnote.keep(window, path, data)
    except (OSError, ValueError) as exc:
        dialogs.save_failed(window, tr(TITLE), exc)
        return False
    window.game.m_files.m_extra[doc.m_key] = data
    doc.m_undo.mark_clean()
    doc.m_origin = "project"
    window._fill_files()
    # deployed=False sends nothing, so there is no answer to wait for
    notice = linkannounce.announce((livelink.SCENES,), window.project().mod_id, [path], is_deployed=False)
    window.statusBar().showMessage(tr("ui.kept_project_path_notice", path=destination, notice=notice.text))
    if window.m_mirror is not None:
        window.m_mirror.kept(doc, path, data)  # with Push edits on: into the installed mod, the game reloads
    return True


def revert(window, doc: uidoc.CUiDoc) -> None:
    """Drop ``doc``'s edits and the project's copy of its file, after asking when there is a copy."""
    game = window.game
    entry = game.m_files.m_entries.get(doc.m_key)
    saved = appfolders.edited(window.project(), projectpart.EDITS, game.m_key).get(entry.path) if entry else None
    key = doc.m_key
    if saved is not None:
        if (
            QMessageBox.question(window, tr(TITLE), tr("ui.delete_projects_copy", path=saved))
            != QMessageBox.StandardButton.Yes
        ):
            return
        try:
            saved.unlink()
        except OSError as exc:
            QMessageBox.warning(window, tr(TITLE), tr("texts.path_not_written_error", path=saved, error=exc))
            return
    game.m_files.drop_copy(key)
    if window.m_ctx is not None:
        window.m_ctx.forget_file(key)  # what the other files placed of the edited tree goes with it
    window.m_docs.pop(key, None)
    shown = window.doc is doc
    if shown:
        window.doc = None
    if not game.m_tree.exists(entry.path if entry else ""):  # a file of the project only: gone with it
        game.m_files.m_entries.pop(key, None)
    window._fill_files()
    if shown and key in game.m_files.m_entries:
        window.open_file(key)
    elif shown:
        doctabs.show_none(window)  # a file of the project only: nothing is open now
    else:
        window._redraw()
        doctabs.refresh(window)

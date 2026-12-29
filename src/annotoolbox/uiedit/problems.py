"""The UI editor's Problems dock (Qt): what the preview could not resolve in the open file (widget files and pictures
the game does not have, fonts that did not load, values that are placeholders) beside the layout checks' findings
(``checkdock``), with the count of both in the dock's title.

``show_notes(window)`` lists the first after a layout; ``retitle(window)`` counts. docs/apps/ui-editor.md, "The window".
"""

from __future__ import annotations

import weakref

from PySide6.QtWidgets import QMessageBox

from ..formats import phoenixread
from ..infra.i18n import tr
from ..suite.widgets import dialogs
from ..uiengine import crossrefs, innerrefs, projectpart
from . import buildcheck


def cross_issues(window, root: dict) -> list[innerrefs.SIssue]:
    """What ``root`` leads to in the files and tables around it (``crossrefs``); none without an open game."""
    game = getattr(window, "game", None)
    return crossrefs.check(root, game.m_files.root) if game is not None else []


def notes(window) -> list[str]:
    """What the shown frame left open, one line each (none: every reference of the open file resolves)."""
    found = list(window.m_frame.notes) if window.m_frame is not None else []
    pictures = window.m_pictures
    found += [tr("ui.picture_not_game", name=name) for name in sorted(pictures.m_missing)] if pictures else []
    found += [tr("ui.picture_slot_no_icon", name=name) for name in sorted(pictures.m_standins)] if pictures else []
    found += window.m_fonts.notes() if window.m_frame is not None else []  # the game's fonts that did not load, and why
    made = sum(1 for key in window.m_samples.m_seen if key in window.m_samples.m_generated)
    if made:
        found.append(tr("ui.values_placeholders_sample_grey", n=made))
    return found


def show_notes(window) -> None:
    """The notes of the frame just shown, listed, and the build rules run again; the title counts them with the findings."""
    found = notes(window)
    window.checks.clear()
    window.checks.addItems(found or [tr("ui.every_reference_open_file_resolves")])
    window.m_note_count = len(found)
    retitle(window)
    window.build_checks.refresh()  # the build rules follow each shown frame, as the layout checks do


def retitle(window) -> None:
    """Problems (n): the notes, the layout checks' findings and the build rules' together."""
    findings = [found for found in window.layout_checks.m_findings if found.check != "note"]
    count = getattr(window, "m_note_count", 0) + len(findings) + len(window.build_checks.m_findings)
    window.docks["Problems"].setWindowTitle(tr("ui.title.problems_n", n=count))
    window.status_parts.set_problems(count)  # the status bar's count: a click shows the dock


def refuse_save(window, doc) -> bool:
    """Whether ``doc`` must not be written: an edit of this session broke its references to itself (``innerrefs``).
    Says what, each finding behind Details, in the error box; nothing is written, never silently. What the file
    brought when it was opened (a shipped file's, or one an older Toolbox wrote) does not refuse: it is said once as a
    warning, and the file is kept as it is."""
    opened = phoenixread.load(doc.m_original, doc.m_schema).m_root
    now = [*innerrefs.check(doc.m_root, doc.once_held), *cross_issues(window, doc.m_root)]
    new = innerrefs.introduced(now, [*doc.opened_issues, *cross_issues(window, opened)])
    old = innerrefs.errors(now)
    built = buildcheck.introduced(doc)
    if new or built:
        dialogs.show_error(
            window,
            tr("ui.dialog_title"),
            tr("ui.save_refused", name=doc.m_key) if new else tr("ui.build_refused", name=doc.m_key),
            tr("ui.save_refused_why") if new else tr("ui.build_refused_why"),
            tr("ui.save_refused_to_do"),
            "\n".join([*(issue.text() for issue in new), *(buildcheck.message_of(row) for row in built)]),
        )
    elif old and doc not in _g_warned:
        _g_warned.add(doc)
        dialogs.show_error(
            window,
            tr("ui.dialog_title"),
            tr("ui.save_kept_with_problems", name=doc.m_key),
            tr("ui.save_kept_with_problems_why"),
            tr("ui.save_kept_with_problems_to_do", revert=tr("ui.revert_file_games").replace("&", "")),
            "\n".join(issue.text() for issue in old),
        )
    return bool(new or built)


_g_warned: weakref.WeakSet = weakref.WeakSet()  # the documents whose problems from before were said already


def show_reference_check(window) -> None:
    """Say which files the project's UI files reference that neither the project nor the game has (the loader lint's U01),
    or that every one is there."""
    if window.game is None:
        return
    game = window.game
    found = projectpart.check(window.project(), game.m_key, game.m_tree.exists, game.m_files.m_schema)
    shown = "\n".join(found[:40]) if found else tr("ui.every_file_projects_ui_files")
    QMessageBox.information(window, tr("ui.dialog_title"), shown)

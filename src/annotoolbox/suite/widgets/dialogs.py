"""The Toolbox's two standard boxes (Qt): an error that says what failed, why and what to do, with the technical
text behind "Details"; and a question whose confirming button carries the verb of what it does.

``show_error(parent, title, what, why, to_do, details)`` and ``confirm(parent, title, text, verb)`` are the entries;
``error_details(error)`` is an exception as the text behind "Details". docs/tool-suite.md, "The standard boxes".
"""

from __future__ import annotations

import traceback
from collections.abc import Callable
from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QMessageBox

from ...infra.buildcache import write_atomic
from ...infra.i18n import tr


def error_details(error: BaseException) -> str:
    """An exception for the "Details" of an error box: its kind, its text and where it was raised."""
    return "".join(traceback.format_exception(type(error), error, error.__traceback__)).strip()


def error_box(parent, title: str, what: str, why: str = "", to_do: str = "", details: str = "") -> QMessageBox:
    """The box ``show_error`` shows, not yet shown: ``what`` failed as its text, ``why`` and ``to_do`` under it,
    ``details`` behind the Details button (no button without any)."""
    box = QMessageBox(QMessageBox.Icon.Warning, title, what, QMessageBox.StandardButton.Ok, parent)
    box.setInformativeText("\n\n".join(part for part in (why, to_do) if part))
    if details:
        box.setDetailedText(details)
    return box


def show_error(parent, title: str, what: str, why: str = "", to_do: str = "", details: str = "") -> None:
    """Say that something failed: what, why, what the person can do; the technical text only behind "Details"."""
    error_box(parent, title, what, why, to_do, details).exec()


def save_failed(parent, title: str, error: BaseException | str) -> None:
    """The one box for a save that did not happen: the file is as it was, and the reason is said."""
    QMessageBox.warning(parent, title, tr("common.could_not_save", error=error))


def export_to(
    parent,
    title: str,
    proposal: str,
    file_filter: str,
    make_bytes: Callable[[], bytes],
    on_error: Callable[[str, Exception], None] | None = None,
    error_title: str | None = None,
) -> str | None:
    """Ask where to save, write what ``make_bytes()`` gives whole or not at all, and return the file's name as the
    dialog gave it; None when the person cancelled or the file was not written (said by ``on_error(name, error)``,
    else in a box titled ``error_title``, ``title`` unless given)."""
    name, _ = QFileDialog.getSaveFileName(parent, title, proposal, file_filter)  # i18n: ok (a file filter)
    if not name:
        return None
    try:
        write_atomic(Path(name), make_bytes())
    except (OSError, ValueError) as error:  # open in a spreadsheet, a folder that takes no file
        if on_error is not None:
            on_error(name, error)
        else:
            QMessageBox.warning(
                parent, error_title or title, tr("texts.path_not_written_error", path=name, error=error)
            )
        return None
    return name


def confirm_box(parent, title: str, text: str, verb: str, is_destructive: bool = False) -> tuple[QMessageBox, object]:
    """The box ``confirm`` shows and its confirming button. Esc and closing the box cancel; Enter presses the verb,
    unless what it does cannot be taken back (``is_destructive``): then Enter cancels."""
    box = QMessageBox(QMessageBox.Icon.Question, title, text, parent=parent)
    role = QMessageBox.ButtonRole.DestructiveRole if is_destructive else QMessageBox.ButtonRole.AcceptRole
    yes = box.addButton(verb, role)
    cancel = box.addButton(tr("common.cancel"), QMessageBox.ButtonRole.RejectRole)
    box.setEscapeButton(cancel)
    box.setDefaultButton(cancel if is_destructive else yes)
    return box, yes


def confirm(parent, title: str, text: str, verb: str, is_destructive: bool = False) -> bool:
    """Ask before doing something, the confirming button named by ``verb`` ("Remove 3 mods", not OK); whether the
    person confirmed."""
    box, yes = confirm_box(parent, title, text, verb, is_destructive)
    box.exec()
    return box.clickedButton() is yes

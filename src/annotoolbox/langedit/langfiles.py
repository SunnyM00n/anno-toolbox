"""The translation window's files: a new language, an import (JSON, CSV, XLIFF, PO), the exports (the changes, the
shown rows, the whole language file for the repository). Each takes the ``LangWindow`` it works for; a file that does
not read or a folder that takes no file is said, never raised.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QInputDialog, QMessageBox

from ..gamedata.texts import exchange
from ..infra import i18n
from ..infra.buildcache import write_atomic
from ..infra.i18n import N_, tr, trn
from ..suite.widgets import dialogs
from . import langcheck

TITLE = N_("translate.title")
GAME = "Anno Toolbox"  # the "original" of an exported file
FILE_TYPES = "*.json *.csv *.xlf *.xliff *.po"
CODE_PROBLEMS = {
    "code": N_("translate.code_bad"),
    "exists": N_("translate.code_exists"),
    "name": N_("translate.name_empty"),
}


def new_language(window) -> str:
    """Ask for a code and a name and begin the language; its code, "" when nothing was added."""
    code, is_accepted = QInputDialog.getText(window, tr("translate.new_language"), tr("translate.new_code"))
    if not is_accepted:
        return ""
    name, is_accepted = QInputDialog.getText(window, tr("translate.new_language"), tr("translate.new_name"))
    if not is_accepted:
        return ""
    if why := window.doc.add_language(code, name):
        QMessageBox.warning(window, tr(TITLE), tr(CODE_PROBLEMS[why]))
        return ""
    return code.strip().lower()


def _write(window, path: Path, data: bytes) -> bool:
    """Write an export; a folder that takes no file is said in a warning, not raised."""
    try:
        write_atomic(path, data)
    except OSError as error:
        dialogs.save_failed(window, tr(TITLE), error)
        return False
    return True


def _rows(window, code: str, ids: list[str]) -> list[exchange.SRow]:
    doc = window.doc
    return [
        exchange.SRow(ident, doc.text_line(i18n.DEFAULT, ident), doc.text_line(code, ident),
                     (doc.used_at(ident) or [""])[0], doc.section(ident))
        for ident in ids
    ]  # fmt: skip


def export_changes(window, code: str) -> None:
    """The changed entries (a checkout: the whole file) as a language file, to send in."""
    path, _ = QFileDialog.getSaveFileName(
        window, tr("translate.export_file"), f"{code}.json", "JSON (*.json)"
    )  # i18n: ok
    if path and _write(window, Path(path), window.doc.export_json(code).encode("utf-8")):
        window.statusBar().showMessage(tr("translate.export_done", path=path))


def export_table(window, code: str, ids: list[str]) -> None:
    """The rows shown, as CSV, XLIFF or PO (the Texts app's writers)."""
    filters = "CSV (*.csv);;XLIFF (*.xlf);;PO (*.po)"
    path, _ = QFileDialog.getSaveFileName(window, tr("translate.export_table"), f"{code}.csv", filters)  # i18n: ok
    if not path:
        return
    data = exchange.write(exchange.format_of(path), _rows(window, code, ids), GAME, i18n.DEFAULT, code)
    if _write(window, Path(path), data):
        window.statusBar().showMessage(tr("translate.export_done", path=path))


def read_rows(path: str) -> list[tuple[str, str]]:
    """The (id, text) rows of a translation file: the language's JSON, or CSV, XLIFF, PO; ValueError or OSError says
    why it does not read."""
    if path.lower().endswith(".json"):
        sections = i18n.read_path(Path(path))
        if not isinstance(sections, dict):  # JSON, but no language file (a list, a number)
            raise ValueError(tr("texts.not_readable_file", fmt="JSON", error=type(sections).__name__))
        return [(ident, " | ".join(langcheck.forms_of(entry))) for ident, entry in i18n.flatten(sections).items()]
    return [(row.id, row.target) for row in exchange.read(exchange.format_of(path), Path(path).read_bytes())]


def import_file(window, code: str):
    """A translation file applied to the language ``code`` as one undo step; the doc's ``Applied`` count, None when the
    file was not chosen or did not read."""
    path, _ = QFileDialog.getOpenFileName(
        window, tr("translate.import_file"), "", tr("translate.files_filter", patterns=FILE_TYPES)
    )
    if not path:
        return None
    try:
        rows = read_rows(path)
    except (ValueError, OSError) as error:
        QMessageBox.warning(window, tr(TITLE), tr("translate.import_failed", error=error))
        return None
    return window.apply_as_one_step(tr("translate.undo_import"), code, lambda: window.doc.apply_rows(code, rows))


def export_repo(window, code: str) -> None:
    """The whole language file as ``<code>.json``, to drop into the repository's ``infra/lang`` as it is."""
    doc = window.doc
    text, wrong, missing = doc.repo_file(code)
    if (
        wrong
        and QMessageBox.question(
            window, tr(TITLE), trn("translate.export_repo_bad", len(wrong), ids=", ".join(wrong[:8]))
        )
        != QMessageBox.StandardButton.Yes
    ):
        return
    path, _ = QFileDialog.getSaveFileName(
        window, tr("translate.export_repo"), f"{code}.json", "JSON (*.json)"
    )  # i18n: ok
    if path and _write(window, Path(path), text.encode("utf-8")):
        window.statusBar().showMessage(
            tr("translate.export_repo_done", path=path, missing=len(missing), total=len(doc.english_ids()))
        )

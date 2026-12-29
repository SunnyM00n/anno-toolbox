"""Help > Report a crash: the helper library's newest crash report shown, and the issue tracker's new-issue page opened.

``find_newest(folder)`` finds the newest ``crash-*.txt`` the library wrote into the game's log folder;
``make_issue_url(repository)`` is the new-issue page with a fixed title and text (nothing from the report and nothing
about the person: the file is attached by hand); ``show(window)`` reads the report off the window's thread and shows it
in a ``CCrashReportDialog``. ``centralmenu.attach_help_entries`` puts it into the Toolbox window's Help menu.
"""

from __future__ import annotations

from pathlib import Path
from typing import NamedTuple
from urllib.parse import urlencode

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices, QFontDatabase
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QMessageBox, QPlainTextEdit, QVBoxLayout

from ....infra.i18n import tr
from ....sources import gametree
from ... import background
from ...update import updates

GAME = "anno117"
PATTERN = "crash-*.txt"  # the library's name: crash-<date>-<time>.txt, so the newest sorts last
REPORT_MAX_BYTES = 4 << 20  # a report is about 30 KB; a larger file is not one of the library's
REPOSITORY = "SunnyM00n/anno-toolbox"  # where the reports go while the edition's build names no release page
ISSUE_TITLE = "Crash report"
ISSUE_BODY = (
    "The game crashed while the helper library ran.\n\n"
    "What I was doing when it crashed:\n\n\n"
    "The crash file is attached (drag crash-<date>-<time>.txt from the game's log folder into this box).\n"
)  # English on purpose: the issue tracker's language, and the same text for everyone


class SCrashFile(NamedTuple):
    """A report as read: its path and text; error says why it could not be read ("" when it was)."""

    path: Path
    text: str
    error: str = ""


def find_log_folder() -> Path:
    """The game's log folder, where the library writes its reports (the moved Documents folder included)."""
    return gametree.user_dir(GAME) / "log"


def find_newest(folder: Path) -> Path | None:
    """The newest crash report in ``folder``, None when there is none."""
    try:
        found = sorted(path for path in folder.glob(PATTERN) if path.is_file())
    except OSError:
        return None
    return found[-1] if found else None


def read_newest(folder: Path) -> SCrashFile | None:
    """The newest report and its text, None when the folder has none (off the window's thread)."""
    path = find_newest(folder)
    if path is None:
        return None
    try:
        if path.stat().st_size > REPORT_MAX_BYTES:
            return SCrashFile(path, "", f"larger than {REPORT_MAX_BYTES >> 20} MB")
        return SCrashFile(path, path.read_text(encoding="utf-8", errors="replace"))
    except OSError as error:
        return SCrashFile(path, "", str(error))


def make_issue_url(repository: str = "") -> str:
    """The repository's new-issue page with the crash label and the fixed text."""
    repository = repository or updates.RELEASES or REPOSITORY
    query = urlencode({"title": ISSUE_TITLE, "labels": "crash", "body": ISSUE_BODY})
    return f"https://github.com/{repository}/issues/new?{query}"


class CCrashReportDialog(QDialog):
    """The report as text, with the folder it lies in and the new-issue page one click away."""

    def __init__(self, report: SCrashFile, parent=None) -> None:
        super().__init__(parent)
        self.m_report = report
        self.setWindowTitle(tr("central.crash_report_title"))
        self.resize(900, 700)
        layout = QVBoxLayout(self)
        intro = QLabel(tr("central.crash_report_intro", name=report.path.name))
        intro.setWordWrap(True)
        layout.addWidget(intro)
        self.m_text = QPlainTextEdit(report.text, readOnly=True)
        self.m_text.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        layout.addWidget(self.m_text)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self.m_folder = buttons.addButton(tr("central.crash_report_folder"), QDialogButtonBox.ButtonRole.ActionRole)
        self.m_issue = buttons.addButton(tr("central.crash_report_issue"), QDialogButtonBox.ButtonRole.ActionRole)
        self.m_folder.clicked.connect(self.open_folder)
        self.m_issue.clicked.connect(self.open_issue)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def open_folder(self) -> bool:
        return QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.m_report.path.parent)))

    def open_issue(self) -> bool:
        return QDesktopServices.openUrl(QUrl(make_issue_url()))


def show_found(window, folder: Path, found: SCrashFile | None | BaseException):
    """What the read found, shown: the dialog, or a message when there is no report or it cannot be read."""
    if found is None:
        QMessageBox.information(
            window, tr("central.crash_report_title"), tr("central.crash_report_none", folder=str(folder))
        )
        return None
    if isinstance(found, BaseException) or found.error:
        why = str(found) if isinstance(found, BaseException) else found.error
        name = folder.name if isinstance(found, BaseException) else found.path.name
        QMessageBox.warning(
            window, tr("central.crash_report_title"), tr("central.crash_report_unread", name=name, error=why)
        )
        return None
    dialog = CCrashReportDialog(found, window)
    dialog.show()
    return dialog


def show(window, folder: Path | None = None, is_waiting: bool = False) -> None:
    """Help > Report a crash: the newest report read off the window's thread, then shown for ``window``."""
    folder = folder or find_log_folder()
    worker = background.CBackground(window)  # the window keeps it
    worker.run(lambda: read_newest(folder), lambda found: show_found(window, folder, found), is_waiting)

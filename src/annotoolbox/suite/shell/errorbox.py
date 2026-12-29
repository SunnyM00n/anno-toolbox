"""The message box an error nobody caught is shown in (``suite.cli.report_errors``): the windowed program has no console."""

from __future__ import annotations

import sys
import threading
from pathlib import Path

from ...infra.i18n import tr


def show(text: str, path: Path | None) -> None:
    """The error in a box where a Qt application runs on the main thread; nothing otherwise (a thread's error is only
    logged, and a program without windows has no box)."""
    if "PySide6" not in sys.modules or threading.current_thread() is not threading.main_thread():
        return
    from PySide6.QtWidgets import QApplication, QMessageBox

    from . import splash
    from .shell import TITLE

    splash.close()  # a box behind the start-up screen would never be seen
    if QApplication.instance() is not None:
        where = "\n\n" + tr("assets.details_path", path=path) if path else ""
        QMessageBox.critical(None, TITLE, tr("assets.something_went_wrong", error=text) + where)

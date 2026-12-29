"""The one place a test process gets its ``QApplication``: whichever test makes it first would otherwise decide whether
cycles of dead windows are collected on the GUI thread (as the program does) or on whatever thread allocates."""

from __future__ import annotations


def application():
    """The process's ``QApplication`` (made when there is none), with the cycle collector on the GUI thread."""
    from PySide6.QtWidgets import QApplication

    from annotoolbox.suite.background import collect_on_gui_thread

    app = QApplication.instance() or QApplication([])
    collect_on_gui_thread(app)  # idempotent
    return app

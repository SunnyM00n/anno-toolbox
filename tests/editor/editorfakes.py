"""Stand-ins for the Islands app's window: the main window over a settings file, the synthetic island opened in it and the
signal stand-in. The island stand-ins are in ``tests/islandkit/islandkitfakes``."""

from __future__ import annotations

import time

from tests import qtapp
from tests.islandkit.islandkitfakes import FakeEditor

from annotoolbox.editor import editorapp
from annotoolbox.editor.desktop import workbench
from annotoolbox.suite.settings import CSettings


def desktop_window(tmp_path):
    qt = qtapp.application()
    settings = CSettings(anno117=str(tmp_path), anno2070=str(tmp_path), mods=str(tmp_path / "mods"))
    path = tmp_path / "settings.json"
    settings.save(path)
    return qt, workbench.CMainWindow(editorapp.CApp(path))


def wait_for_open(main, timeout_s: float = 60.0) -> None:
    """Return when the island ``main`` reads in the background is attached or has failed: the job's thread is joined and
    its callback comes through the event loop."""
    from PySide6.QtWidgets import QApplication

    deadline = time.monotonic() + timeout_s
    while main.m_loading is not None and time.monotonic() < deadline:
        main.m_background.join(0.05)
        QApplication.processEvents()
    assert main.m_loading is None, "the island was not read in time"


def open_fake_island(main, name: str = "isle"):
    """The synthetic island opened in ``main`` (read off the window's thread, waited for); its document."""

    def open_island(kind, name):
        main.m_app.m_editor = FakeEditor()
        return {"kind": "built", "name": name, "editable": True, "buildable": True}

    main.m_app.open = open_island
    main.open("built", name)
    wait_for_open(main)
    return main.m_doc


class FakeSignal:
    """A Qt signal that records what it was sent."""

    def __init__(self):
        self.sent = []

    def emit(self, value):
        self.sent.append(value)

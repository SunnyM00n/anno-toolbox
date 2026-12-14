"""The leftover windows of a test session are deleted at its end (tests/qtcleanup.py). Run in a process of its own: the
function deletes every open window, which the session's other tests may still hold."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")

SCRIPT = """
from PySide6.QtWidgets import QApplication, QWidget
from tests import qtcleanup

app = QApplication([])
open_windows = [QWidget() for _ in range(3)]
print(qtcleanup.release_windows(), len(QApplication.topLevelWidgets()), qtcleanup.release_windows())
"""


OVERFLOW_SCRIPT = """
from PySide6.QtWidgets import QApplication, QMainWindow, QToolBar
from tests import qtcleanup

app = QApplication([])
windows = []
for _ in range(20):
    window = QMainWindow()
    bar = QToolBar("bar", window)
    for number in range(12):
        bar.addAction(f"entry {number}")
    window.addToolBar(bar)
    window.resize(120, 120)
    window.show()
    app.processEvents()
    windows.append(window)
print(qtcleanup.release_windows(), len(QApplication.topLevelWidgets()))
"""


def _run(script: str) -> subprocess.CompletedProcess:
    root = Path(__file__).resolve().parents[1]
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "PYTHONPATH": str(root)}
    return subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, env=env, cwd=root, timeout=120
    )


def test_every_open_top_level_widget_is_deleted_and_counted():
    done = _run(SCRIPT)
    assert done.returncode == 0, done.stderr
    assert done.stdout.split() == ["3", "0", "0"]  # three were open, none is left, a second call finds nothing


def test_a_popup_a_widget_owns_is_left_to_its_owner():
    """A tool bar that overflows keeps a menu (a top-level popup) it points to; deleting that menu first crashes."""
    done = _run(OVERFLOW_SCRIPT)
    assert done.returncode == 0, done.stderr
    assert done.stdout.split() == ["20", "0"]  # only the windows count, the popups went with them

"""tests/qtapp.py: the one way a test gets its QApplication, with the cycle collector on the GUI thread."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from tests import qtapp

from annotoolbox.suite import background


def test_the_application_is_one_and_collects_on_the_gui_thread_whoever_asks_first():
    first = qtapp.application()
    assert qtapp.application() is first
    assert background.is_collecting_on_gui_thread()

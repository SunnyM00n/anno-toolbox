"""The Sound editor tests' fixtures."""

from __future__ import annotations

import pytest


@pytest.fixture
def sound_window(qt):
    """The Sound window offscreen with nothing open (a test sets its ``doc`` or opens a bank); deleted afterwards. The other
    sound tests import it (with ``bank_window``): one setup for every test of the window."""
    pytest.importorskip("PySide6")

    from annotoolbox.soundedit.soundwindow import CSoundWindow
    from annotoolbox.suite.settings import CSettings

    window = CSoundWindow(CSettings())
    window.m_is_synchronous = True  # the reads on the test's thread; the off-thread test turns it off
    yield window
    window.deleteLater()

"""What ``long_lived`` keeps out of the cycle collector is always handed back: also when the work raises, and when the
Viewer's window closes or opens another game."""

from __future__ import annotations

import gc
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from annotoolbox.suite import background


@pytest.fixture(autouse=True)
def clean_collector():
    gc.unfreeze()
    yield
    gc.unfreeze()
    gc.enable()


def test_long_lived_freezes_and_enables_when_the_work_raises():
    keep = [[]]
    keep[0].append(keep)  # a cycle alive across the work
    with pytest.raises(RuntimeError), background.long_lived():
        assert not gc.isenabled()
        raise RuntimeError("the build failed")
    assert gc.isenabled() and gc.get_freeze_count() > 0
    background.release_long_lived()
    assert gc.get_freeze_count() == 0


def test_keep_long_lived_pairs_with_release():
    background.keep_long_lived()
    assert gc.get_freeze_count() > 0
    background.release_long_lived()
    assert gc.get_freeze_count() == 0


def test_the_viewer_window_closing_unfreezes(tmp_path):
    from PySide6.QtWidgets import QApplication

    from annotoolbox.suite.settings import CSettings
    from annotoolbox.viewer.viewerwindow import CViewerWindow

    QApplication.instance() or QApplication([])
    window = CViewerWindow(CSettings(workspace=str(tmp_path / "ws")), None)
    with background.long_lived():
        pass
    assert gc.get_freeze_count() > 0
    window.close()
    assert gc.get_freeze_count() == 0

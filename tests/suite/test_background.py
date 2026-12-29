"""What ``long_lived`` keeps out of the cycle collector is always handed back: also when the work raises, and when the
Viewer's window closes or opens another game."""

from __future__ import annotations

import gc

import pytest

pytest.importorskip("PySide6")

from annotoolbox.suite import background


@pytest.fixture(autouse=True)
def clean_collector():
    was_enabled = gc.isenabled()  # off where the GUI thread collects (a test with ``qt`` in this process)
    gc.unfreeze()
    yield
    gc.unfreeze()
    if was_enabled:
        gc.enable()
    else:
        gc.disable()


def test_long_lived_freezes_and_enables_when_the_work_raises(monkeypatch):
    monkeypatch.setattr(background, "_g_gui_collects", False)
    gc.enable()
    keep = [[]]
    keep[0].append(keep)  # a cycle alive across the work
    with pytest.raises(RuntimeError), background.long_lived():
        assert not gc.isenabled()
        raise RuntimeError("the build failed")
    assert gc.isenabled() and gc.get_freeze_count() > 0
    background.release_long_lived()
    assert gc.get_freeze_count() == 0


def test_long_lived_leaves_the_collector_to_the_gui_thread_where_it_took_over(monkeypatch):
    monkeypatch.setattr(background, "_g_gui_collects", True)
    gc.disable()
    with background.long_lived():
        pass
    assert not gc.isenabled()  # the timer on the GUI thread collects, not the thread that allocates
    background.release_long_lived()


def test_the_gui_thread_collects_a_dead_cycle_and_no_other_thread_does(qt):
    import threading
    import weakref

    class _Cycle:
        def __init__(self) -> None:
            self.me = self

    assert background.is_collecting_on_gui_thread() and not gc.isenabled()
    seen = weakref.ref(_Cycle())
    thread = threading.Thread(target=lambda: [[] for _ in range(50000)])  # allocations enough to trigger a collection
    thread.start()
    thread.join()
    assert seen() is not None  # no collection ran meanwhile
    for _ in range(background.FULL_EVERY):
        background.collect_step()
    assert seen() is None


def test_keep_long_lived_pairs_with_release():
    background.keep_long_lived()
    assert gc.get_freeze_count() > 0
    background.release_long_lived()
    assert gc.get_freeze_count() == 0


def test_the_viewer_window_closing_unfreezes(qt, tmp_path):

    from annotoolbox.suite.settings import CSettings
    from annotoolbox.viewer.viewerwindow import CViewerWindow

    window = CViewerWindow(CSettings(workspace=str(tmp_path / "ws")), None)
    with background.long_lived():
        pass
    assert gc.get_freeze_count() > 0
    window.close()
    assert gc.get_freeze_count() == 0


def test_run_heavy_waits_for_memory_before_the_work(qt, monkeypatch):
    waits = []
    monkeypatch.setattr(background.jobguard, "wait_for_memory", lambda: waits.append(1) or 0.0)
    runner = background.CBackground()
    results = []
    assert runner.run_heavy("heavy", lambda: 7, results.append)
    runner.join()
    qt.processEvents()
    assert waits == [1]
    assert results == [7]
    assert not runner.is_running("heavy")

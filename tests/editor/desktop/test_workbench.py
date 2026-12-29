"""The Islands window's open and close of an island (``editor.desktop.workbench``): what the close lets go of, and
which opens leave the window's thread."""

from __future__ import annotations

import gc
import weakref
from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")

from tests.editor.editorfakes import desktop_window

from annotoolbox.editor.desktop import workbench
from annotoolbox.suite import background


@pytest.fixture(autouse=True)
def clean_collector():
    was_enabled = gc.isenabled()  # off where the GUI thread collects (a test with `qt` in this process)
    gc.unfreeze()
    yield
    gc.unfreeze()
    if was_enabled:
        gc.enable()
    else:
        gc.disable()


def test_every_open_of_an_island_reads_off_the_windows_thread(tmp_path):
    """Open from mod, from project, a blank island and the reopen after a build named no ``is_waiting``, which read
    the island on the window's thread and froze it."""
    _qt, main = desktop_window(tmp_path)
    runs: list[bool] = []
    main.m_background = SimpleNamespace(run=lambda work, callback, is_waiting=False: runs.append(is_waiting))
    opens = (
        lambda: main.open("built", "isle"),
        lambda: main.open_file("a.a7m"),
        lambda: main.open_project_island("isle"),
        lambda: main.open_blank("anno1800", "a.a7m"),
        lambda: main.open_blank117(64),
        lambda: main.open_blank2070(64),
    )
    for start in opens:
        main.m_loading = None
        start()
    assert runs == [False] * len(opens)


class SIsland:
    """An island's stand-in: it refers to itself, so only the cycle collector can free it."""

    def __init__(self) -> None:
        self.m_self = self


def test_a_closed_islands_cycles_are_collected_at_the_close_not_frozen_into_the_next_session():
    with background.long_lived():  # the first island is built: what it made is frozen
        island = SIsland()
    gone = weakref.ref(island)
    del island
    window = SimpleNamespace(
        m_doc=SimpleNamespace(close=lambda: None),
        m_progress=SimpleNamespace(end=lambda: None),
        m_dock_holders={},
        m_holders={},
        sync=lambda: None,
    )
    was_enabled = gc.isenabled()
    gc.disable()  # no automatic collection may free it instead of the close
    try:
        workbench.CMainWindow.release_island(window)
        with background.long_lived():  # the next island is built: its freeze must not take the first one's garbage
            pass
        assert gone() is None
    finally:
        if was_enabled:
            gc.enable()

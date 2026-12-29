"""The open island's background jobs (``editor.desktop.desktopeditor``): they stop when the island is closed, and a
window deleted under them is no error of theirs."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")

from tests.editor.editorfakes import desktop_window, open_fake_island


class DeadSignal:
    """The signal of a window that was deleted while a job still ran: Qt raises when it is emitted."""

    def emit(self, *_arguments) -> None:
        raise RuntimeError("Signal source has been deleted")


def _doc(tmp_path, done=None):
    """An island document whose background jobs are kept, not run; the jobs' list."""
    _qt, main = desktop_window(tmp_path)
    doc = open_fake_island(main)
    jobs: list = []
    doc.m_background = SimpleNamespace(done=done, run=lambda work, callback: jobs.append(work))
    return doc, jobs


def test_the_swatches_stop_when_the_island_is_closed(tmp_path):
    doc, jobs = _doc(tmp_path)
    made: list[str] = []

    def swatch_rgb(psd: str, side_px: int) -> bytes:
        made.append(psd)
        if len(made) == 2:
            doc.m_is_alive = False  # the island is closed while the job runs
        return bytes(side_px * side_px * 3)

    doc.m_editor = SimpleNamespace(swatch_rgb=swatch_rgb)
    doc._swatches([{"diffuse": f"t{k}.psd"} for k in range(30)])
    jobs[0]()
    assert made == ["t0.psd", "t1.psd"]


def test_a_batch_of_swatches_for_a_deleted_window_is_dropped_without_an_error(tmp_path):
    doc, jobs = _doc(tmp_path, DeadSignal())
    doc.m_editor = SimpleNamespace(swatch_rgb=lambda psd, side_px: bytes(side_px * side_px * 3))
    doc._swatches([{"diffuse": f"t{k}.psd"} for k in range(13)])  # one batch of 12 is handed over
    assert len(jobs[0]()) == 1  # the rest is returned, the dropped batch raised nothing


def test_the_side_data_of_a_closed_island_is_not_read_further(tmp_path):
    doc, jobs = _doc(tmp_path)

    def refuse():
        raise AssertionError("read for a closed island")

    doc.m_editor = SimpleNamespace(materials=lambda: [], vanilla_materials=refuse, library=refuse)
    doc.m_modes = {"tools": ("paint", "place")}
    doc._load_side_data()
    doc.m_is_alive = False
    own, vanilla, library, problems = jobs[0]()
    assert (own, vanilla, library, problems) == ([], [], {}, [])

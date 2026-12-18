"""``uiedit/doctimeline``: the tracks of any source's document as rows of keys, read only."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QApplication

from annotoolbox.uiedit import doctimeline
from annotoolbox.uiedit import timeline as timeline_module
from annotoolbox.uimodel.records import SKey, STrack


@pytest.fixture
def timeline():
    QApplication.instance() or QApplication([])
    widget = doctimeline.CDocTimeline()
    widget.resize(400, 200)
    return widget


def _tracks() -> tuple[STrack, ...]:
    return (
        STrack("n", "depth 3 alpha", (SKey(0.0, 0.0), SKey(2.0, 1.0, "EaseOut"))),
        STrack("n", "depth 3 position", (SKey(0.5, (1.0, 2.0)),)),
    )


def test_the_tracks_are_rows_with_a_label_and_a_key_each_and_the_ruler_spans_the_last_key(timeline):
    timeline.show_tracks(_tracks())
    canvas = timeline.m_canvas
    assert canvas.m_labels == ["depth 3 alpha", "depth 3 position"] and canvas.m_seconds == 2.0
    assert [len(row.keys) for row in canvas.m_tracks] == [2, 1]


def test_a_picked_key_says_its_track_time_value_and_curve(timeline):
    timeline.show_tracks(_tracks())
    canvas = timeline.m_canvas
    row, index = canvas.hit(QPointF(canvas.x_of(2.0), 1.5 * timeline_module.ROW_H))  # the first row, under the ruler
    assert (row, index) == (0, 1)
    canvas.picked.emit(row, index)
    assert timeline.m_line.text() == "depth 3 alpha: 2 s, 1.0, then EaseOut"


def test_no_tracks_says_so_and_a_picked_key_of_nothing_changes_nothing(timeline):
    timeline.show_tracks(())
    before = timeline.m_line.text()
    timeline.m_canvas.picked.emit(0, 0)
    assert timeline.m_canvas.m_tracks == [] and timeline.m_line.text() == before

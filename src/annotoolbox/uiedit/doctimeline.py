"""The tracks of any UI source's document as rows of keys (Qt): the key canvas of the sequence editor over the neutral
view, read only.

``CDocTimeline.show_tracks(tracks)`` shows what ``IUiDocument.tracks`` gives for the selected element (a track per
property, its keys in time); a key picked says its time, value and curve. The Phoenix animations keep their own editor
(``timeline``), which edits through the file's nodes. docs/ui/source-layers.md, package 7.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from ..infra.i18n import N_, tr
from ..uimodel.records import SKey, STrack
from .timeline import CKeyCanvas

TITLE = N_("ui.timeline")
MIN_SECONDS = 1.0  # a track of one moment still gets a visible ruler


@dataclass(frozen=True)
class _Key:
    """A key as the key canvas reads it."""

    time: float


@dataclass(frozen=True)
class _Row:
    keys: tuple[_Key, ...]


def key_text(track: STrack, key: SKey) -> str:
    """What a picked key says: its track, time, value and the curve to the next key."""
    ease = key.ease if isinstance(key.ease, str) else tr("ui.timeline_handles")
    return tr("ui.timeline_key", track=track.property_key, time=key.time_s, value=key.value, ease=ease)


class CDocTimeline(QWidget):
    """The key canvas and a line naming the picked key."""

    def __init__(self) -> None:
        super().__init__()
        self.m_canvas = CKeyCanvas()
        self.m_line = QLabel(tr("ui.timeline_none"))
        self.m_tracks: tuple[STrack, ...] = ()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.m_canvas, 1)
        layout.addWidget(self.m_line)
        self.m_canvas.picked.connect(self._picked)

    def show_tracks(self, tracks: tuple[STrack, ...]) -> None:
        """Show ``tracks``; none says so."""
        self.m_tracks = tuple(tracks)
        rows = [_Row(tuple(_Key(key.time_s) for key in track.keys)) for track in self.m_tracks]
        seconds = max((key.time_s for track in self.m_tracks for key in track.keys), default=MIN_SECONDS)
        self.m_canvas.set_tracks(rows, [track.property_key for track in self.m_tracks], max(seconds, MIN_SECONDS))
        self.m_line.setText(tr("ui.timeline_n", n=len(self.m_tracks)) if self.m_tracks else tr("ui.timeline_none"))

    def set_time(self, time_s: float) -> None:
        """The play head."""
        self.m_canvas.m_time = time_s
        self.m_canvas.update()

    def _picked(self, row: int, index: int) -> None:
        if 0 <= row < len(self.m_tracks) and 0 <= index < len(self.m_tracks[row].keys):
            self.m_line.setText(key_text(self.m_tracks[row], self.m_tracks[row].keys[index]))

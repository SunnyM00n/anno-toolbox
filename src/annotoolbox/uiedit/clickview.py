"""Two overlays of the UI editor's preview (Qt): the widgets the game's hit test reaches under the pointer, outlined
and numbered in the test's order; and the hidden or unreachable widgets as dim outlines that a click selects.

``CClickView(preview)`` holds both (``m_shows_clicks``, ``m_shows_hidden``); the preview hands it the pointer and
paints it. What is under the pointer is asked of the source's ``hits`` (the Phoenix source: the hit test of its play mode).
docs/apps/ui-editor.md, "Visibility and input".
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF

from ..uicore.matrices import apply, invert

REACHED = (60, 200, 120)  # the outline of a widget the hit test reaches [I]
DIM = (150, 150, 165)  # of a hidden or unreachable one [I]


@dataclass(frozen=True)
class SMarker:
    """A widget the preview outlines on demand: its path, its name, its box (matrix and size in its own units) and
    why it is not seen or reached."""

    path: tuple
    name: str
    matrix: tuple
    size: tuple[float, float]
    why: str


def _corners(matrix: tuple, size: tuple[float, float]) -> QPolygonF:
    width, height = size
    return QPolygonF([QPointF(*apply(matrix, x, y)) for x, y in ((0, 0), (width, 0), (width, height), (0, height))])


class CClickView:
    """The two overlays of one preview."""

    def __init__(self, view) -> None:
        self.m_view = view
        self.m_shows_clicks = False  # outline what the hit test reaches under the pointer
        self.m_shows_hidden = False  # outline the hidden and unreachable widgets
        self.m_markers: list[SMarker] = []
        self.m_point: tuple[float, float] | None = None  # the pointer, in the reference space

    def reached(self) -> list:
        """The records the game's hit test reaches under the pointer, the one it meets first (the last drawn) first."""
        frame = self.m_view.m_frame
        hits = self.m_view.m_source.hits
        if not self.m_shows_clicks or self.m_point is None or frame is None or hits is None:
            return []
        return list(reversed(hits(frame, *self.m_point, self.m_view.m_ctx)))

    def move(self, point: QPointF | None) -> None:
        """The pointer is at ``point`` of the reference space (None: it left the preview)."""
        self.m_point = (point.x(), point.y()) if point is not None else None
        if self.m_shows_clicks:
            self.m_view.update()

    def marker_at(self, point: QPointF) -> SMarker | None:
        """The dim outline under a point of the reference space, the last drawn first; None with the switch off."""
        for marker in reversed(self.m_markers if self.m_shows_hidden else []):
            x, y = apply(invert(marker.matrix), point.x(), point.y())
            if 0 <= x <= marker.size[0] and 0 <= y <= marker.size[1]:
                return marker
        return None

    def paint(self, painter: QPainter) -> None:
        """Both overlays, in the reference space the preview's painter is in."""
        painter.setBrush(Qt.BrushStyle.NoBrush)
        zoom = max(self.m_view.m_zoom, 1e-6)
        if self.m_shows_hidden:
            painter.setPen(QPen(QColor(*DIM), 0, Qt.PenStyle.DashLine))
            for marker in self.m_markers:
                shape = _corners(marker.matrix, marker.size)
                painter.drawPolygon(shape)
                self._label(painter, shape.at(0), f"{marker.name}: {marker.why}", DIM, zoom)
        for place, hit in enumerate(self.reached(), start=1):
            painter.setPen(QPen(QColor(*REACHED), 2.0 / zoom))
            shape = _corners(hit.matrix, hit.size)
            painter.drawPolygon(shape)
            self._label(painter, shape.at(0), f"{place} {getattr(hit.element, 'name', '')}", REACHED, zoom)

    def _label(self, painter: QPainter, at: QPointF, text: str, rgb: tuple, zoom: float) -> None:
        """A small text at a corner, in screen pixels whatever the zoom."""
        painter.save()
        painter.translate(at)
        painter.scale(1.0 / zoom, 1.0 / zoom)
        painter.setPen(QColor(*rgb))
        painter.drawText(QPointF(2.0, -3.0), text)
        painter.restore()

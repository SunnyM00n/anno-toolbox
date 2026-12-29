"""The badges of the UI editor's preview (Qt): a small mark at the corner of each widget that carries a component whose
value the preview does not simulate, with its name and what the preview keeps instead.

``marks_of(window, node_badges)`` finds them in the shown frame (``uiengine.constructor.node_badges`` names them and is
handed in: the editor's shell imports no engine); ``CBadgeView(preview)``
holds the marks and paints them in the preview's reference space. docs/apps/ui-editor.md, "Recipes".
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QColor, QPainter, QPen

from ..infra.i18n import tr
from ..uicore.matrices import apply

AMBER = (230, 170, 40)  # the mark's colour [I]
SIDE = 9.0  # the mark's side in screen pixels [I]


@dataclass(frozen=True)
class SMark:
    """A badge on the screen: the widget's name, the corner it sits at (reference space) and the text it carries."""

    name: str
    corner: tuple[float, float]
    text: str


def marks_of(window, node_badges: Callable[[dict], list]) -> list[SMark]:
    """The badges of the widgets of the open file that the frame places visibly, in the file's order; ``node_badges``
    names the badges of one widget."""
    frame, top = window.m_frame, window.m_top
    if frame is None or top is None:
        return []
    found = []
    for element in top.walk():
        box = frame.boxes.get(id(element.node))  # pattern: ok (the frame keys its boxes so; the tree outlives it)
        if box is None or not box.is_visible:
            continue
        for badge in node_badges(element.node):
            text = tr("ui.badge_not_simulated", name=badge.name, why=badge.why)
            found.append(SMark(element.name, apply(box.matrix, 0.0, 0.0), text))
    return found


class CBadgeView:
    """The badges of one preview."""

    def __init__(self, view) -> None:
        self.m_view = view
        self.m_marks: list[SMark] = []

    def set_marks(self, marks: list[SMark]) -> None:
        self.m_marks = marks

    def paint(self, painter: QPainter) -> None:
        """Every mark as an amber square at its widget's corner, the first of a widget with its text beside it."""
        zoom = max(self.m_view.m_zoom, 1e-6)
        seen: set[tuple[float, float]] = set()
        for mark in self.m_marks:
            painter.save()
            painter.translate(QPointF(*mark.corner))
            painter.scale(1.0 / zoom, 1.0 / zoom)
            painter.setPen(QPen(QColor(*AMBER).darker(150), 1.0))
            painter.setBrush(QColor(*AMBER))
            painter.drawRect(QRectF(0.0, 0.0, SIDE, SIDE))
            if mark.corner not in seen:
                painter.setPen(QColor(*AMBER))
                painter.drawText(QPointF(SIDE + 3.0, SIDE), mark.text)
            seen.add(mark.corner)
            painter.restore()

"""The Flow mode of the Bindings dock (Qt): events, states, animations, timers and flags as boxes, the bindings between
them as curves, left to right (``uiengine.flowgraph`` lays it out). Read only.

``CFlowView.show_flow(flow, empty)`` draws it. ``picked(binding index)`` is a click on a box or a curve's box that has a
binding; ``focus_asked(kind, value)`` is a menu choice to show what an event starts or the path to a flag.
docs/apps/ui-editor.md, "Flow of the bindings".
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QGraphicsPathItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsSimpleTextItem,
    QGraphicsView,
    QMenu,
)

from ..infra.i18n import N_, tr
from ..suite.look import theme
from ..uiengine import flowgraph
from ..uiengine.flowgraph import SFlow

NODE_W, NODE_H, GAP_X, GAP_Y = 210.0, 26.0, 90.0, 12.0
KEY_ROLE = 0
COLORS = {
    flowgraph.EVENT: (160, 120, 40),
    flowgraph.STATE: (110, 80, 150),
    flowgraph.ANIMATION: (60, 130, 130),
    flowgraph.TIMER: (140, 80, 90),
    flowgraph.FLAG: (70, 110, 160),
    flowgraph.VALUE: (90, 100, 110),
}  # fmt: skip
KIND_NAMES = {
    flowgraph.EVENT: N_("ui.flow_event"),
    flowgraph.STATE: N_("ui.flow_state"),
    flowgraph.ANIMATION: N_("ui.flow_animation"),
    flowgraph.TIMER: N_("ui.flow_timer"),
    flowgraph.FLAG: N_("ui.flow_flag"),
    flowgraph.VALUE: N_("ui.flow_value"),
}


class CFlowView(QGraphicsView):
    """The flow of one file's bindings."""

    picked = Signal(int)
    focus_asked = Signal(str, str)

    def __init__(self) -> None:
        super().__init__()
        self.setAccessibleName(tr("ui.a11y_flow"))
        self.setScene(QGraphicsScene(self))
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.m_flow = SFlow()

    def show_flow(self, flow: SFlow, empty: str) -> None:
        """Draw ``flow``; with no node, the line ``empty`` says why."""
        self.m_flow = flow
        scene = self.scene()
        scene.clear()
        self.setBackgroundBrush(QColor(theme.colors()["field"]))
        text = QColor(theme.colors()["text"])
        if not flow.nodes:
            scene.addSimpleText(empty).setBrush(QBrush(text))
            return
        rects = {}
        for node in flow.nodes:
            rects[node.key] = QRectF(node.column * (NODE_W + GAP_X), node.row * (NODE_H + GAP_Y), NODE_W, NODE_H)
        for edge in flow.edges:
            self._curve(rects[edge.source], rects[edge.target], edge.label)
        for node in flow.nodes:
            self._box(node, rects[node.key])
        if flow.left_out:
            more = scene.addSimpleText(tr("ui.flow_left_out", n=flow.left_out))
            more.setBrush(QBrush(text))
            more.setPos(0, scene.itemsBoundingRect().bottom() + GAP_Y)
        scene.setSceneRect(scene.itemsBoundingRect().adjusted(-10, -10, 10, 10))

    def _box(self, node, rect: QRectF) -> None:
        rgb = COLORS[node.kind]
        item = QGraphicsRectItem(rect)
        item.setBrush(QBrush(QColor(*rgb)))
        item.setPen(QPen(QColor(*rgb).lighter(140), 1))
        item.setToolTip(f"{tr(KIND_NAMES[node.kind])}: {node.label}")
        item.setData(KEY_ROLE, node.key)
        label = QGraphicsSimpleTextItem(node.label, item)
        label.setBrush(QBrush(QColor(240, 240, 240)))
        font = QFont()
        font.setPointSizeF(8.5)
        label.setFont(font)
        label.setPos(rect.x() + 6, rect.y() + (rect.height() - label.boundingRect().height()) / 2)
        self.scene().addItem(item)

    def _curve(self, start: QRectF, end: QRectF, label: str) -> None:
        a, b = QPointF(start.right(), start.center().y()), QPointF(end.left(), end.center().y())
        path = QPainterPath(a)
        dx = (b.x() - a.x()) / 2
        path.cubicTo(QPointF(a.x() + dx, a.y()), QPointF(b.x() - dx, b.y()), b)
        item = QGraphicsPathItem(path)
        item.setPen(QPen(QColor(theme.colors()["dim"]), 1.2))
        item.setZValue(-1)
        item.setToolTip(label)
        self.scene().addItem(item)

    def _node_at(self, position):
        item = self.itemAt(position)
        key = item.data(KEY_ROLE) if item is not None else None
        if key is None and item is not None and item.parentItem() is not None:
            key = item.parentItem().data(KEY_ROLE)
        return next((node for node in self.m_flow.nodes if node.key == key), None)

    def binding_of(self, key: str) -> int:
        """The binding of the first edge at a node, -1 where it has none (an animation's own edge is none)."""
        return next(
            (edge.binding for edge in self.m_flow.edges if key in (edge.source, edge.target) and edge.binding >= 0), -1
        )

    def mousePressEvent(self, event) -> None:
        node = self._node_at(event.position().toPoint())
        if node is not None and event.button() == Qt.MouseButton.LeftButton and self.binding_of(node.key) >= 0:
            self.picked.emit(self.binding_of(node.key))
        super().mousePressEvent(event)

    def contextMenuEvent(self, event) -> None:
        node = self._node_at(event.pos())
        if node is None:
            return
        menu = QMenu(self)
        if node.kind != flowgraph.ANIMATION:
            index = node.key.removeprefix("e")
            menu.addAction(tr("ui.flow_show_starts"), lambda: self.focus_asked.emit(flowgraph.STARTS, index))
        if node.kind == flowgraph.FLAG:
            menu.addAction(tr("ui.flow_show_path"), lambda: self.focus_asked.emit(flowgraph.VISIBLE, node.instance))
        menu.addAction(tr("ui.flow_show_all"), lambda: self.focus_asked.emit(flowgraph.ALL, ""))
        menu.exec(event.globalPos())

"""The design view's pointer in the preview (Qt): hover, click, cycle, enter and leave over what the layout left, the
selection's outline with its size handle, and the drag that moves or sizes an element of the open file.

``CPicker(view)`` belongs to ``preview.CPreview``, which hands it the pointer while Play mode is off and emits what
it decides (``selected``, ``moved``, ``sized``). It reads ``designpick`` and never lays out. docs/ui-editor.md,
"Selecting in the preview".
"""

from __future__ import annotations

from time import perf_counter

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFontMetricsF, QImage, QPainter, QPen
from PySide6.QtWidgets import QMenu

from ..infra.i18n import tr
from ..uiengine import designpick
from ..uiengine.designpick import Path, SArea, SSelection
from ..uiengine.layout import apply, invert
from . import canvas, phoenixdraw

# [I] The editor's own colours and sizes: no game draws a selection, so there is no value of a game to take.
SELECTED, HOVER, LEVEL = (255, 170, 40), (120, 200, 255), (150, 150, 165)
TAG_BACK = (20, 24, 30, 215)
GHOST_OPACITY = 0.6  # of a dragged tile's picture under the pointer
ARROWS = {Qt.Key.Key_Left: (-1.0, 0.0), Qt.Key.Key_Right: (1.0, 0.0), Qt.Key.Key_Up: (0.0, -1.0),
          Qt.Key.Key_Down: (0.0, 1.0)}  # fmt: skip
STEP, BIG_STEP = 1.0, 10.0  # units an arrow key moves the selection by, and with Shift [I]
HANDLE_PX = 7.0
SAME_SPOT_PX = 3.0  # a second click this near the first one cycles to the element below


class CPicker:
    """What is selected and hovered in one preview, and the pointer's gestures on it."""

    def __init__(self, view) -> None:
        self.m_view = view
        self.m_areas = designpick.EMPTY
        self.m_selection = SSelection()
        self.m_hover: Path | None = None
        self.m_hit_ms = 0.0  # what the last hit test under the pointer cost
        self._m_drag: tuple[str, QPointF] | None = None
        self._m_delta = QPointF()
        self._m_last: QPointF | None = None  # where the last click was, in the widget
        self._m_again: list[Path] | None = None  # the stack of a second click on one spot: it cycles on release
        self.m_drop: tuple[QPointF, QImage | None, Path | None] | None = (
            None  # a Gallery drag: where, its picture, its group
        )

    def set_areas(self, areas: designpick.SAreas) -> None:
        """Take the areas of a new frame; the selection's path stays, the hover goes where its element went."""
        self.m_areas = areas
        if self.m_hover not in areas.by_path:
            self.m_hover = None

    def select(self, selection: SSelection) -> None:
        self.m_selection, self._m_drag, self._m_again = selection, None, None

    def area(self) -> SArea | None:
        """The selected element's area in the shown frame, None where it shows none."""
        return self.m_areas.by_path.get(self.m_selection.path) if self.m_selection.path is not None else None

    def stack(self, point: QPointF) -> list[Path]:
        """The paths under a point of the reference space, the topmost first; an empty list's outlined template
        (drawn over the picture) stands for the element that places it."""
        began = perf_counter()
        found = designpick.under(self.m_areas, point.x(), point.y())
        ghost = self.m_view.ghost_at(point)
        owner = None if ghost is None else next((a.path for a in self.m_areas.order if a.box_key == ghost.owner), None)
        if owner is not None:
            found = [owner, *(path for path in found if path != owner)]
        self.m_hit_ms = (perf_counter() - began) * 1000.0
        return found

    def _choose(self, selection: SSelection) -> None:
        if selection != self.m_selection:
            self.m_selection = selection
            self.m_view.selected.emit(selection)
        self.m_view.update()

    # the pointer

    def press(self, position: QPointF, modifiers) -> None:
        """The left button went down: the handle is taken, else the element under the pointer is selected (Ctrl: the
        deepest one) and, where it is one of the open file's, a drag of it begins."""
        point = self.m_view.to_ref(position)
        if self._on_handle(position):
            self._m_drag, self._m_delta = ("size", point), QPointF()
            return
        stack = self.stack(point)
        is_same = self._m_last is not None and (position - self._m_last).manhattanLength() <= SAME_SPOT_PX
        self._m_last, self._m_again = QPointF(position), None
        if modifiers & Qt.KeyboardModifier.ControlModifier:
            chosen = designpick.deepest(stack, self.m_selection)
        elif is_same and self.m_selection.path in designpick.candidates(stack, self.m_selection.level):
            chosen, self._m_again = self.m_selection, stack  # a drag still moves it; a release in place cycles
        else:
            chosen = designpick.click(stack, self.m_selection)
        self._choose(chosen)
        area = self.area()
        if area is not None and area.parent is not None and chosen.path in stack:
            self._m_drag, self._m_delta = ("move", point), QPointF()

    def drag_to(self, position: QPointF) -> bool:
        """The pointer moved with the button down: whether a drag took it."""
        if self._m_drag is None:
            return False
        self._m_delta = self.m_view.to_ref(position) - self._m_drag[1]
        self.m_view.update()
        return True

    def release(self) -> None:
        """The button came up: a drag becomes ``moved`` or ``sized``; a second click in place selects what is below."""
        drag, self._m_drag = self._m_drag, None
        again, self._m_again = self._m_again, None
        area, delta = self.area(), self._m_delta
        self._m_delta = QPointF()
        if abs(delta.x()) + abs(delta.y()) <= 0.5 or drag is None or area is None or area.parent is None:
            if again is not None:
                self._choose(designpick.below(again, self.m_selection))
            self.m_view.update()
            return
        if drag[0] == "size":
            self.m_view.sized.emit(area.path, *_factors(area, delta))
        else:  # the move in the parent's units
            parent_inverse = invert(area.parent)
            x0, y0 = apply(parent_inverse, 0.0, 0.0)
            x1, y1 = apply(parent_inverse, delta.x(), delta.y())
            self.m_view.moved.emit(area.path, x1 - x0, y1 - y0)

    def double_click(self, position: QPointF, modifiers=Qt.KeyboardModifier.NoModifier) -> None:
        """Enter the widget file the container under the pointer places, and select what lies under the pointer in
        it (the first press of the double click selected the container; where none came, this does). On a label,
        which places no file, its text is edited; with Ctrl the deepest element is the one meant."""
        stack = self.stack(self.m_view.to_ref(position))
        is_under = self.m_selection.path in designpick.candidates(stack, self.m_selection.level)
        chosen = self.m_selection if is_under else designpick.click(stack, self.m_selection)
        if modifiers & Qt.KeyboardModifier.ControlModifier:  # the deepest element: a text seen in a scene, at once
            chosen = designpick.deepest(stack, self.m_selection)
        entered = designpick.enter(self.m_areas, chosen)
        if entered != chosen:
            entered = designpick.click(stack, entered)
        self._m_drag = self._m_again = None
        self._choose(entered)
        if entered == chosen:
            self._edit_label()  # a label places no file: its text is edited

    def _edit_label(self) -> bool:
        """Ask for the selected label's text to be edited in place; whether a label is selected."""
        area = self.area()
        if area is None or area.kind != "label":
            return False
        self.m_view.edit_text.emit(area.path)
        return True

    def cycle(self, position: QPointF) -> None:
        """Alt and a click: the next element below the selected one."""
        self._choose(designpick.below(self.stack(self.m_view.to_ref(position)), self.m_selection))

    def hover(self, position: QPointF, modifiers) -> None:
        """Note what a click here would select: it is outlined with its name."""
        is_deep = bool(modifiers & Qt.KeyboardModifier.ControlModifier)
        pick = designpick.deepest if is_deep else designpick.click
        path = pick(self.stack(self.m_view.to_ref(position)), self.m_selection).path
        if path != self.m_hover:
            self.m_hover = path
            self.m_view.update()

    def leave(self) -> None:
        if self.m_hover is not None:
            self.m_hover = None
            self.m_view.update()

    def drag_over(self, position: QPointF | None, picture: QImage | None = None) -> None:
        """Something of the Gallery is dragged over the preview at ``position`` (None: it left or was dropped): its
        picture follows the pointer and what it would land in is outlined."""
        if position is None:
            self.m_drop = None
        else:
            stack = self.stack(self.m_view.to_ref(position))
            target = designpick.drop_target(self.m_areas, stack, self.m_selection.level)
            self.m_drop = (QPointF(position), picture, target)
        self.m_view.update()

    def _paint_drop(self, painter: QPainter, lines, drop: tuple) -> None:
        """The outline of what a drop lands in (a group, the entered file's container, or the whole open file) and
        the dragged picture under the pointer, half seen through."""
        position, picture, target = drop
        holder = self.m_areas.by_path.get(target or self.m_selection.level)
        if holder is not None:
            lines.outline(holder.matrix, holder.size, HOVER, 2.5)
        elif self.m_view.m_frame is not None:
            lines.outline((1.0, 0.0, 0.0, 1.0, 0.0, 0.0), self.m_view.m_frame.size, HOVER, 2.5)
        if picture is not None:
            painter.save()
            painter.resetTransform()
            painter.setOpacity(GHOST_OPACITY)
            painter.drawImage(position - QPointF(picture.width() / 2, picture.height() / 2), picture)
            painter.restore()

    def key(self, event) -> bool:
        """Esc leaves a level (at the top: no selection), Enter enters the selected container or edits the selected
        label's text, as F2 does; whether it was taken."""
        if event.key() == Qt.Key.Key_Escape:
            chosen = designpick.leave(self.m_selection)
        elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            chosen = designpick.enter(self.m_areas, self.m_selection)
        elif event.key() == Qt.Key.Key_F2:
            if not self._edit_label() and self.m_selection.path is not None:
                self.m_view.rename_asked.emit()  # no label: its name, in the Outline
            return self.m_selection.path is not None
        elif event.key() in ARROWS and self.m_selection.path is not None:
            step = BIG_STEP if event.modifiers() & Qt.KeyboardModifier.ShiftModifier else STEP
            self.m_view.nudged.emit(ARROWS[event.key()][0] * step, ARROWS[event.key()][1] * step)
            return True
        else:
            return False
        is_taken = chosen != self.m_selection
        self._choose(chosen)
        return is_taken or (event.key() != Qt.Key.Key_Escape and self._edit_label())

    def menu_entries(self, position: QPointF) -> list[tuple[str, SSelection]]:
        """Everything under the pointer for the "Select" menu, the topmost first: its name indented by its depth,
        and the selection it stands for."""
        out = []
        for path in self.stack(self.m_view.to_ref(position)):
            area = self.m_areas.by_path[path]
            out.append((f"{'    ' * (len(path) - 1)}{area.name} ({area.kind})", SSelection(path[:-1], path)))
        return out

    def context_menu(self, position: QPointF, at) -> None:
        """The right button's menu at the screen point ``at``: Select lists what lies under the pointer."""
        entries = self.menu_entries(position)
        if not entries:
            return
        menu = QMenu(self.m_view)
        select = menu.addMenu(tr("ui.select_under_pointer"))
        actions = {select.addAction(text): selection for text, selection in entries}
        chosen = actions.get(menu.exec(at))
        if chosen is not None:
            self._choose(chosen)

    # the handle and the drawing

    def _on_handle(self, position: QPointF) -> bool:
        area = self.area()
        if area is None or area.parent is None:
            return False
        x, y = apply(area.matrix, *area.size)
        reach = HANDLE_PX / self.m_view.m_zoom
        point = self.m_view.to_ref(position)
        return abs(point.x() - x) <= reach and abs(point.y() - y) <= reach

    def paint(self, painter: QPainter) -> None:
        """The entered level's box, the hovered element with its name, the selection with its handle; in the
        reference space the preview has set on ``painter``."""
        lines = canvas.CPainterCanvas(painter, phoenixdraw.DRAWING)
        if self.m_drop is not None:
            self._paint_drop(painter, lines, self.m_drop)
        level = self.m_areas.by_path.get(self.m_selection.level) if self.m_selection.level else None
        if level is not None:
            lines.outline(level.matrix, level.size, LEVEL, 1.0)
        hovered = self.m_areas.by_path.get(self.m_hover) if self.m_hover is not None else None
        if hovered is not None and self._m_drag is None and hovered.path != self.m_selection.path:
            lines.outline(hovered.matrix, hovered.size, HOVER, 1.5)
            self._tag(painter, hovered)
        area = self.area()
        if area is None:
            return
        matrix, size = area.matrix, area.size
        if self._m_drag is not None and self._m_drag[0] == "move":
            matrix = (*matrix[:4], matrix[4] + self._m_delta.x(), matrix[5] + self._m_delta.y())
        elif self._m_drag is not None:
            factor_x, factor_y = _factors(area, self._m_delta)
            size = (size[0] * factor_x, size[1] * factor_y)
        lines.outline(matrix, size, SELECTED, 2.0)
        if area.parent is None:  # an element of a placed file: its values are edited, it is not dragged
            return
        x, y = apply(matrix, *size)
        painter.setPen(QPen(QColor(*SELECTED)))
        painter.setBrush(QColor(*SELECTED))
        side = HANDLE_PX / self.m_view.m_zoom
        painter.drawRect(QRectF(x - side / 2, y - side / 2, side, side))

    def _tag(self, painter: QPainter, area: SArea) -> None:
        """The hovered element's name above its box, in the widget's own pixels."""
        view = self.m_view
        x, y = apply(area.matrix, 0.0, 0.0)
        painter.save()
        painter.resetTransform()
        metrics = QFontMetricsF(painter.font())
        at = view.m_offset + QPointF(x, y) * view.m_zoom
        box = QRectF(at.x(), max(0.0, at.y() - metrics.height() - 2), metrics.horizontalAdvance(area.name) + 8,
                     metrics.height() + 2)  # fmt: skip
        painter.fillRect(box, QColor(*TAG_BACK))
        painter.setPen(QPen(QColor(*HOVER)))
        painter.drawText(box, Qt.AlignmentFlag.AlignCenter, area.name)
        painter.restore()


def _factors(area: SArea, delta: QPointF) -> tuple[float, float]:
    """What a drag of the handle by ``delta`` multiplies the element's scale by, per axis."""
    x, y = apply(area.matrix, *area.size)
    local_x, local_y = apply(area.inverse, x + delta.x(), y + delta.y())
    width, height = area.size
    return (max(0.01, local_x / width) if width else 1.0, max(0.01, local_y / height) if height else 1.0)

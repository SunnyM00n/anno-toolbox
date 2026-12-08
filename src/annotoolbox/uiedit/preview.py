"""The preview of the UI editor (Qt): the placed frame drawn by the chosen backend, zoom and pan, the selected
element's outline with a size handle, a click selects, a drag moves, the handle sizes.

``CPreview`` is the widget; it shows ``layout.Frame`` as a picture the GPU or the reference backend makes off the
window's thread (``previewdraw``), Qt's painter drawing it until then, and reports what the user did as signals in
the reference space (the window turns them into edits). docs/ui-editor.md, "The preview".
"""

from __future__ import annotations

from dataclasses import replace
from time import monotonic
from typing import TYPE_CHECKING

import shiboken6
from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen
from PySide6.QtWidgets import QWidget

from ..infra.i18n import tr
from ..suite import theme
from ..suite.background import CBackground
from ..uiengine import backdrop, effects
from ..uiengine.layout import SBox, SFrame, apply, invert
from . import canvas, linearcanvas, phoenixdraw, pickers, previewdraw, regiondraw, worldscene
from .previewdraw import EBackend

if TYPE_CHECKING:
    from .playmode import CPlayController

SELECTED, HOVER, HANDLE = (255, 170, 40), (120, 200, 255), 7.0
GHOST = (190, 140, 255)  # an empty list's outline: shown in the design view only, the game draws nothing there
CHECKER = (38, 38, 44)


class CPreview(QWidget):
    """``selected(node id)``: a click; ``moved(node id, dx, dy)``: a drag in the parent's units; ``sized(node id,
    fx, fy)``: the handle dragged, as factors of the element's scale."""

    selected = Signal(object)  # node ids are Python ids: 64 bits, beyond a Qt int
    moved = Signal(object, float, float)
    sized = Signal(object, float, float)
    dropped = Signal(str, str, float, float)  # a palette entry (what, which) dropped at a point of the reference space
    drawn_by = Signal(str)  # the backend that drew the shown picture changed (``EBackend`` value)

    def __init__(self) -> None:
        super().__init__()
        self.setAcceptDrops(True)
        self.m_frame: SFrame | None = None
        self.m_backdrop = backdrop.CBackdrop()  # the blur and darken scenes a scene asks for
        self.m_under: list = []  # the backdrop's draw items (``uiengine.backdrop``), drawn before the frame's own
        self.m_design_tip = None  # ``tipcard.CTipView``: the tip of the selected element, set by the window
        self.m_on_select = None  # called after the selection changed (the window's design view tip)
        self.m_pictures = None
        self.m_world: worldscene.CScene | None = None  # View > the 3D scene behind the UI; None draws the checker
        self._m_world_image = None
        self.m_backend = EBackend.PAINTER  # View > Drawing (the window sets the kept choice)
        self.m_used: EBackend | None = None  # the backend that drew the shown picture
        self._m_serials = [0, 0]  # the frame's and the 3D scene's: a picture is made for both
        self._m_drawn: tuple[tuple, QImage] | None = None  # (what it was made for, the picture)
        self._m_whole: tuple[tuple, QImage] | None = None  # the last picture of a whole frame: under a part's
        self._m_wanted: tuple | None = None  # the newest picture asked for
        self._m_failed: tuple | None = None  # a picture the backend could not make: not asked for again
        self._m_is_drawing = False  # one picture is made at a time, the newest asked for next
        self._m_drawer = CBackground(self)
        self._m_kept = linearcanvas.CKept()  # the reference backend's pictures, kept between pictures of one game
        self.m_zoom, self.m_offset, self.m_is_fit = 0.5, QPointF(20, 20), True
        self.m_current: int | None = None
        self.m_should_show_outlines = True
        self.m_overlay: list[
            tuple[tuple[float, float, float, float], tuple[int, int, int]]
        ] = []  # boxes of a comparison
        self._m_drag: tuple[str, QPointF] | None = None
        self._m_pan: QPointF | None = None
        self._m_delta = QPointF()
        self.m_play: CPlayController | None = None  # Play mode: it takes the pointer and the keys while it is on
        self.m_should_play_effects = True  # View > Play the effects over time; off shows time zero
        self.m_effect_seconds = 0.0  # what the moving effects (a scroll, a blink) are drawn at
        self._m_is_moving = False
        self._m_began = monotonic()
        self._m_clock = QTimer(self)
        self._m_clock.setInterval(round(effects.STEP_SECONDS * 1000))
        self._m_clock.timeout.connect(self._tick)
        self.setMouseTracking(True)
        self.setMinimumSize(320, 200)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    # what is shown

    def show_frame(self, frame: SFrame | None, pictures, ctx=None, under: list | None = None) -> None:
        """Show ``frame`` with ``under``, the backdrop items its layout job made (drawn before the frame's own). Only
        where there is none (None) and a ``ctx`` is given is the backdrop asked for here, on the caller's thread."""
        if pictures is not self.m_pictures and pictures is not None:  # another game: its pictures may share keys
            self._m_kept = linearcanvas.CKept()
            previewdraw.forget_pictures()
        self.m_frame, self.m_pictures = frame, pictures
        self.m_under = list(under) if under is not None else list(self.m_backdrop.items(ctx, frame))
        self._m_serials[0] += 1
        self._m_is_moving = frame is not None and canvas.moves(self._with_backdrop(frame), phoenixdraw.DRAWING.effects)
        self._set_clock()
        if self.m_is_fit:
            self.fit_view()
        self.update()
        if (player := self._player()) is not None:
            player.frame_shown()  # Play mode: the events the frame holds act

    def _with_backdrop(self, frame: SFrame) -> SFrame:
        """``frame`` as it is drawn: the backdrop's items first (the frame's boxes and hits stay the scene's)."""
        return replace(frame, items=[*self.m_under, *frame.items]) if self.m_under else frame

    def set_world(self, scene: worldscene.CScene | None) -> None:
        """Show ``scene`` behind the UI (the effects that read the 3D scene then draw from it), or none."""
        self.m_world = scene
        self._m_world_image = worldscene.to_qimage(scene) if scene is not None else None
        self._m_serials[1] += 1
        self.update()

    def set_backend(self, backend: EBackend) -> None:
        """Draw with ``backend`` from now on (View > Drawing)."""
        self.m_backend = backend
        self.update()

    def set_play_effects(self, is_playing: bool) -> None:
        """Run the moving effects over time, or freeze them at time zero."""
        self.m_should_play_effects = is_playing
        self._set_clock()
        self.update()

    def _set_clock(self) -> None:
        """The clock runs only while the file has a moving effect and playing is on (a still file costs nothing)."""
        run = self.m_should_play_effects and self._m_is_moving
        if run and not self._m_clock.isActive():
            self._m_began = monotonic() - self.m_effect_seconds
            self._m_clock.start()
        elif not run:
            self._m_clock.stop()
            self.m_effect_seconds = 0.0

    def _tick(self) -> None:
        if self.isVisible():
            self.m_effect_seconds = monotonic() - self._m_began
            self.update()

    def select(self, node_id: int | None) -> None:
        self.m_current = node_id
        if self.m_on_select is not None:
            self.m_on_select()
        self.update()

    def fit_view(self) -> None:
        if self.m_frame is None:
            return
        frame_width, frame_height = self.m_frame.size
        self.m_zoom = max(
            0.05, min((self.width() - 40) / max(frame_width, 1), (self.height() - 40) / max(frame_height, 1))
        )
        self.m_offset = QPointF(
            (self.width() - frame_width * self.m_zoom) / 2, (self.height() - frame_height * self.m_zoom) / 2
        )
        self.update()

    def to_ref(self, point: QPointF) -> QPointF:
        return QPointF((point.x() - self.m_offset.x()) / self.m_zoom, (point.y() - self.m_offset.y()) / self.m_zoom)

    # drawing

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(theme.canvas()["bg"]))
        if self.m_frame is None:
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, tr("ui.open_scene_widget_file_left"))
            painter.end()
            return
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.translate(self.m_offset)
        painter.scale(self.m_zoom, self.m_zoom)
        frame_width, frame_height = self.m_frame.size
        if self._m_world_image is not None:
            painter.drawImage(QRectF(0, 0, frame_width, frame_height), self._m_world_image)
        else:
            painter.fillRect(QRectF(0, 0, frame_width, frame_height), QColor(*CHECKER))
        self._draw_frame(painter, self._with_backdrop(self.m_frame))
        self._draw_ghosts(painter)
        for (x0, y0, x1, y1), rgb in self.m_overlay:
            painter.setPen(QPen(QColor(*rgb), 0, Qt.PenStyle.DashLine))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(QRectF(x0, y0, x1 - x0, y1 - y0))
        box = self.m_frame.boxes.get(self.m_current) if self.m_current is not None else None
        if box is not None:
            matrix = box.matrix
            if self._m_drag is not None and self._m_drag[0] == "move":
                matrix = (*matrix[:4], matrix[4] + self._m_delta.x(), matrix[5] + self._m_delta.y())
            painter_canvas = canvas.CPainterCanvas(painter, phoenixdraw.DRAWING)
            painter_canvas.outline(matrix, self._shown_size(box), SELECTED, 2.0)
            x, y = apply(matrix, *self._shown_size(box))
            painter.setPen(QPen(QColor(*SELECTED)))
            painter.setBrush(QColor(*SELECTED))
            handle_radius = HANDLE / self.m_zoom
            painter.drawRect(QRectF(x - handle_radius / 2, y - handle_radius / 2, handle_radius, handle_radius))
        painter.setPen(QPen(QColor(90, 90, 100), 0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(QRectF(0, 0, frame_width, frame_height))
        if self.m_play is not None:
            self.m_play.paint(painter)  # the keyboard's widget and the info tip
        if self.m_design_tip is not None and not self._playing():
            painter.resetTransform()
            self.m_design_tip.paint(painter, self)  # View > Show the info tip of the selected element
        painter.end()

    def ghosts(self) -> list:
        """What the design view outlines (``SFrame.ghosts``): empty lists and loaders set at run time; none in Play
        mode."""
        return self.m_frame.ghosts if self.m_frame is not None and not self._playing() else []

    def _draw_ghosts(self, painter: QPainter) -> None:
        """Each empty list's rectangle dotted and its item template dashed, a loader set at run time dashed; each
        with its name and why nothing is there."""
        for ghost in self.ghosts():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            for matrix, size, style in (
                (ghost.list_matrix, ghost.list_size, Qt.PenStyle.DotLine),
                (ghost.matrix, ghost.size, Qt.PenStyle.DashLine),
            )[1 if ghost.is_set_at_run_time else 0 :]:
                painter.setPen(QPen(QColor(*GHOST), 0, style))
                corners = [apply(matrix, x, y) for x, y in ((0, 0), (size[0], 0), (size[0], size[1]), (0, size[1]))]
                painter.drawPolygon([QPointF(x, y) for x, y in corners])
            x, y = apply(ghost.matrix, 0.0, 0.0)
            painter.save()
            painter.resetTransform()
            painter.setPen(QPen(QColor(*GHOST)))
            at = self.m_offset + QPointF(x, y) * self.m_zoom
            painter.drawText(at + QPointF(2, -3), f"{ghost.name}: {self.ghost_text(ghost)}")
            painter.restore()

    def ghost_text(self, ghost) -> str:
        """Why an outlined place is empty."""
        return tr("ui.set_at_run_time") if ghost.is_set_at_run_time else tr("ui.template_not_shown_by_game")

    def _draw_frame(self, painter: QPainter, frame: SFrame) -> None:
        """The frame as the chosen backend's picture; Qt's painter draws it while no picture of this frame is made
        yet (a picture of another size or time stands in until the new one comes)."""
        frame_width, frame_height = frame.size
        zoom = self.m_zoom * self.devicePixelRatioF()
        if self.m_backend is not EBackend.PAINTER:
            key = self._picture_key(frame)
            drawn = self._m_drawn
            self._ask(key)
            if drawn is not None and drawn[0][:2] == key[:2]:
                region = drawn[0][5]
                if region is None:
                    painter.drawImage(QRectF(0, 0, frame_width, frame_height), drawn[1])
                    return
                whole = self._m_whole
                if whole is not None and whole[0] == key[:2]:  # the cheap picture round the sharp part
                    painter.drawImage(QRectF(0, 0, frame_width, frame_height), whole[1])
                else:
                    canvas.draw(frame, canvas.CPainterCanvas(painter, phoenixdraw.DRAWING), self.m_pictures, phoenixdraw.DRAWING, self.m_effect_seconds,
                                self.m_world, zoom)  # fmt: skip
                left, top, right, bottom = region
                painter.drawImage(QRectF(left, top, right - left, bottom - top), drawn[1])
                return
        canvas.draw(
            frame,
            canvas.CPainterCanvas(painter, phoenixdraw.DRAWING),
            self.m_pictures,
            phoenixdraw.DRAWING,
            self.m_effect_seconds,
            self.m_world,
            zoom,
        )

    def _picture_key(self, frame: SFrame) -> tuple:
        """What a picture is made for: the frame, the 3D scene, its size in pixels, the effects' step, the backend and,
        zoomed past a whole picture's size, the part of the frame (``regiondraw``; None: the whole frame)."""
        zoom = self.m_zoom * self.devicePixelRatioF()
        step = round(self.m_effect_seconds / effects.STEP_SECONDS) if self._m_is_moving else 0
        part = self._part(frame, zoom)
        size_px, region = (previewdraw.picture_size(frame.size, zoom), None) if part is None else (part[1], part[0])
        return (*self._m_serials, size_px, step, self.m_backend, region)

    def _part(self, frame: SFrame, zoom: float) -> tuple | None:
        """The part to draw sharp and its size, None for the whole frame: a part drawn that still covers the view is
        kept while the zoom is the same; with a 3D scene behind, the whole frame (its effects read whole places)."""
        if self.m_world is not None or not regiondraw.is_capped(frame.size, zoom):
            return None
        corner, far = self.to_ref(QPointF(0, 0)), self.to_ref(QPointF(self.width(), self.height()))
        view = (corner.x(), corner.y(), far.x(), far.y())
        part = regiondraw.region_for(frame.size, view, zoom)
        held = self._m_drawn[0] if self._m_drawn is not None else None
        if part is None or held is None or held[5] is None or held[:2] != tuple(self._m_serials):
            return part
        same_zoom = abs(held[2][0] / (held[5][2] - held[5][0]) - part[1][0] / (part[0][2] - part[0][0])) < 0.01
        return (held[5], held[2]) if same_zoom and regiondraw.covers(held[5], frame.size, view) else part

    def _ask(self, key: tuple) -> None:
        """Make the picture of ``key`` unless it is shown or asked for; one is made at a time."""
        if key in (self._m_wanted, self._m_failed) or (self._m_drawn is not None and self._m_drawn[0] == key):
            return
        self._m_wanted = key
        if not self._m_is_drawing:
            self._start(key)

    def _start(self, key: tuple) -> None:
        if self.m_frame is None:  # the file was closed meanwhile: nothing to make
            self._m_wanted = None
            return
        self._m_is_drawing = True
        whole = self._with_backdrop(self.m_frame)
        frame = whole if key[5] is None else regiondraw.region_frame(whole, key[5])
        request = previewdraw.SDrawRequest(
            frame,
            self.m_pictures,
            key[2],
            phoenixdraw.DRAWING,
            self.m_effect_seconds,
            self.m_world,
            CHECKER,
            self._m_kept,
        )
        backend = self.m_backend
        self._m_drawer.run(lambda: previewdraw.draw(request, backend), lambda result: self._drawn(key, result))

    def _drawn(self, key: tuple, result) -> None:
        """A picture came back: keep it when it is still of the shown frame, then make the newest one asked for."""
        if not shiboken6.isValid(self):
            return
        self._m_is_drawing = False
        if isinstance(result, Exception):  # the painter goes on drawing this picture; the status bar says why
            self._m_failed = key
            self.drawn_by.emit(f"{EBackend.PAINTER.value}: {type(result).__name__}: {result}")
        elif key[:2] == tuple(self._m_serials):
            image, used = result
            self._m_drawn = (key, image)
            if key[5] is None:
                self._m_whole = (key[:2], image)
            if used is not self.m_used:
                self.m_used = used
                self.drawn_by.emit(used.value)
        wanted = self._m_wanted
        if wanted is not None and wanted != key and wanted[:2] == tuple(self._m_serials):
            self._start(wanted)
        else:
            self._m_wanted = None
        self.update()

    def _playing(self) -> bool:
        return self._player() is not None

    def _player(self) -> CPlayController | None:
        """Play mode's controller while it is on, else None."""
        return self.m_play if self.m_play is not None and self.m_play.m_active else None

    def _shown_size(self, box: SBox) -> tuple[float, float]:
        width, height = box.size
        if self._m_drag is not None and self._m_drag[0] == "size":
            factor_x, factor_y = self._factors(box)
            return width * factor_x, height * factor_y
        return width, height

    # input

    def ghost_at(self, point: QPointF):
        """The outline under a point of the reference space, None if none; one as large as the whole frame takes no
        click, so that what is drawn stays selectable."""
        frame_size = self.m_frame.size if self.m_frame is not None else (0.0, 0.0)
        for ghost in reversed(self.ghosts()):
            x, y = apply(invert(ghost.matrix), point.x(), point.y())
            is_whole = ghost.size[0] >= frame_size[0] and ghost.size[1] >= frame_size[1]
            if (
                not is_whole
                and ghost.size[0] > 0
                and ghost.size[1] > 0
                and 0 <= x <= ghost.size[0]
                and 0 <= y <= ghost.size[1]
            ):
                return ghost
        return None

    def pick(self, point: QPointF) -> int | None:
        """The element under a point of the reference space: an empty list's outlined template (drawn over the
        picture), else the last drawn (children over parents)."""
        if self.m_frame is None:
            return None
        if (ghost := self.ghost_at(point)) is not None and ghost.owner in self.m_frame.boxes:
            return ghost.owner
        for node_id, box in reversed(list(self.m_frame.boxes.items())):
            if not box.is_visible or box.is_mask or box.size[0] <= 0 or box.size[1] <= 0:  # masks take no input
                continue
            x, y = apply(invert(box.matrix), point.x(), point.y())
            if 0 <= x <= box.size[0] and 0 <= y <= box.size[1]:
                return node_id
        return None

    def _on_handle(self, position: QPointF) -> bool:
        box = self.m_frame.boxes.get(self.m_current) if self.m_frame and self.m_current is not None else None
        if box is None:
            return False
        x, y = apply(box.matrix, *box.size)
        handle_radius = HANDLE / self.m_zoom
        reference_point = self.to_ref(position)
        return abs(reference_point.x() - x) <= handle_radius and abs(reference_point.y() - y) <= handle_radius

    def _factors(self, box: SBox) -> tuple[float, float]:
        inverse = invert(box.matrix)
        x, y = apply(box.matrix, *box.size)
        local_x, local_y = apply(inverse, x + self._m_delta.x(), y + self._m_delta.y())
        return max(0.01, local_x / box.size[0]) if box.size[0] else 1.0, max(0.01, local_y / box.size[1]) if box.size[
            1
        ] else 1.0

    def mousePressEvent(self, event) -> None:
        position = event.position()
        if event.button() == Qt.MouseButton.MiddleButton or event.modifiers() & Qt.KeyboardModifier.AltModifier:
            self._m_pan = position
            return
        if event.button() == Qt.MouseButton.RightButton and (player := self._player()) is not None:
            player.context_menu(self.to_ref(position))  # Play mode: the widget's context menu
            return
        if event.button() != Qt.MouseButton.LeftButton:
            return
        if (player := self._player()) is not None:  # Play mode: a press of the widget, no selection and no edit
            player.mouse("press", self.to_ref(position), position)
            return
        if self._on_handle(position):
            self._m_drag, self._m_delta = ("size", self.to_ref(position)), QPointF()
            return
        hit = self.pick(self.to_ref(position))
        if hit is not None and hit != self.m_current:
            self.m_current = hit
            self.selected.emit(hit)
        if hit is not None:
            self._m_drag, self._m_delta = ("move", self.to_ref(position)), QPointF()
        self.update()

    def mouseMoveEvent(self, event) -> None:
        position = event.position()
        if self._m_pan is not None:
            self.m_offset += position - self._m_pan
            self._m_pan, self.m_is_fit = position, False
            self.update()
            return
        if (player := self._player()) is not None:
            player.mouse("move", self.to_ref(position), position)
            return
        if self._m_drag is None:
            ghost = self.ghost_at(self.to_ref(position))
            self.setToolTip(self.ghost_text(ghost) if ghost is not None else "")
        if self._m_drag is not None:
            self._m_delta = self.to_ref(position) - self._m_drag[1]
            self.update()

    def mouseReleaseEvent(self, event) -> None:
        if self._m_pan is not None:
            self._m_pan = None
            return
        if (player := self._player()) is not None:
            if event.button() == Qt.MouseButton.LeftButton:
                player.mouse("release", self.to_ref(event.position()), event.position())
            elif event.button() == Qt.MouseButton.RightButton:
                player.context_release()
            return
        drag, self._m_drag = self._m_drag, None
        if drag is None or self.m_current is None or self.m_frame is None:
            return
        box = self.m_frame.boxes.get(self.m_current)
        moved = abs(self._m_delta.x()) + abs(self._m_delta.y()) > 0.5
        if box is None or not moved:
            self.update()
            return
        if drag[0] == "size":
            factor_x, factor_y = self._factors(box)
            self.sized.emit(self.m_current, factor_x, factor_y)
        else:  # the world move in the parent's units
            parent_inverse = invert(box.parent)
            x0, y0 = apply(parent_inverse, 0.0, 0.0)
            x1, y1 = apply(parent_inverse, self._m_delta.x(), self._m_delta.y())
            self.moved.emit(self.m_current, x1 - x0, y1 - y0)
        self._m_delta = QPointF()

    def dragEnterEvent(self, event) -> None:
        if pickers.read_mime(event.mimeData()) is not None and not self._playing():  # Play mode edits nothing
            event.acceptProposedAction()

    def dragMoveEvent(self, event) -> None:
        if pickers.read_mime(event.mimeData()) is not None:
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:
        found = pickers.read_mime(event.mimeData())
        if found is not None:
            point = self.to_ref(event.position())
            self.dropped.emit(found[0], found[1], point.x(), point.y())
            event.acceptProposedAction()

    def wheelEvent(self, event) -> None:
        player = self._player()
        if (
            player is not None and not event.modifiers() & Qt.KeyboardModifier.ControlModifier
        ):  # Ctrl zooms in Play mode
            player.wheel(self.to_ref(event.position()), -1 if event.angleDelta().y() > 0 else 1)
            return
        before = self.to_ref(event.position())
        self.m_zoom = max(0.05, min(8.0, self.m_zoom * (1.15 if event.angleDelta().y() > 0 else 1 / 1.15)))
        after = self.to_ref(event.position())
        self.m_offset += QPointF((after.x() - before.x()) * self.m_zoom, (after.y() - before.y()) * self.m_zoom)
        self.m_is_fit = False
        self.update()

    def resizeEvent(self, event) -> None:
        if self.m_is_fit:
            self.fit_view()
        super().resizeEvent(event)

    def leaveEvent(self, event) -> None:
        if (player := self._player()) is not None:
            player.leave()
        super().leaveEvent(event)

    def keyPressEvent(self, event) -> None:
        player = self._player()
        if player is not None and player.key(event):  # Enter or Space presses the focused widget
            return
        super().keyPressEvent(event)

    def focusNextPrevChild(self, forward: bool) -> bool:
        if (player := self._player()) is not None:  # Tab walks the scene's widgets by the focus rules
            player.route_key("Tab" if forward else "Shift+Tab")
            return True
        return super().focusNextPrevChild(forward)

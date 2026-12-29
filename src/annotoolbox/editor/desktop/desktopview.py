"""The PC application's 3D view: ``desktoprender`` in a Qt ``QOpenGLWidget`` (``CIslandView3D``; on QRhi
``desktoprhiview``), and the tools' input. A click selects, places or selects a river point; in Select a left drag
draws a box that selects the objects inside (the camera stays still). The middle button (or Alt + left) orbits, Shift +
middle pans, the right button pans where it does not paint, the wheel zooms, the arrow keys pan. Objects are moved,
turned (or tilted) and scaled with a gizmo through the edit session (``editsession``), so it can be undone. Draws on
demand (``docs/apps/island-editor-view.md``, "GPU load").
"""

from __future__ import annotations

import math
from functools import partial

import numpy as np
from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtOpenGLWidgets import QOpenGLWidget
from PySide6.QtWidgets import QMenu, QRubberBand

from ...infra.i18n import tr
from ...islandkit.editsession import CEditSession, SEntry, group_key, label_of, type_of
from ...islandkit.view import viewmath
from ...islandkit.widgets.islandview import CIslandViewBase
from ..modes import BRUSHES, TOOL_LETTERS, TOOLS
from .desktopbrush import CBrushTools
from .desktopgizmo import CGizmo, CGizmoControls
from .desktopgrids import active_overlay, surf_overlay
from .desktopgroup import CGroupTools
from .desktopoverlays import COverlayDraw
from .desktopplace import CPlaceTool

TOOL_KEYS = {getattr(Qt.Key, f"Key_{letter}"): tool for tool, letter in TOOL_LETTERS.items()}  # S H P L T B A O G U
PAN_KEYS = {Qt.Key.Key_Left: (40, 0), Qt.Key.Key_Right: (-40, 0), Qt.Key.Key_Up: (0, 40), Qt.Key.Key_Down: (0, -40)}
CLICK = 4  # pixels a press may move and still be a click


class CIslandControls(CIslandViewBase, CGizmoControls, COverlayDraw):
    """The island view with the tools' input, on either device (the widget classes below and in
    ``desktoprhiview``): the base view (``islandview``) with the tools, the gizmo, the brushes, the selection and the
    place tool on top."""

    def _setup(self) -> None:
        super()._setup()
        self.m_tool = "select"
        self.m_allowed = set(TOOLS)  # the island's mode may leave tools out (desktopeditor.modes)
        self.m_brush = {"mode": "raise", "radius": 6, "strength": 0.5, "plant": True, "spacing": 2.0}
        self.m_brushes = CBrushTools(self)
        self.m_paint_material: int | None = None
        self.m_gizmo = CGizmo()
        self.m_selected: SEntry | None = None
        self.m_water_sel: dict | None = None
        self.m_pick: dict | None = None  # the library's pick, for Place
        self.m_place_yaw = 0.0
        self.m_checks: dict = {}
        self.m_cursor_hit = None
        self.m_group = CGroupTools(self)  # several selected, snapping, copy and paste, layers
        self.m_placer = CPlaceTool(self)  # a building on its grid, its footprint and the rules live (desktopplace)
        self._m_press: QPoint | None = None
        self._m_band: QRubberBand | None = None  # the box drawn in Select
        self._m_drag = None
        self._m_hot = None
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)

    # loading
    def load(self, session: CEditSession, editor=None) -> None:
        self.m_tool, self.m_allowed = "select", set(TOOLS)
        self.m_selected = self.m_water_sel = self.m_pick = self.m_cursor_hit = self._m_drag = self._m_hot = (
            self._m_press
        ) = None
        self.m_paint_material, self.m_place_yaw, self.m_checks, self.m_gizmo = None, 0.0, {}, CGizmo()
        self.m_placer.reset()
        super().load(session, editor)
        self.m_group.attach(session)

    def unload(self) -> None:
        """Back to the empty view (the sky), the island's resources freed."""
        self.m_selected = self.m_water_sel = self.m_pick = self.m_cursor_hit = None
        self.m_checks, self._m_drag, self._m_hot, self._m_press = {}, None, None, None
        self.m_group.detach()
        self.m_placer.reset()
        self.m_placer.m_panel = None  # the closed island's list (and through it the island) is let go
        super().unload()

    def apply_hidden(self) -> None:
        super().apply_hidden()
        if self.m_session is not None and self.m_selected is not None and self.m_selected.is_hidden:
            self.select(None)

    # tools
    def set_tool(self, name: str) -> None:
        if name not in TOOLS or name not in self.m_allowed:
            return
        self.m_tool = name
        if name != "select":
            self.select(None)
        if name != "water":
            self.m_water_sel = None
        self.m_gizmo.m_axes_only = None
        self.toolChanged.emit(name)
        if name in ("place", "spray") and not self.m_pick:
            self.status.emit(tr("islands.pick_model_library"))
        self.update()

    def set_pick(self, pick: dict | None) -> None:
        self.m_pick = pick
        self.m_placer.picked(pick)
        if self.m_renderer is not None:
            self.m_renderer.set_ghost(None)
        if pick:
            self.set_tool("place")

    def select(self, entry: SEntry | None) -> None:
        self.m_selected = entry if (entry is None or entry.is_alive) else None
        self.m_group.sync(self.m_selected)
        self.selectionChanged.emit(self.m_selected)
        self.update()

    def select_water(self, handle: dict | None) -> None:
        self.m_water_sel = handle
        self.m_gizmo.m_mode = "translate"
        self.m_gizmo.m_axes_only = (1,) if handle and "lake" in handle else None
        self.waterChanged.emit(handle)
        self.update()

    # overlays: brush ring, gizmo, water network, checks, selection box, place ghost
    def overlays(self) -> list:
        out = []
        session = self.m_session
        if self.m_tool in BRUSHES and self.m_cursor_hit is not None:
            ring = viewmath.brush_ring(session, self.m_cursor_hit, self.m_brush["radius"], self._rgba("brush"))
            out.append(("lines", ring))
        if self.m_selected is not None and self.m_selected.shown and self.m_tool == "select":
            out += self._selection_box(self.m_selected) + self._footprint_under(self.m_selected)
            for other in self.m_group.others():
                out += self._selection_box(other) + self._footprint_under(other)
        if self.m_tool == "water" and session.m_water_net:
            out += self._water_overlay()
        if self.m_tool == "blocker" and session.m_path.m_blocked is not None:
            out.append(("points", self._blocker_points()))
        if self.m_tool == "active":
            out += active_overlay(self)
        if self.m_tool == "surf":
            out += surf_overlay(self)
        gizmo_handles = self._gizmo_handles()
        if gizmo_handles:
            active = self._rgba("select")
            lines, points = (
                self.m_gizmo.lines(gizmo_handles, self._m_hot, active),
                self.m_gizmo.points(gizmo_handles, self._m_hot, active),
            )
            out.append(("lines", np.asarray(lines, "f4").reshape(-1, 7)))
            out.append(("points", np.asarray(points, "f4").reshape(-1, 7)))
        out += self._check_overlays() + self.m_placer.overlay()
        return out

    def _band(self) -> QRubberBand:
        if self._m_band is None:
            self._m_band = QRubberBand(QRubberBand.Shape.Rectangle, self)
        return self._m_band

    # input
    def mousePressEvent(self, event) -> None:
        if self.m_session is None:
            return
        cursor = event.position().toPoint()
        self._m_press = cursor
        button = event.button()
        if button == Qt.MouseButton.LeftButton:
            handle = self._hit_handle(cursor)
            if handle is not None:
                self._start_gizmo(handle, cursor)
                return
            is_alt = bool(event.modifiers() & Qt.KeyboardModifier.AltModifier)
            self._m_drag = ("box" if self.m_tool == "select" and not is_alt else "orbit", cursor)
        elif button == Qt.MouseButton.MiddleButton:
            is_shift = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
            self._m_drag = ("pan" if is_shift else "orbit", cursor)
        elif button == Qt.MouseButton.RightButton:
            if self.m_tool in BRUSHES and not self.m_session.m_readonly:
                hit = self.ground_at(cursor)
                if hit is not None:
                    self._start_brush(hit)
                    return
            self._m_drag = ("pan", cursor)

    def mouseMoveEvent(self, event) -> None:
        if self.m_session is None:
            return
        cursor = event.position().toPoint()
        self._m_hover = cursor
        drag = self._m_drag
        if drag is None:
            if self.m_tool in BRUSHES or self.m_tool == "place":
                self.m_cursor_hit = self.ground_at(cursor)
                if self.m_tool == "place" and self.m_renderer is not None:
                    self._ghost()
                self.update()
            elif self._gizmo_target() is not None:
                hot = self._hit_handle(cursor)
                if (hot is None) != (self._m_hot is None) or (
                    hot and self._m_hot and hot["axis"] != self._m_hot["axis"]
                ):
                    self._m_hot = hot
                    self.update()
            return
        if drag[0] in ("orbit", "pan"):
            delta = cursor - drag[1]
            self._m_drag = (drag[0], cursor)
            (self.m_camera.turn if drag[0] == "orbit" else self.m_camera.pan)(delta.x(), delta.y())
        elif drag[0] == "box":
            if (cursor - drag[1]).manhattanLength() > CLICK:
                self._band().setGeometry(QRect(drag[1], cursor).normalized())
                self._band().show()
        elif drag[0] == "brush":
            hit = self.ground_at(cursor)
            self.m_cursor_hit = hit
            if hit is not None:
                self._brush_to(hit)
        elif drag[0] == "gizmo":
            self._drag_gizmo(cursor)
        self.update()

    def mouseReleaseEvent(self, event) -> None:
        if self.m_session is None:
            return
        cursor = event.position().toPoint()
        click = self._m_press is not None and (cursor - self._m_press).manhattanLength() <= CLICK
        drag, self._m_drag = self._m_drag, None
        if drag is not None and drag[0] == "box":
            self._band().hide()
            if not click:
                should_add = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
                self.m_group.select_in_rect(QRect(drag[1], cursor).normalized(), should_add)
                self.update()
                return
        if drag is not None and drag[0] == "brush":
            self._end_brush()
            return
        if drag is not None and drag[0] == "gizmo":
            self._end_gizmo(drag)
            return
        if not click:
            return
        if event.button() == Qt.MouseButton.LeftButton:
            if self.m_tool == "place":
                self.m_placer.place(self.ground_at(cursor))
            elif self.m_tool == "water":
                self._pick_water(cursor)
            elif self.m_tool == "select":
                self.m_group.click(self.pick_entry(cursor), bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier))
        elif event.button() == Qt.MouseButton.RightButton and self.m_tool == "select":
            self.hide_menu(event.globalPosition().toPoint(), self.pick_entry(cursor))
        self.update()

    def leaveEvent(self, event) -> None:
        self._m_hover = self._m_hover_done = None
        self.m_coord_label.hide()
        super().leaveEvent(event)

    def wheelEvent(self, event) -> None:
        if self.m_session is None:
            return
        steps = event.angleDelta().y() / 120
        hit = self.ground_at(event.position().toPoint()) if steps > 0 else None
        self.m_camera.zoom(steps, hit)
        self.update()

    def keyPressEvent(self, event) -> None:
        if self.m_session is None:
            return super().keyPressEvent(event)
        ctrl = bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)
        if ctrl and event.key() == Qt.Key.Key_D:
            self.duplicate_selection()
        elif ctrl or (action := self._key_table().get(event.key())) is None:
            return super().keyPressEvent(event)  # the window's actions: save, undo, redo
        else:
            action()
        self.selectionChanged.emit(self.m_selected)
        self.update()

    def _key_table(self) -> dict:
        """Key -> what it does in the view now (a key the table lacks is the window's)."""
        keys = Qt.Key
        table = {keys.Key_Delete: self.delete_selection, keys.Key_Backspace: self.delete_selection}
        table |= {k: partial(self.m_camera.pan, *step) for k, step in PAN_KEYS.items()}
        table |= {k: partial(self.set_tool, tool) for k, tool in TOOL_KEYS.items()}
        table |= {keys.Key_Escape: self._deselect, keys.Key_W: partial(self._gizmo_key, "translate")}
        table |= {keys.Key_E: self._turn_key, keys.Key_R: partial(self._gizmo_key, "scale")}
        if self.m_camera_mode == "fly":
            table |= {
                keys.Key_PageUp: partial(self.m_camera.lift, 1),
                keys.Key_PageDown: partial(self.m_camera.lift, -1),
            }
        if self.m_tool == "place":
            table |= {
                keys.Key_BracketLeft: partial(self.m_placer.turn, -1),
                keys.Key_BracketRight: partial(self.m_placer.turn, 1),
            }
        if self.m_selected is not None:
            table[keys.Key_F] = partial(self.focus_on, [self.m_selected])
        return table

    def _deselect(self) -> None:
        self.select(None)
        self.select_water(None)

    def _gizmo_key(self, mode: str) -> None:
        self.m_gizmo.m_mode = mode

    def _turn_key(self) -> None:
        """E: the turn handle, and again the tilt handle (about the model's own axes)."""
        if self.m_gizmo.m_mode == "rotate":
            self.m_gizmo.m_can_tilt = not self.m_gizmo.m_can_tilt
        self.m_gizmo.m_mode = "rotate"
        self.status.emit(
            tr("islands.rotate_tilt_about_models_own") if self.m_gizmo.m_can_tilt else tr("islands.rotate_turn")
        )

    def river_selected(self) -> bool:
        return self.m_tool == "water" and bool(self.m_water_sel) and "river" in self.m_water_sel

    def delete_selection(self) -> None:
        """Del: the selected river point (water tool) or object."""
        if self.river_selected():
            if self.m_session.delete_river_point(self.m_water_sel["river"], self.m_water_sel["point"]):
                self.select_water(None)
        elif self.m_group.delete() or self.m_selected is not None:
            if self.m_selected is not None and self.m_selected.is_alive and self.m_selected.is_visible:
                self.m_session.delete(self.m_selected)
            self.select(None)

    def duplicate_selection(self) -> None:
        """Ctrl+D: a point after the selected river point (water tool), or a copy of the selected object."""
        if self.river_selected():
            i = self.m_session.insert_river_point(self.m_water_sel["river"], self.m_water_sel["point"])
            self.select_water({"river": self.m_water_sel["river"], "point": i})
        elif self.m_selected is not None and not self.m_group.duplicate():
            copy = self.m_session.duplicate(self.m_selected)
            if copy is not None:
                self.select(copy)

    def _pick_water(self, cursor) -> None:
        best, best_distance_px = None, 14.0  # the nearest handle on screen within 14 px
        for handle, point in self.water_handles():
            x, y, z = self.project(point)
            distance_px = math.hypot(x - cursor.x(), y - cursor.y())
            if z < 1 and distance_px < best_distance_px:
                best, best_distance_px = handle, distance_px
        self.select_water(best)

    def hide_menu(self, global_position, entry: SEntry | None) -> None:
        menu, hidden = QMenu(self), self.m_hidden
        if entry is not None:
            menu.addAction(tr("islands.hide_object"), lambda: (hidden.m_entries.add(entry), self.apply_hidden()))
            group, type_name = group_key(entry.base), type_of(entry.base)
            label = label_of(entry.base)
            if group in hidden.m_groups:
                menu.addAction(
                    tr("islands.show_all_name", name=label),
                    lambda: (hidden.m_groups.discard(group), self.apply_hidden()),
                )
            else:
                menu.addAction(
                    tr("islands.hide_all_name", name=label), lambda: (hidden.m_groups.add(group), self.apply_hidden())
                )
            if type_name in hidden.m_types:
                menu.addAction(
                    tr("islands.show_category_name", name=type_name),
                    lambda: (hidden.m_types.discard(type_name), self.apply_hidden()),
                )
            else:
                menu.addAction(
                    tr("islands.hide_category_name", name=type_name),
                    lambda: (hidden.m_types.add(type_name), self.apply_hidden()),
                )
        if hidden.count():
            menu.addAction(
                tr("islands.show_everything_hidden", n=hidden.count()), lambda: (hidden.clear(), self.apply_hidden())
            )
        if not menu.isEmpty():
            menu.exec(global_position)
        menu.deleteLater()  # a child of the view: kept, each menu would hold a closed island's entries

    # brushes
    def _start_brush(self, hit) -> None:
        if self.m_brushes.start(hit):
            self._m_drag = ("brush",)
            self.m_cursor_hit = hit

    def _brush_to(self, hit) -> None:
        self.m_brushes.to(hit)

    def _end_brush(self) -> None:
        self.m_brushes.end()

    def _ghost(self) -> None:
        self.m_placer.ghost()


def fly_to(view, entries: list) -> None:
    """A click in a list of objects: the Select tool, the first of ``entries`` selected and the camera on all of them."""
    if view.m_tool != "select":
        view.set_tool("select")
    view.select(entries[0])
    view.focus_on(entries)


def collect_dropped(ctx) -> None:
    """A moderngl context keeps the GPU objects nothing holds any more for ``free_dropped``. Left as it comes it
    frees nothing: every closed island's buffers and maps, and each replaced batch's, stayed on the GPU for as long
    as the window lived. (QRhi's objects free themselves.)"""
    ctx.gc_mode = "context_gc"


def free_dropped(ctx) -> int:
    """Free what ``ctx`` (current) collected since the last call; how many GPU objects. moderngl's own ``gc()``
    stops at an object that was also released by hand."""
    freed = 0
    while ctx.objects:
        release = getattr(ctx.objects.popleft(), "release", None)
        if release is not None:
            release()
            freed += 1
    return freed


class CIslandView3D(CIslandControls, QOpenGLWidget):
    """The view on moderngl (OpenGL)."""

    status, selectionChanged, toolChanged, waterChanged = Signal(str), Signal(object), Signal(str), Signal(object)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._setup()

    def initializeGL(self) -> None:
        import moderngl

        self.m_ctx = moderngl.create_context()
        collect_dropped(self.m_ctx)

    def paintGL(self) -> None:
        free_dropped(self.m_ctx)  # what was let go of since the last frame
        pixel_ratio = self.devicePixelRatioF()
        width_px, height_px = max(1, int(self.width() * pixel_ratio)), max(1, int(self.height() * pixel_ratio))
        self._frame(self.m_ctx, self.m_ctx.detect_framebuffer(self.defaultFramebufferObject()), width_px, height_px)

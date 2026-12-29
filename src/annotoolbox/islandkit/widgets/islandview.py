"""The island in 3D without the tools: ``CIslandViewBase``, the part of the island view every view of an island has
(the Islands app's editing view, the picture behind the UI editor's preview). It holds the session and its editor, the
renderer of ``desktoprender``, the orbit or fly camera, the coordinates (``to_view``, ``ray``, ``project``), the frame
and its pacing (a rest after a slow frame, the idle rate) and the frame rate and cursor corner. ``desktopview`` adds
the tools' input on top. Draws on demand (``docs/apps/island-editor-view.md``, "GPU load").

A mixin of a Qt widget: the widget class supplies the ``status`` signal and the device (``desktopview.CIslandView3D``
on OpenGL, ``islandrhiview`` and ``desktoprhiview`` on QRhi).
"""

from __future__ import annotations

import math
import time
from collections import deque
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from PySide6.QtCore import QEvent, QPoint, Qt, QTimer
from PySide6.QtWidgets import QLabel, QWidget

from ...infra import gpuinfo
from ...infra.i18n import number, tr
from ...islands.editmodel import SChange
from ...render import picking
from ...render.camera import COrbitCamera, ground_hit
from ...render.viewcolors import palette
from ..editsession import CEditSession, SEntry
from ..hidden import CHidden
from ..view import flycamera, viewmath
from ..view.desktoprender import CLOCK_STEP_S, CRenderer, SViewOptions

IDLE_MS = 66  # 15 frames a second for flowing water, effects and models arriving
IDLE_AFTER_S = 3.0  # with no input this long the moving water alone redraws at the slower rate [O]
IDLE_REST_MS = 200  # ... 5 frames a second (the window thread is free for the panels); the first input ends it [O]
IDLE_CLOCK_STEP_S = IDLE_REST_MS / 1000 + 0.05  # the animation clock's step limit at the idle rate [I]
SLOW_FRAME_S = 0.1  # a paint this long without input is followed by a rest as long (``_resting``) [I]
INPUT_HOLD_S = 0.5  # ... unless there was input this lately: the person's own moves draw at once [I]
INPUT_EVENTS = frozenset({
    QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease, QEvent.Type.MouseMove, QEvent.Type.Wheel,
    QEvent.Type.KeyPress, QEvent.Type.KeyRelease, QEvent.Type.TabletPress, QEvent.Type.TouchBegin,
})  # fmt: skip


if TYPE_CHECKING:
    _Host = QWidget  # what the widget classes this mixes into are, for the type checker
else:
    _Host = object


class CIslandViewBase(_Host):
    """The island in 3D, on either device (the widget classes in ``desktopview``, ``islandrhiview`` and
    ``desktoprhiview``). One view lives as long as its window (a second 3D widget added to a shown window makes Qt
    recreate that window): ``load`` hands it an island's edit session and editor, ``unload`` takes it away again.
    The corners show the frame rate and the cursor's tile."""

    GPU_PICK = True  # a click picks from an id picture the device reads back; else by the objects' spheres
    if TYPE_CHECKING:
        status: Any  # the widget class's signal

        def makeCurrent(self) -> None: ...
        def doneCurrent(self) -> None: ...

    def _island(self) -> CEditSession:
        """The open island's session; a view with none open has nothing to ask it."""
        if self.m_session is None:
            raise RuntimeError("no island is open in the view")
        return self.m_session

    def _setup(self) -> None:
        self.m_ctx = None
        self.m_session: CEditSession | None = None
        self.m_editor = None
        self.m_renderer: CRenderer | None = None
        self.m_camera = COrbitCamera((0, 0, 0), 300)
        self.m_camera_mode = "orbit"  # or "fly": kept from island to island
        self.m_scheme = "dark"  # the window's theme (set_scheme): the view's own colours follow it
        self.m_opts = SViewOptions(scheme=self.m_scheme)
        self.m_hidden = CHidden()
        self.m_fov_deg, self.m_speed = 45.0, 1.0  # the status bar's FOV (degrees) and Speed, kept from island to island
        view = cast(QWidget, self)  # the view widget this mixes into
        self.m_fps_label = QLabel(tr("islands.fps_n", n=0), view)
        self.m_coord_label = QLabel("", view)
        self.m_hint_label = QLabel(tr("islands.open_island_pick_one_islands"), view)
        for label in (self.m_fps_label, self.m_coord_label, self.m_hint_label):
            label.setObjectName("hud")
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.m_coord_label.hide()
        self._m_frame_times: deque[float] = deque(maxlen=30)
        self._m_last_paint = 0.0
        self._m_input_at = self._m_drawn_at = time.monotonic()  # the last input, the last redraw the timer asked for
        self._m_has_painted = False
        self._m_paint_end, self._m_paint_s = 0.0, 0.0  # when the last paint ended and what it took (``_resting``)
        self._m_hover: QPoint | None = None
        self._m_hover_done: QPoint | None = None
        self._m_timer = QTimer(view)
        self._m_timer.setInterval(IDLE_MS)
        self._m_timer.timeout.connect(self._tick)
        self._m_timer.start()
        self._m_hud_timer = QTimer(view)
        self._m_hud_timer.setInterval(500)
        self._m_hud_timer.timeout.connect(self._hud)
        self._m_hud_timer.start()

    # loading
    def load(self, session: CEditSession, editor=None) -> None:
        self._release_renderer()
        self.m_session, self.m_editor = session, editor
        self.m_opts, self.m_hidden = SViewOptions(scheme=self.m_scheme), CHidden()
        size_tiles = session.m_size_tiles
        self.m_camera = COrbitCamera(
            (size_tiles / 2, max(0.0, float(np.median(session.m_heights))), size_tiles / 2), size_tiles * 1.1
        )
        self.m_camera = flycamera.switch(self.m_camera, self.m_camera_mode)
        self.set_fov(self.m_fov_deg)
        self.set_speed(self.m_speed)
        game = bool(session.m_island.get("game")) or session.m_anno2070_editing
        if game:  # 117's rules are for 117's islands, built or vanilla
            self.m_opts.game_terrain = self.m_opts.native = False
        elif getattr(self, "m_backend", "gl") == "d3d12":  # a 117 island opens in the game's look (island-117-view.md
            # "Speed", part 7): its shaders over its near terrain
            self.m_opts.native = self.m_opts.game_terrain = True
        self.m_hint_label.hide()
        self.update()

    def unload(self) -> None:
        """Back to the empty view (the sky), the island's resources freed."""
        self._release_renderer()
        self.m_session = self.m_editor = None
        self._m_hover = None
        self.m_coord_label.hide()
        self.m_hint_label.show()
        self._place_hud()
        self.update()

    def _release_renderer(self) -> None:
        if self.m_renderer is None:
            return
        self.makeCurrent()  # its GL objects are freed in this widget's context
        try:
            self.m_renderer.release()
        finally:
            self.m_renderer = None
            self.doneCurrent()

    def set_camera_mode(self, mode: str) -> None:
        """Orbit about a pivot or fly freely (``flycamera``); the camera stays where it looks."""
        self.m_camera_mode = mode
        self.m_camera = flycamera.switch(self.m_camera, mode)
        self.m_camera.m_fov_rad, self.m_camera.m_speed = math.radians(self.m_fov_deg), self.m_speed
        self.update()

    def set_fov(self, degrees: float) -> None:
        self.m_fov_deg = float(degrees)
        self.m_camera.m_fov_rad = math.radians(self.m_fov_deg)
        self.update()

    def set_scheme(self, scheme: str) -> None:
        """The window's theme changed: the sky, fog and overlays are drawn in its colours from the next frame."""
        self.m_scheme = self.m_opts.scheme = scheme
        self.update()

    def _rgba(self, key: str, alpha: float = 1.0) -> tuple:
        return (*palette(self.m_scheme)[key], alpha)

    def set_speed(self, speed: float) -> None:
        self.m_speed = float(speed)
        self.m_camera.m_speed = self.m_speed

    def closeEvent(self, event) -> None:
        self._release_renderer()
        super().closeEvent(event)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._place_hud()

    def _place_hud(self) -> None:
        hint = self.m_hint_label  # wraps on a narrow view (a small window, a high scale) instead of being cut off
        hint.setWordWrap(True)
        hint.setFixedWidth(min(hint.fontMetrics().horizontalAdvance(hint.text()) + 16, max(80, self.width() - 32)))
        for label in (self.m_fps_label, self.m_coord_label, hint):
            label.adjustSize()
        self.m_fps_label.move(8, 8)
        self.m_coord_label.move(8, self.height() - self.m_coord_label.height() - 8)
        self.m_hint_label.move(
            (self.width() - self.m_hint_label.width()) // 2, (self.height() - self.m_hint_label.height()) // 2
        )

    def _hud(self) -> None:
        if failed := getattr(self, "m_failed", ""):  # a frame that raised draws nothing: say why, not a blank view
            self.m_fps_label.setText(tr("islands.view_cannot_draw", error=failed))  # also after a single frame
            self.m_fps_label.adjustSize()
            return
        if self._m_has_painted and self._m_frame_times:
            fps = f"{len(self._m_frame_times) / max(1e-6, sum(self._m_frame_times)):.0f}"
            memory = gpuinfo.video_memory()  # the card's own and the system memory it maps for this process
            used = (memory.local + memory.shared) / 2**30 if memory is not None else 0.0
            text = (
                tr("islands.fps_gb_graphics_memory", n=fps, gb=number(used, 1)) if used else tr("islands.fps_n", n=fps)
            )
            self.m_fps_label.setText(text + self.pacing_note())
            self.m_fps_label.adjustSize()
            self._m_has_painted = False

    def pacing_note(self) -> str:
        """What the frame rate label adds about what limits the frames (the view in a window of its own says)."""
        return ""

    def event(self, event) -> bool:  # Qt's name: any input ends the view's rest
        kind = event.type()
        if kind in INPUT_EVENTS:
            self._m_input_at = time.monotonic()
        if kind != QEvent.Type.Paint:
            return super().event(event)
        start = time.monotonic()
        handled = super().event(event)
        self._frame_took(start)
        return handled

    def _frame_took(self, start: float) -> None:
        """A paint (a frame) that began at ``start`` ended now: what it took, for ``_resting``."""
        self._m_paint_end = time.monotonic()
        self._m_paint_s = self._m_paint_end - start

    def _resting(self, now: float) -> bool:
        """After a slow frame and no input lately: a rest as long as that frame before the timer asks for the next.
        An island that loads drew frames of a few hundred ms back to back, and the window answered in a tenth of the
        open (performance.md 6, item 2)."""
        return (
            self._m_paint_s > SLOW_FRAME_S
            and now - self._m_input_at > INPUT_HOLD_S
            and now - self._m_paint_end < self._m_paint_s
        )

    def _due(self, renderer, now: float) -> bool:
        """Whether the moving water, clouds and effects redraw on this tick: every tick while there was input lately,
        parts still come in or the switch is off, else every ``IDLE_REST_MS``."""
        rested = now - self._m_input_at > IDLE_AFTER_S and self.m_opts.idle_rate and not renderer.m_working
        # the idle rate's frames are further apart than the clock's usual step: the water must not slow down
        renderer.m_clock_step_s = IDLE_CLOCK_STEP_S if rested else CLOCK_STEP_S
        if rested and now - self._m_drawn_at < IDLE_REST_MS / 1000 - IDLE_MS / 2000:
            return False
        self._m_drawn_at = now
        return True

    def _tick(self) -> None:
        renderer, now = self.m_renderer, time.monotonic()
        if (
            renderer is not None
            and not self._resting(now)
            and (renderer.changed() or (renderer.m_is_animated and self._due(renderer, now)))
        ):
            self.update()
        if self._m_hover is not None and self._m_hover != self._m_hover_done and self.m_session is not None:
            self._m_hover_done = self._m_hover
            hit = self.ground_at(self._m_hover)
            if hit is None:
                self.m_coord_label.hide()
            else:
                x, y, z = self.from_view(hit)
                self.m_coord_label.setText(tr("islands.x_z_height_y", x=f"{x:.0f}", z=f"{z:.0f}", y=number(y, 2)))
                self.m_coord_label.adjustSize()
                self.m_coord_label.show()
                self._place_hud()

    def overlays(self) -> list:
        """What the frame draws over the island besides the island: nothing in a view without tools."""
        return []

    def _frame(self, ctx, framebuffer, width_px: int, height_px: int) -> None:
        """One frame of the island with the device ``ctx`` into ``fbo`` (``w`` x ``h`` pixels)."""
        now = time.perf_counter()
        if 0 < now - self._m_last_paint < 0.25:  # a longer gap is a rest, not a slow frame
            self._m_frame_times.append(now - self._m_last_paint)
        self._m_last_paint, self._m_has_painted = now, True
        pixel_ratio = self.devicePixelRatioF()
        if self.m_session is None:
            framebuffer.use()
            framebuffer.clear(*palette(self.m_scheme)["clear"], 1.0)
            return
        if self.m_renderer is None:
            self.m_renderer = CRenderer(ctx, self.m_session, self.m_editor)
            self.apply_hidden()
        self.m_renderer.render(
            framebuffer, (width_px, height_px), self.m_camera, self.m_opts, min(1.0, 1.5 / pixel_ratio), self.overlays()
        )
        for message in self.m_renderer.m_messages:
            self.status.emit(message)
        self.m_renderer.m_messages.clear()

    # coordinates
    def to_view(self, point) -> np.ndarray:
        return np.array([self._island().m_size_tiles - point[0], point[1], point[2]], float)

    def from_view(self, view_point) -> list[float]:
        return [float(self._island().m_size_tiles - view_point[0]), float(view_point[1]), float(view_point[2])]

    def ray(self, cursor) -> tuple[np.ndarray, np.ndarray]:
        return self.m_camera.ray(cursor.x(), cursor.y(), max(1, self.width()), max(1, self.height()))

    def ground_at(self, cursor):
        """The terrain point under the cursor (view space), or None."""
        origin, direction = self.ray(cursor)
        return ground_hit(self._island().m_heights, self._island().m_step_tiles, origin, direction)

    def project(self, point) -> tuple[float, float, float]:
        width_px, height_px = max(1, self.width()), max(1, self.height())
        return picking.to_screen(self.m_camera.matrix(width_px / height_px), (width_px, height_px), [point])[0] or (
            -1e9,
            -1e9,
            -1.0,
        )

    def apply_hidden(self) -> None:
        if self.m_session is None:
            return
        if self.m_hidden.count():
            changed = self.m_hidden.apply(self.m_session.m_entries)
        else:  # nothing hidden: only those still hidden change (asking each entry took a second on a continent)
            changed = {entry for entry in self.m_session.m_entries if entry.is_hidden}
            for entry in changed:
                entry.is_hidden = False
        if changed and self.m_renderer is not None:
            self.m_renderer.on_change(SChange(entries=changed))
        self.update()

    def focus_on(self, entries) -> None:
        points = [self.to_view(entry.position) for entry in entries if entry.shown]
        if not points:
            return
        points = np.asarray(points)
        radius_tiles = self._radius_tiles(entries[0])
        low_corner, high_corner = points.min(axis=0) - radius_tiles, points.max(axis=0) + radius_tiles
        self.m_camera.m_target = ((low_corner + high_corner) / 2).astype("f4")
        self.m_camera.m_distance_m = max(8.0, float(np.linalg.norm(high_corner - low_corner)) * 1.2)
        self.update()

    def go_to(self, x: float, z: float, distance_tiles: float = 25.0, turn: float = 0.0) -> None:
        """Look at tile (x, z) from ``distance``, turned ``turn`` degrees (the footer's "go to")."""
        self.m_camera.look(self.to_view([x, self._island().height_at(x, z), z]), distance_tiles, turn)
        self.update()

    def _radius_tiles(self, entry: SEntry) -> float:
        batch = self.m_renderer.batch_of(entry) if self.m_renderer is not None else None
        scale_value = entry.scale if not isinstance(entry.scale, list) else max(entry.scale)
        scale_value = 1.0 if entry.marker else scale_value  # a pin keeps its own size
        return (batch.m_radius_m if batch is not None else 4.0) * float(cast(float, scale_value) or 1.0)

    # picking
    def gpu_pick(self, size_px: tuple[int, int], x: float, y: float) -> SEntry | None:
        """The entry the renderer's id picture shows at pixel (x, y), read at once (OpenGL)."""
        self.makeCurrent()
        try:
            renderer = self.m_renderer
            return renderer.pick(self.m_camera, size_px, x, y, self.m_opts) if renderer is not None else None
        finally:
            self.doneCurrent()

    def pick_entry(self, cursor) -> SEntry | None:
        if self.m_renderer is None:
            return None
        pixel_ratio = self.devicePixelRatioF()
        width_px, height_px = max(1, int(self.width() * pixel_ratio)), max(1, int(self.height() * pixel_ratio))
        found = (
            self.gpu_pick((width_px, height_px), cursor.x() * pixel_ratio, cursor.y() * pixel_ratio)
            if self.GPU_PICK
            else None
        )
        # banner leaves are points the shader spreads: a tree is also hit through a sphere round its crown
        origin, direction = self.ray(cursor)
        best = math.inf
        if found is not None:
            best = float(np.linalg.norm(self.to_view(found.position) - origin))
        return viewmath.crown_pick(
            self._island().m_entries, origin, direction, found, best, to_view=self.to_view,
            radius_of=self._radius_tiles, layers=self.m_opts.layers, is_gpu_pick=self.GPU_PICK,
        )  # fmt: skip

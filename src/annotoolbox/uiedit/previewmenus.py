"""The preview's View entries for how it draws (Qt): the drawing backend and the window shape the file is placed in,
both kept in the settings, and the preview's picture saved as the chosen backend draws it.

``install(window, view_menu)`` adds the two submenus and applies the kept choices; ``save_picture(window, path)``
writes the picture off the window's thread. docs/ui-editor.md "The preview" and "Window shapes".
"""

from __future__ import annotations

from PySide6.QtGui import QActionGroup

from ..infra.i18n import N_, tr
from ..suite import widgets
from ..uicore import windows
from ..uicore.windows import SWindowShape
from ..uiengine import windowshapes
from . import phoenixdraw, previewdraw
from .previewdraw import EBackend

APP = "ui"
SAMPLES = "sample_variables"  # View > Sample values for variables, off by default
BACKENDS = (
    (EBackend.AUTOMATIC, N_("ui.drawing_automatic")),
    (EBackend.GPU, N_("ui.drawing_gpu")),
    (EBackend.REFERENCE, N_("ui.drawing_reference")),
    (EBackend.PAINTER, N_("ui.drawing_painter")),
)
USED = {EBackend.GPU: N_("ui.drawn_by_gpu"), EBackend.REFERENCE: N_("ui.drawn_by_reference"),
        EBackend.PAINTER: N_("ui.drawn_by_painter")}  # fmt: skip


def kept(window) -> dict:
    """The UI editor's kept settings."""
    return window.settings.apps.setdefault(APP, {})


def kept_backend(window) -> EBackend:
    try:
        return EBackend(kept(window).get("drawing", EBackend.AUTOMATIC.value))
    except ValueError:
        return EBackend.AUTOMATIC


def kept_shape(window) -> SWindowShape:
    return windows.find(windowshapes.SHAPES, str(kept(window).get("window_shape", windows.REFERENCE)))


def kept_variables(window) -> str:
    """How the preview shows a game text's variables (``CContext.m_variables``): as written, or as sample values."""
    return "sample" if kept(window).get(SAMPLES) else "written"


def apply_kept(window) -> None:
    """The kept View choices a new preview context takes: the window shape and how variables are shown."""
    windowshapes.apply(window.m_ctx, kept_shape(window))
    window.m_ctx.m_variables = kept_variables(window)


def shape_label(shape: SWindowShape) -> str:
    if not shape.height_px:
        return tr("ui.window_shape_reference")
    return tr("ui.window_shape_size", width=shape.width_px, height=shape.height_px, ratio=shape.ratio)


def install(window, view_menu) -> None:
    """View > Drawing and View > Window shape, their kept choices applied, and the preview's drawing reported in
    the status bar."""
    drawing = view_menu.addMenu(tr("ui.drawing"))
    group = QActionGroup(drawing)
    chosen = kept_backend(window)
    for backend, text in BACKENDS:
        action = drawing.addAction(tr(text), lambda b=backend: _set_backend(window, b))
        action.setCheckable(True)
        action.setChecked(backend is chosen)
        group.addAction(action)
    window.preview.set_backend(chosen)
    window.preview.drawn_by.connect(lambda used: _say_drawn(window, used))
    shape_menu = view_menu.addMenu(tr("ui.window_shape"))  # the cancel and aspect modes show off 16:9 and 1080
    window.shape_menu = shape_menu  # the canvas toolbar opens it too
    shapes = QActionGroup(shape_menu)
    current = kept_shape(window)
    for i, shape in enumerate(windowshapes.SHAPES):
        label = f"&{(i + 1) % 10} {shape_label(shape)}" if i < 10 else shape_label(shape)  # keyed 1 to 9, then 0
        action = shape_menu.addAction(label, lambda s=shape: set_shape(window, s))
        action.setCheckable(True)
        action.setChecked(shape == current)
        shapes.addAction(action)

    def set_variables() -> None:
        if window.m_ctx is not None:
            window._set_view(variables="sample" if samples.isChecked() else "written")

    samples = widgets.kept_switch(window, view_menu, tr("ui.sample_variables"), set_variables, (APP, SAMPLES), False)
    window.sample_variables_action = samples


def _set_backend(window, backend: EBackend) -> None:
    kept(window)["drawing"] = backend.value
    window.preview.set_backend(backend)


def _say_drawn(window, used: str) -> None:
    """The status bar names the backend that draws now, or why a picture could not be made."""
    try:
        window.statusBar().showMessage(tr(USED[EBackend(used)]), 4000)
    except ValueError:
        window.statusBar().showMessage(tr("ui.drawing_failed", error=used))


def set_shape(window, shape: SWindowShape) -> None:
    """Place the open file in ``shape`` from now on (kept in the settings)."""
    kept(window)["window_shape"] = shape.name
    if window.m_ctx is not None:
        window._set_view(**windows.view_values(shape))


def save_picture(window, path: str) -> None:
    """The preview's frame at its reference size as the chosen backend draws it, written to ``path`` off the window's
    thread; the status bar says when it is written."""
    frame, size_px = window.m_frame, previewdraw.picture_size(window.m_frame.size, 1.0)
    request = previewdraw.SDrawRequest(
        frame, window.m_pictures, size_px, phoenixdraw.DRAWING, world=window.preview.m_world
    )
    backend = window.preview.m_backend

    def work() -> bool:
        image, _used = previewdraw.draw(request, backend)
        return image.save(path)

    def done(result) -> None:
        is_saved = result is True
        window.statusBar().showMessage(tr("common.saved_path", path=path) if is_saved else tr("ui.picture_not_saved"))

    window.m_background.run(work, done, window.m_is_layout_synchronous)

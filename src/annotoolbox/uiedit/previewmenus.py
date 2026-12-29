"""The preview's View entries for how it draws (Qt): the drawing backend and the window shape the file is placed in,
both kept in the settings, and the preview's picture saved as the chosen backend draws it.

``install(window, view_menu)`` adds the two submenus and applies the kept choices; ``save_picture(window, path)``
writes the picture off the window's thread. docs/apps/ui-editor.md "The preview" and "Window shapes".
"""

from __future__ import annotations

from PySide6.QtGui import QActionGroup

from ..infra.i18n import N_, tr
from ..suite.widgets import widgets
from ..uicore import windows
from ..uicore.windows import SWindowShape
from . import previewdraw, sizepresets
from .previewdraw import EBackend

APP = "ui"
SAMPLES = "sample_variables"  # View > Sample values for variables, off by default
INTERFACE_SIZE = "interface_size"  # View > Window shape > Interface size: the factor, 1 by default
INTERFACE_PRESET = "interface_preset"  # and the preset it was chosen as, so a mod that moves its factor is followed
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
    return windows.find(window.m_source.shapes, str(kept(window).get("window_shape", windows.REFERENCE)))


def kept_variables(window) -> str:
    """How the preview shows a game text's variables (``CContext.m_variables``): as written, or as sample values."""
    return "sample" if kept(window).get(SAMPLES) else "written"


def kept_interface_size(window) -> float:
    """The interface size the preview places in (``CContext.m_ui_scaling``): the kept preset's factor now, else the kept
    factor when it is one of the game's, else 1. The presets are the game's asset (``sizepresets``)."""
    found = sizepresets.presets(window)
    name = kept(window).get(INTERFACE_PRESET)
    by_name = next((each.factor for each in found if each.name == name), None)
    if by_name is not None:
        return by_name
    value = kept(window).get(INTERFACE_SIZE)
    return float(value) if isinstance(value, int | float) and value in [each.factor for each in found] else 1.0


def apply_kept(window) -> None:
    """The kept View choices a new preview context takes: the window shape, the interface size and how variables are
    shown."""
    window.m_source.apply_shape(window.m_ctx, kept_shape(window))
    window.m_ctx.m_ui_scaling = kept_interface_size(window)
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
    for i, shape in enumerate(window.m_source.shapes):
        label = f"&{(i + 1) % 10} {shape_label(shape)}" if i < 10 else shape_label(shape)  # keyed 1 to 9, then 0
        action = shape_menu.addAction(label, lambda s=shape: set_shape(window, s))
        action.setCheckable(True)
        action.setChecked(shape == current)
        shapes.addAction(action)

    shape_menu.addSeparator()
    window.size_menu = shape_menu.addMenu(
        tr("ui.interface_size")
    )  # the presets of the game's asset (layout.md "The space")
    sizepresets.refill(window)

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
        window._set_view(**window.m_source.view_values(shape))


def set_interface_size(window, factor: float) -> None:
    """Place the open file at the interface size ``factor`` (one of the game's presets) from now on (kept, with the
    preset's name)."""
    kept(window)[INTERFACE_SIZE] = factor
    named = next((each.name for each in sizepresets.presets(window) if each.factor == factor), None)
    if named is None:
        kept(window).pop(INTERFACE_PRESET, None)
    else:
        kept(window)[INTERFACE_PRESET] = named
    if window.m_ctx is not None:
        window._set_view(ui_scaling=factor)


def save_picture(window, path: str) -> None:
    """The preview's frame at its reference size as the chosen backend draws it, written to ``path`` off the window's
    thread; the status bar says when it is written."""
    frame, size_px = window.m_frame, previewdraw.picture_size(window.m_frame.size, 1.0)
    request = previewdraw.SDrawRequest(
        frame, window.m_pictures, size_px, window.m_source.drawing, world=window.preview.m_world
    )
    backend = window.preview.m_backend

    def work() -> bool:
        image, _used = previewdraw.draw(request, backend)
        return image.save(path)

    def done(result) -> None:
        is_saved = result is True
        window.statusBar().showMessage(tr("common.saved_path", path=path) if is_saved else tr("ui.picture_not_saved"))

    window.m_background.run(work, done, window.m_is_layout_synchronous)

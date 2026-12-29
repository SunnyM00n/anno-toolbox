"""The 3D scene as pictures: a scene read from a picture file or from the renderer's ``QImage``, and a scene handed to
Qt to paint (``uicore.worldscene`` holds the scene itself, with no Qt). docs/ui/117/world-effects.md."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from ..uicore.worldscene import SIZE, CScene


def load(path: str | Path, size_px: tuple[int, int] = SIZE) -> CScene:
    """A scene from a picture file (anything Qt reads), stretched to ``size_px``; ``ValueError`` when it does not read."""
    from PySide6.QtGui import QImage

    image = QImage(str(path))
    if image.isNull():
        raise ValueError(f"not a picture: {path}")
    return from_image(image, f"file:{Path(path).name}", size_px)


def from_image(image, key: str, size_px: tuple[int, int] = SIZE) -> CScene:
    """A scene from a ``QImage`` (a picture file's, the renderer's), stretched to ``size_px``."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage

    if image.isNull():
        raise ValueError(f"no picture: {key}")
    image = image.scaled(
        size_px[0], size_px[1], Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation
    )
    image = image.convertToFormat(QImage.Format.Format_RGB888)
    rows = np.frombuffer(image.constBits(), np.uint8).reshape(image.height(), image.bytesPerLine())
    # a copy: the rows are the picture's memory, freed with it (a view of them would outlive it)
    return CScene(key, rows[:, : image.width() * 3].reshape(image.height(), -1, 3).copy())


def to_qimage(scene: CScene):
    """The scene as a ``QImage`` (what the preview paints behind the UI)."""
    from PySide6.QtGui import QImage

    height, width = scene.m_srgb.shape[:2]
    return QImage(
        np.ascontiguousarray(scene.m_srgb).tobytes(), width, height, 3 * width, QImage.Format.Format_RGB888
    ).copy()

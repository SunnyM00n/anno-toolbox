"""What the drawing backends ask of the old interface's engine: its ``SDrawing`` and its picture source (Qt).

``EFFECTS`` is the one effect a 2070 quad has, the colour operation of its ``COLOROPERATION`` (``color2070.shade``, in
display colour as the game writes it); ``COldPictures`` gives the pictures the page's ``CAtlases`` decoded, whole or
cut to the pixels a tinted part names (``placeframe.crop_name``); ``drawing_of(painter_text)`` is the ``SDrawing``
whose text the page draws on the painter itself (glyph by glyph at the engine's advances). The linear-light reference
backend has no 2070 colour rule yet (docs/ui/source-layers.md, "Old interface"): ``apply_linear`` gives the display
values as they are.
"""

from __future__ import annotations

import numpy as np
from PySide6.QtGui import QImage

from ..uicore.drawlist import SPictureRef
from ..uicore.interfaces import CNoLayout, SDrawing
from ..uicore.lrucache import CLru
from ..uicore.picturedecode import SPicture
from ..uiedit import canvas
from . import color2070, placeframe

KEPT_PICTURES = 256  # pictures kept as arrays, the least recently used going first
SHADED_PICTURES = 256  # pictures kept with their colour operation made (a limit of their own, not Phoenix's)


class _CEffects:
    """The colour operation as the preview's picture effect (``uicore.interfaces.IEffects``): none moves."""

    STEP_SECONDS = 1.0

    def __init__(self) -> None:
        # the shaded pictures, by (crop, paint): the backends find the cache here (``canvas.with_effects``)
        self.cache: CLru = CLru(SHADED_PICTURES)

    def moving(self, effects: dict) -> bool:
        return False

    def apply(self, rgba, effects: dict, seconds: float = 0.0):
        paint = effects.get(placeframe.COLOR_OPERATION, {}).get("paint")
        if paint is None or paint.is_plain:
            return rgba
        texels = rgba / 255.0
        return np.round(color2070.shade(texels, paint) * 255.0).astype(np.uint8)

    def apply_linear(self, rgba, effects: dict, seconds: float = 0.0):
        return self.apply(rgba, effects, seconds).astype(np.float32) / 255.0

    def soft_ends(self, values: dict) -> tuple[float, float]:
        return 0.0, 1.0

    def soft_step(self, alpha, values: dict):
        return alpha


EFFECTS = _CEffects()


def drawing_of(painter_text) -> SDrawing:
    """The ``SDrawing`` of a page: ``painter_text(painter, item)`` draws one text item with the painter's transform."""
    return SDrawing(EFFECTS, CNoLayout(), painter_text=painter_text)


class COldPictures:
    """The pictures of a page's ``CAtlases`` for the drawing backends (``uicore.interfaces.IPictureSource``)."""

    def __init__(self, atlases) -> None:
        self.m_atlases = atlases
        # name -> (the picture, the image its array reads: kept as long as the array)
        self._m_kept: CLru = CLru(KEPT_PICTURES)

    def get(self, ref: SPictureRef | None, size_px: tuple[float, float] = (0.0, 0.0)) -> SPicture | None:
        if ref is None or not ref.name:
            return None
        if ref.name not in self._m_kept:
            self._m_kept[ref.name] = self._read(ref.name)
        return self._m_kept[ref.name][0]

    def sample(self, slot: str, size_px: tuple[float, float] = (0.0, 0.0)) -> SPicture | None:
        return None

    def forget(self) -> None:
        """Drop what was kept (the page's files changed)."""
        self._m_kept.clear()
        EFFECTS.cache.clear()

    def _read(self, name: str) -> tuple[SPicture | None, QImage | None]:
        """A whole atlas picture is read where it lies (the page's decoded image is its one copy); a crop is cut out
        and has its own pixels."""
        path, area = placeframe.split_crop(name)
        image = self.m_atlases.get(path)
        if image is None:
            return None, None
        if area is not None:
            cut = image.copy(*area).convertToFormat(QImage.Format.Format_RGBA8888)
            return SPicture(name, canvas.pixel_array(cut).copy()), None
        shown = image.convertToFormat(QImage.Format.Format_RGBA8888)
        return SPicture(name, canvas.pixel_array(shown)), shown


def geometry_of(atlases) -> placeframe.Geometry:
    """A picture's sizes for ``placeframe``: the decoded image's and the game's own (``None``: it cannot be read)."""

    def sizes(path: str):
        image = atlases.get(path)
        if image is None:
            return None
        return (image.width(), image.height()), atlases.size_of(path) or (image.width(), image.height())

    return sizes

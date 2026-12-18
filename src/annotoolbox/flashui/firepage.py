"""What the Flash page does through the shared core (Qt): the frames of a movie to choose from, a frame drawn by the
shared canvas, its layout findings and its comparison with a screenshot of the game.

Each function takes the open movie, the frame number, the page's picture loader and font choice (as ``uirender`` does)
and places that frame (``fireplace.place``). The first frame of the stage stays ``uirender``'s picture; a later frame is
this one. docs/ui/2205/flash-ui-editor.md, "Frames, checks and the comparison".
"""

from __future__ import annotations

import numpy as np
from PySide6.QtGui import QImage

from ..formats import feuread, feutimeline
from ..formats.feuread import SMovie
from ..infra.i18n import tr
from ..uicore import boxcompare, framerules, pixelcompare
from ..uicore.drawlist import SFrame
from ..uicore.framerules import SFrameFinding
from ..uiedit import canvas
from . import firedraw, fireplace

BACKGROUND = (30, 30, 30)  # the preview's, as ``uiwindow`` fills it


def frame_choices(movie: SMovie) -> list[tuple[str, int]]:
    """The frames of the stage as (text, number): "Frame n", with the labels the frame starts after it."""
    try:
        timeline = feutimeline.frames(movie.tags)
    except feuread.CFeuError:
        return []
    return [
        (
            tr("ui.flash_frame", n=found.number, labels=f": {', '.join(found.labels)}" if found.labels else ""),
            found.number,
        )
        for found in timeline
    ]


def _placed(movie: SMovie, number: int, images, fonts) -> tuple[SFrame, firedraw.CFirePictures]:
    pictures = firedraw.CFirePictures(movie, images, fonts)
    return fireplace.place(movie, number, pictures.m_renderer), pictures


def draw(movie: SMovie, number: int, scale: float, images, fonts) -> QImage:
    """The frame as the shared canvas draws it at ``scale`` pixels per stage pixel."""
    placed, pictures = _placed(movie, number, images, fonts)
    return canvas.render(placed, pictures, firedraw.drawing_of(pictures), scale, background=BACKGROUND)


def findings(movie: SMovie, number: int, images, fonts) -> list[SFrameFinding]:
    """The shared layout checks over the placed frame: its notes, texts wider than their boxes, pictures past the stage."""
    placed, _pictures = _placed(movie, number, images, fonts)
    return framerules.frame_findings(firedraw.CFireMetrics().measure, placed)


def compare(movie: SMovie, number: int, images, fonts, game: np.ndarray) -> pixelcompare.SPixelReport | None:
    """The frame drawn at the screenshot's height and held against it element by element; None where the screenshot is
    not the shape of the stage (an 8-bit rgb picture)."""
    placed, pictures = _placed(movie, number, images, fonts)
    height, width = game.shape[:2]
    zoom = height / max(placed.size[1], 1e-6)
    if abs(placed.size[0] * zoom - width) > 1.0:
        return None
    image = canvas.render(placed, pictures, firedraw.drawing_of(pictures), zoom, background=(0, 0, 0, 0))
    shown = image.convertToFormat(QImage.Format.Format_RGBA8888)  # held while its pixels are copied
    texels = canvas.pixel_array(shown).copy()[:height, :width]
    boxes = boxcompare.compare_boxes(placed, "movie", zoom, lambda owner: tr("ui.flash_depth", depth=owner))
    return pixelcompare.compare(texels[..., :3].copy(), game, texels[..., 3].astype(np.float32) / 255.0, boxes)

"""The boxes of a placed old dialog for the shared pixel comparison (``uicore.pixelcompare``), Qt-free.

``compare_boxes(frame, scene, zoom, name_of)`` gives one box per widget that draws something: where its pictures,
colours and texts show after their clips, in screen pixels at ``zoom``. The comparison itself is
``pixelcompare.compare`` over our picture (the painter backend's, ``view.CStage``) and the game's screenshot. The
captured dialogs' record (docs/evidence.md section 4) judges by the widgets' own rectangles instead and is not this.
"""

from __future__ import annotations

from collections.abc import Callable

from ..uicore.drawlist import SFrame
from ..uicore.matrices import Bounds, bounds
from ..uicore.overlapcheck import clipped
from ..uicore.pixelcompare import SCompareBox


def _shown(item) -> Bounds | None:
    if item.is_mask or item.alpha <= 0.0:
        return None
    return clipped(bounds(item.matrix, *item.size), item.clips)


def compare_boxes(
    frame: SFrame, scene: str, zoom: float, name_of: Callable[[int], str], offset: tuple[float, float] = (0.0, 0.0)
) -> list[SCompareBox]:
    """The widgets of ``frame`` that draw something, each as a box in pixels (``offset``: where the frame's corner
    is in the picture, a letterbox); ``name_of(owner)`` names a widget by the id its items carry."""
    shown: dict[int, Bounds] = {}
    for item in frame.items:
        rect = _shown(item)
        if rect is None:
            continue
        old = shown.get(item.owner)
        shown[item.owner] = rect if old is None else (min(old[0], rect[0]), min(old[1], rect[1]),
                                                       max(old[2], rect[2]), max(old[3], rect[3]))  # fmt: skip
    return [
        SCompareBox(
            name_of(owner),
            scene,
            (
                round(x0 * zoom + offset[0]),
                round(y0 * zoom + offset[1]),
                round(x1 * zoom + offset[0]),
                round(y1 * zoom + offset[1]),
            ),
        )
        for owner, (x0, y0, x1, y1) in shown.items()
    ]

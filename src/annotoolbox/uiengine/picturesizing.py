"""``DynamicImageSizing`` and ``FillMode``: the box is the designed ``Image`` asset's size, taken once when the file is
applied [E, 2026-12-06]; the ratio ``r`` = the size of the ``Image`` asset the widget holds / that box. Mode 1 sizes the
quad by ``FillMode`` (own size, one factor centred, cropped to its aspect); mode 0 keeps the box. A ``DynamicImageId``
picture never replaces the asset, so for it ``r`` is 1 (what the running game shows); the rule acts only when the asset itself
is swapped, in Play mode. docs/ui/117/coverage.md "The rules behind the fixes", fix 12. Start at ``resize``.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..formats import phoenixfields
from .layoutrules import UV_SCALE, uv_part

OWN_SIZE, KEEP_ASPECT, COVER = 0, 1, 2  # ``FillMode``: the halo enum's names fit Stretch, KeepAspectRatio, Cover [I]
ON = 1  # ``DynamicImageSizing``: 0 keeps the designed box


@dataclass(frozen=True)
class SQuad:
    """The picture's quad inside the widget's box, in the box's own units: ``offset`` from its top left, its ``size``,
    and what share of the picture's width and height (as UV span) it shows."""

    offset: tuple[float, float]
    size: tuple[float, float]
    crop: tuple[float, float] = (1.0, 1.0)


def quad(fill: int, box: tuple[float, float], first: tuple[float, float], picture: tuple[float, float],
         scale: tuple[float, float], world_scale: tuple[float, float]) -> SQuad:  # fmt: skip
    """The quad of a ``box`` for ``picture`` where the first picture was ``first`` big, by ``fill``; ``scale``: the
    widget's own scale, ``world_scale``: its scale in the window. A first picture without a size changes nothing."""
    if min(first) <= 0 or min(picture) <= 0:
        return SQuad((0.0, 0.0), box)
    ratio = (picture[0] / first[0], picture[1] / first[1])
    if fill == KEEP_ASPECT and min(scale) > 0:
        small = 0 if ratio[0] * scale[0] <= ratio[1] * scale[1] else 1
        factor = [0.0, 0.0]
        factor[small] = ratio[small]
        factor[1 - small] = ratio[small] * scale[small] / scale[1 - small]
        size = (box[0] * factor[0], box[1] * factor[1])
        offset = [0.0, 0.0]
        offset[1 - small] = (box[1 - small] - size[1 - small]) / 2
        return SQuad((offset[0], offset[1]), size)
    size = (box[0] * ratio[0], box[1] * ratio[1])
    if fill == COVER and min(world_scale) > 0:
        shown = (ratio[0] * world_scale[0], ratio[1] * world_scale[1])
        small = 0 if shown[0] <= shown[1] else 1
        crop = [1.0, 1.0]
        crop[small] = shown[small] / shown[1 - small]
        return SQuad((0.0, 0.0), size, (crop[0], crop[1]))
    return SQuad((0.0, 0.0), size)


def _picture_size(ctx, node: dict) -> tuple[float, float] | None:
    """The size of the ``Image`` asset the widget holds. A ``DynamicImageId`` picture never replaces that asset (it
    goes to the draw job), so it has no say here."""
    asset = ctx.root(phoenixfields.get(node, "Image"))
    size = phoenixfields.get(asset, "Size") if asset is not None else None
    return (float(size[0]), float(size[1])) if size else None


def resize(ctx, key: tuple, item, node: dict, overrides: dict, scale: tuple[float, float],
           world_scale: tuple[float, float]) -> None:  # fmt: skip
    """Size a picture item by ``DynamicImageSizing`` and ``FillMode`` where its ``Image`` asset is not the designed one
    the widget (``key``: its place in the open file and its copy) was applied with. Only in Play mode (``ctx.m_play``)."""
    if ctx.m_play is None:
        return
    picture = _picture_size(ctx, node)
    if picture is None:
        return
    first = ctx.m_first_pictures.setdefault(key, picture)
    if picture == first or int(phoenixfields.get(node, "DynamicImageSizing", ON) or 0) != ON:
        return
    fill = int(phoenixfields.get(node, "FillMode", OWN_SIZE) or 0)
    found = quad(fill, item.size, first, picture, scale, world_scale)
    item.size = found.size
    if found.offset != (0.0, 0.0):
        matrix = item.matrix
        item.matrix = (*matrix[:4], matrix[4] + matrix[0] * found.offset[0] + matrix[2] * found.offset[1],
                       matrix[5] + matrix[1] * found.offset[0] + matrix[3] * found.offset[1])  # fmt: skip
    if found.crop != (1.0, 1.0):
        stored = overrides.get((UV_SCALE,), phoenixfields.get(node, "UVScale")) or (1.0, 1.0)
        item.uv = uv_part(ctx, node, {**overrides, (UV_SCALE,): (stored[0] * found.crop[0], stored[1] * found.crop[1])})

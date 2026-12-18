"""A placed old-interface dialog as the shared draw list (``uicore.drawlist.SFrame``), with no Qt.

``CFrameBuilder`` takes the widgets' pieces in draw order (``quads`` a background's or icon's picture quads, ``text``
a laid-out text's items) each with the widget's ``placing_of`` (matrix, clip, alpha, tilt), and ``frame()`` gives the
``SFrame`` the painter backend draws (docs/ui/old-gui-engine.md, section 3.6 "The draw list"; docs/ui/source-layers.md).
A picture is named by its game path; a tinted quad names the whole pixels around its part (``crop_name``) and carries
the tint as the ``colorop`` effect (``drawing2070``), so the picture the effect shades is the part alone.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace

from ..uicore.drawlist import SBox, SClip, SDrawItem, SFrame, SPictureRef
from ..uicore.matrices import IDENTITY, Matrix, Rect, mul, translate
from ..uicore.uvmap import CLAMP, SUv
from . import tilt2070
from .backgrounds import SItem, SWedge
from .files import STile
from .placed import SPlaced
from .richbox import BACKGROUND, ICON

ORIGIN = "old"  # the origin of the picture references the page makes
CROP = "#"  # in a picture name: the whole pixels a tinted part is cut to, ``path#x,y,w,h``
COLOR_OPERATION = "colorop"  # the effect name of a quad's tint
Geometry = Callable[[str], "tuple[tuple[int, int], tuple[int, int]] | None"]  # path -> (image px, the game's px)


@dataclass(frozen=True)
class SPlacing:
    """What a widget's pieces share: the matrix to the screen, the clip rectangle there, the alpha, the tilt."""

    matrix: Matrix = IDENTITY
    clip: Rect | None = None
    alpha: float = 1.0
    projection: tilt2070.Homography | None = None
    owner: int = 0


def placing_of(entry: SPlaced) -> SPlacing:
    return SPlacing(entry.matrix, entry.clip, entry.alpha, entry.projection, id(entry.node))


def crop_name(path: str, area: tuple[int, int, int, int]) -> str:
    return f"{path}{CROP}{area[0]},{area[1]},{area[2]},{area[3]}"


def split_crop(name: str) -> tuple[str, tuple[int, int, int, int] | None]:
    """A picture name as (path, the pixels it is cut to or None)."""
    path, _, area = name.partition(CROP)
    if not area:
        return path, None
    x, y, width, height = (int(part) for part in area.split(","))
    return path, (x, y, width, height)


def source_rect(source: Rect, image_px: tuple[int, int], original_px: tuple[int, int]) -> Rect | None:
    """The part of a picture an item shows, in the pixels of the decoded image: a rectangle of the game's picture, or
    (``y`` below 0) the cell its number names; None where it shows nothing. A larger replaced texture scales it."""
    x, y, width, height = source
    if y < 0:
        per_row = max(1, original_px[0] // int(width)) if width > 0 else 1
        x, y = (int(x) % per_row) * width, (int(x) // per_row) * height
    if width <= 0 or height <= 0:
        return None
    if not all(original_px):
        return x, y, width, height
    ratio_x, ratio_y = image_px[0] / original_px[0], image_px[1] / original_px[1]
    return x * ratio_x, y * ratio_y, width * ratio_x, height * ratio_y


def aligned(rect: Rect) -> tuple[int, int, int, int]:
    """The whole pixels around ``rect`` (``QRectF.toAlignedRect``)."""
    left, top = math.floor(rect[0]), math.floor(rect[1])
    return left, top, math.ceil(rect[0] + rect[2]) - left, math.ceil(rect[1] + rect[3]) - top


def inside_image(part: Rect, target: Rect, image_px: tuple[int, int]) -> tuple[Rect, Rect] | None:
    """``part`` (pixels) cut to the image, ``target`` shrunk to what is left in proportion: what ``QPainter.drawImage``
    does with a source that reaches past the picture; None where nothing is left."""
    sx, sy, sw, sh = part
    x, y, w, h = target
    if sx < 0:
        x, w, sw, sx = x - sx * (w / sw), w + sx * (w / sw), sw + sx, 0.0
    if sy < 0:
        y, h, sh, sy = y - sy * (h / sh), h + sy * (h / sh), sh + sy, 0.0
    if sx + sw > image_px[0]:
        delta = sw - (image_px[0] - sx)
        w, sw = w - delta * (w / sw), sw - delta
    if sy + sh > image_px[1]:
        delta = sh - (image_px[1] - sy)
        h, sh = h - delta * (h / sh), sh - delta
    if sw <= 0 or sh <= 0 or w <= 0 or h <= 0:
        return None
    return (sx, sy, sw, sh), (x, y, w, h)


def _part(rect: Rect, size: tuple[float, float], at: tuple[float, float] = (0.0, 0.0)) -> SUv:
    """The picture part ``rect`` (pixels, from ``at``) of a picture of ``size`` pixels as texture coordinates."""
    x, y, width, height = rect
    return SUv((width / size[0], 0.0, 0.0, height / size[1], (x - at[0]) / size[0], (y - at[1]) / size[1]), CLAMP)


@dataclass(frozen=True)
class STextHooks:
    """What a text's pictures need of the page: a background file's quads over a rectangle, an icon's tile by name."""

    background: Callable[[str, Rect], list[SItem]]
    icon: Callable[[str], STile | None]


class CFrameBuilder:
    """The draw list of one placed dialog, a piece at a time. ``geometry`` says what a picture's size is (None for one
    that cannot be read: its quads are left out, as the page draws nothing for them)."""

    def __init__(self, size: tuple[float, float], geometry: Geometry) -> None:
        self.m_frame = SFrame(size)
        self.m_geometry = geometry

    def frame(self) -> SFrame:
        return self.m_frame

    def note(self, text: str) -> None:
        """Something the engine says of the frame (``SFrame.notes``; the checks list it)."""
        self.m_frame.notes.append(text)

    def box(self, entry: SPlaced) -> None:
        """Where a widget stands (for picking and the checks), drawn or not."""
        x, y, width, height = entry.rect
        box = SBox(mul(entry.matrix, translate(x, y)), (width, height))
        self.m_frame.boxes[id(entry.node)] = box  # pattern: ok (the frame lives with the open dialog's nodes)

    def _clips(self, placing: SPlacing) -> list[SClip]:
        if placing.clip is None:
            return []
        x, y, width, height = placing.clip
        return [SClip(translate(x, y), (width, height))]

    def _homography(self, placing: SPlacing) -> tuple[float, ...] | None:
        return placing.projection

    def quads(self, placing: SPlacing, items: Sequence[SItem], at: tuple[float, float] = (0.0, 0.0)) -> None:
        """Picture quads in order, ``at`` further in the widget's units (a text box's origin)."""
        for item in items:
            made = self._quad(placing, item, at)
            if made is not None:
                self.m_frame.items.append(made)

    def _quad(self, placing: SPlacing, item: SItem, at: tuple[float, float]) -> SDrawItem | None:
        found = self.m_geometry(item.atlas)
        target = (item.target[0] + at[0], item.target[1] + at[1], item.target[2], item.target[3])
        if found is None or target[2] <= 0 or target[3] <= 0:
            return None
        (image_px, original_px) = found
        part = source_rect(item.source, image_px, original_px)
        if part is None or part[2] <= 0 or part[3] <= 0:
            return None
        effects: dict[str, dict] = {}
        shown = target  # where the picture is drawn: less than the target where the part reaches past its edge
        if item.paint.is_plain:
            cut = inside_image(part, target, image_px)
            if cut is None:
                return None
            part, shown = cut
            name, uv = item.atlas, _part(part, (float(image_px[0]), float(image_px[1])))
        else:
            area = aligned(part)  # the part's whole pixels (clear past the edge), shaded as the shader writes them
            name, uv = crop_name(item.atlas, area), _part(part, (float(area[2]), float(area[3])), (area[0], area[1]))
            effects[COLOR_OPERATION] = {"paint": item.paint}
        clips = self._clips(placing)
        if item.is_unclipped:
            clips = []
        if item.wedge is not None:  # before a mirroring: the angles are the screen's
            clips.append(self._pie(placing, item.wedge, target, at))
        centre = (target[0] + target[2] / 2, target[1] + target[3] / 2)
        flip = (-1.0 if item.is_flipped_x else 1.0, 0.0, 0.0, -1.0 if item.is_flipped_y else 1.0,
                centre[0] * (1.0 - (-1.0 if item.is_flipped_x else 1.0)),
                centre[1] * (1.0 - (-1.0 if item.is_flipped_y else 1.0)))  # fmt: skip
        matrix = mul(placing.matrix, mul(flip, translate(shown[0], shown[1])))
        return SDrawItem("image", matrix, (shown[2], shown[3]), alpha=placing.alpha,
                         picture=SPictureRef(name, ORIGIN), uv=uv, clips=clips, effects=effects,
                         owner=placing.owner, homography=self._homography(placing))  # fmt: skip

    def _pie(self, placing: SPlacing, wedge: SWedge, target: Rect, at: tuple[float, float]) -> SClip:
        """The wedge as a clip in the widget's units, through its matrix: the pie from the centre, reaching past every
        corner of ``target`` (Qt counts angles from the right, against the clock). A tilt does not bend it."""
        reach = math.hypot(target[2], target[3])
        pie = (wedge.centre[0] + at[0], wedge.centre[1] + at[1], reach, 90.0 - wedge.start_deg,
                  wedge.start_deg - wedge.end_deg)  # fmt: skip
        return SClip(placing.matrix, (0.0, 0.0), pie=pie)

    def fill(self, placing: SPlacing, rect: Rect, color: tuple[int, int, int]) -> None:
        """A flat colour box (a text's background colour)."""
        self.m_frame.items.append(
            SDrawItem(
                "fill",
                mul(placing.matrix, translate(rect[0], rect[1])),
                (rect[2], rect[3]),
                color,
                placing.alpha,
                clips=self._clips(placing),
                owner=placing.owner,
                homography=self._homography(placing),
            )  # fmt: skip
        )

    def picture(self, placing: SPlacing, rect: Rect, item: SItem | None, path: str) -> None:
        """A loose picture over ``rect``: the part ``item`` cuts of its atlas, else the whole picture ``path``."""
        if item is not None:
            self.quads(placing, [replace(item, target=rect)])
            return
        if self.m_geometry(path) is None or rect[2] <= 0 or rect[3] <= 0:
            return
        self.m_frame.items.append(
            SDrawItem(
                "image",
                mul(placing.matrix, translate(rect[0], rect[1])),
                (rect[2], rect[3]),
                alpha=placing.alpha,
                picture=SPictureRef(path, ORIGIN),
                clips=self._clips(placing),
                owner=placing.owner,
                homography=self._homography(placing),
            )  # fmt: skip
        )

    def text(self, placing: SPlacing, items: Sequence[SDrawItem], at: tuple[float, float], hooks: STextHooks) -> None:
        """A laid-out text's items (in the text box's units, the box at ``at``): colours, background pictures, icons,
        loose pictures and glyph runs."""
        for item in items:
            local = (item.matrix[4], item.matrix[5], item.size[0], item.size[1])
            rect = (local[0] + at[0], local[1] + at[1], local[2], local[3])
            if item.kind == "box":
                self.fill(placing, rect, item.color)
            elif item.kind == "image" and item.picture is not None:
                name, origin = item.picture.name, item.picture.origin
                if origin == BACKGROUND:
                    self.quads(placing, hooks.background(name, local), at)
                    continue
                tile = hooks.icon(name.split(":", 1)[-1]) if origin == ICON else None
                if origin == ICON and tile is None:
                    continue
                if tile is None or tile.w <= 0 or tile.h <= 0:
                    self.picture(placing, rect, None, tile.atlas if tile is not None else name)
                else:
                    self.picture(placing, rect, SItem(tile.atlas, (tile.x, tile.y, tile.w, tile.h), rect), "")
            elif item.kind == "text":
                self.glyphs(placing, item, at)

    def glyphs(self, placing: SPlacing, item: SDrawItem, at: tuple[float, float]) -> None:
        """A text run the layout made, ``at`` its text box's origin: drawn by the page's painter text."""
        matrix = mul(placing.matrix, translate(item.matrix[4] + at[0], item.matrix[5] + at[1]))
        self.m_frame.items.append(
            replace(
                item,
                matrix=matrix,
                alpha=placing.alpha,
                clips=self._clips(placing),
                owner=placing.owner,
                homography=self._homography(placing),
            )  # fmt: skip
        )

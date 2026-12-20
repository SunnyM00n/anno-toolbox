"""A movie's frame placed into the shared draw list: the Fire UI source's ``place`` (Qt, through ``uirender``'s reader).

``place(movie, frame)`` evaluates the main timeline at a frame (``feutimeline``) and gives an ``SFrame``: every shape,
bitmap and text field as a draw item in the stage's pixels, a sprite's first frame inside its placement, masks (clip
depth) as clips over the depths they cover, and a colour transform as the item's ``effects`` and alpha. Shapes are
pictures named ``shape:<id>`` and masks ``mask:<id>``, bitmaps ``image:<id>``: ``firedraw.CFirePictures`` rasterises
them. docs/formats/anno2205-fire-runtime.md; docs/ui/source-layers.md, package 8.
"""

from __future__ import annotations

from dataclasses import replace

from ..formats import feuread as fr
from ..formats import feushape, feutext, feutimeline
from ..formats.feuread import SMatrix, SMovie
from ..uicore.drawlist import EBlend, SBox, SClip, SDrawItem, SFrame, SPictureRef
from ..uicore.matrices import Matrix, mul, scale, translate
from ..uicore.textstyle import EAlign, STextStyle
from . import uirender

TWIPS = 20
MAX_LEVEL = uirender.MAX_DEPTH
BLENDS = {3: EBlend.MULTIPLY, 8: EBlend.ADD}  # Flash's multiply and add; the rest draw as normal (``unsupported`` says)
ALIGNS = {0: EAlign.LEFT, 1: EAlign.RIGHT, 2: EAlign.CENTER, 3: EAlign.JUSTIFY}
SHAPE, MASK, IMAGE = "shape:", "mask:", "image:"
CX = "cxform"  # the effects key of a colour transform: its ``multipliers`` and ``offsets`` (red, green, blue, alpha)
SAME = fr.SColorTransform()


def matrix_of(matrix: SMatrix) -> Matrix:
    """A Flash matrix (twips) as the draw list's (xx, yx, xy, yy, offset x, offset y)."""
    return (matrix.a, matrix.b, matrix.c, matrix.d, float(matrix.tx), float(matrix.ty))


def _box_matrix(chain: Matrix, left: float, top: float, unit: float) -> Matrix:
    """The matrix of a box whose local pixels are ``unit`` twips each and whose corner is at (left, top) twips."""
    return mul(chain, mul(translate(left, top), scale(unit, unit)))


def first_objects(tags: list[fr.STag]) -> tuple[feutimeline.SStageObject, ...]:
    """The objects of a timeline's first frame; a sprite whose tags hold no ``ShowFrame`` shows what it places."""
    timeline = feutimeline.frames(tags)
    if not timeline and tags:
        timeline = feutimeline.frames([*tags, fr.STag(fr.SHOW_FRAME, b"")])
    return timeline[0].objects if timeline else ()


class CFramePlacer:
    """One placing run: the movie, the items and boxes made so far, what the placement could not draw."""

    def __init__(self, renderer: uirender.CRenderer, origin: tuple[float, float]) -> None:
        self.m_renderer = renderer
        self.m_base: Matrix = (1 / TWIPS, 0.0, 0.0, 1 / TWIPS, -origin[0] / TWIPS, -origin[1] / TWIPS)
        self.m_frame = SFrame((0.0, 0.0))
        self.m_trails: list[tuple[tuple[int, str], ...]] = []  # per item: the sprites around it, (id, instance name)
        self._m_trail: list[tuple[int, str]] = []
        self.m_unsupported: set[str] = set()

    def place_objects(self, objects, chain: Matrix, cx: fr.SColorTransform, alpha: float, level: int,
                      inherited: tuple[SClip, ...] = ()) -> None:  # fmt: skip
        """The stage objects back to front under ``chain`` (twips into the stage's pixels once the base is on);
        ``inherited``: the masks of the placements around."""
        masks: list[tuple[int, SClip]] = []
        for obj in objects:
            masks = [mask for mask in masks if mask[0] >= obj.depth]
            if not obj.visible or self.m_renderer.m_defs.get(obj.char_id) is None:
                continue
            inner = mul(chain, matrix_of(obj.matrix))
            if obj.clip_depth > obj.depth:  # a mask: it clips the depths above it, it is not drawn itself
                masks.append((obj.clip_depth, self._clip(obj.char_id, inner)))
                continue
            seen, shown = cx, alpha
            if obj.cxform is not None:
                shown = alpha * max(0.0, min(1.0, obj.cxform.multipliers[3]))
                seen = uirender.compose(cx, obj.cxform)
            if obj.blend > 2 and obj.blend not in BLENDS:
                self.m_unsupported.add(f"blend mode {obj.blend}")
            self._place_character(obj, inner, seen, shown, [*inherited, *(clip for _, clip in masks)], level)

    def _clip(self, cid: int, chain: Matrix) -> SClip:
        left, right, top, bottom = self.m_renderer.outline_bounds(cid)
        size = ((right - left) / TWIPS, (bottom - top) / TWIPS)
        return SClip(mul(self.m_base, _box_matrix(chain, left, top, TWIPS)), size, SPictureRef(f"{MASK}{cid}"))

    def _place_character(self, obj, chain: Matrix, cx, alpha: float, clips: list[SClip], level: int) -> None:
        tag = self.m_renderer.m_defs[obj.char_id]
        if tag.code in fr.SHAPES:
            self._shape(obj, tag, chain, cx, alpha, clips)
        elif tag.code in (fr.IMAGE, fr.ATLAS_IMAGE):
            image = fr.read_image(tag)
            size = (float(image.width), float(image.height))
            self._add("image", mul(self.m_base, _box_matrix(chain, 0, 0, TWIPS)), size, obj, cx, alpha, clips,
                      picture=SPictureRef(f"{IMAGE}{obj.char_id}", image.path))  # fmt: skip
        elif tag.code == fr.DEFINE_EDIT_TEXT:
            self._text(obj, fr.read_edit_text(tag), chain, cx, alpha, clips)
        elif tag.code == fr.DEFINE_SPRITE and level < MAX_LEVEL:
            self._m_trail.append((obj.char_id, obj.name or ""))
            self.place_objects(first_objects(tag.children or []), chain, cx, alpha, level + 1, tuple(clips))
            self._m_trail.pop()

    def _shape(self, obj, tag, chain: Matrix, cx, alpha: float, clips: list[SClip]) -> None:
        left, right, top, bottom = feushape.read_shape(tag).bounds
        size = ((right - left) / TWIPS, (bottom - top) / TWIPS)
        if min(size) <= 0:
            return
        self._add("image", mul(self.m_base, _box_matrix(chain, left, top, TWIPS)), size, obj, cx, alpha, clips,
                  picture=SPictureRef(f"{SHAPE}{obj.char_id}"))  # fmt: skip

    def _text(self, obj, edit_text: fr.SEditText, chain: Matrix, cx, alpha: float, clips: list[SClip]) -> None:
        if not edit_text.text:
            return
        left, right, top, bottom = edit_text.bounds
        size = ((right - left) / TWIPS, (bottom - top) / TWIPS)
        red, green, blue, opacity = uirender.tint(cx, edit_text.color or (0, 0, 0, 255))
        font = self.m_renderer.m_fonts.get(edit_text.font_id) if edit_text.font_id is not None else None
        text = feutext.plain(edit_text.text) if edit_text.flags & fr.EDIT_HTML else edit_text.text
        style = STextStyle(
            size=(edit_text.height or 240) / TWIPS, color=(red, green, blue),
            align=ALIGNS.get(edit_text.layout[0] if edit_text.layout else 0, EAlign.LEFT),
            is_wrapping=bool(edit_text.flags & fr.EDIT_WORD_WRAP), font=font.name if font else None,
            is_html=bool(edit_text.flags & fr.EDIT_HTML),
        )  # fmt: skip
        self._add("text", mul(self.m_base, _box_matrix(chain, left, top, TWIPS)), size, obj, SAME,
                         alpha * opacity / 255, clips, text=text, style=style)  # fmt: skip

    def _add(self, kind: str, matrix: Matrix, size: tuple[float, float], obj, cx, alpha: float, clips: list[SClip],
             **more) -> SDrawItem:  # fmt: skip
        effects = {} if cx == SAME else {CX: {"multipliers": cx.multipliers, "offsets": cx.offsets}}
        item = SDrawItem(kind, matrix, size, alpha=alpha, blend=BLENDS.get(obj.blend, EBlend.NORMAL),
                         clips=list(clips), effects=effects, owner=obj.depth, **more)  # fmt: skip
        self.m_frame.boxes[len(self.m_frame.items)] = SBox(matrix, size)
        self.m_trails.append(tuple(self._m_trail))
        self.m_frame.items.append(item)
        return item


def place_trailed(
    movie: SMovie, frame_number: int = 1, renderer: uirender.CRenderer | None = None
) -> tuple[SFrame, list[tuple[tuple[int, str], ...]]]:
    """``place``, and for each item of the frame the sprites around it as (character id, instance name), outermost first."""
    renderer = renderer or uirender.CRenderer(movie)
    min_x, max_x, min_y, max_y = movie.stage
    placer = CFramePlacer(renderer, (min_x, min_y))
    timeline = feutimeline.frames(movie.tags)
    shown = timeline[max(1, min(frame_number, len(timeline))) - 1].objects if timeline else first_objects(movie.tags)
    placer.place_objects(shown, (1.0, 0.0, 0.0, 1.0, 0.0, 0.0), SAME, 1.0, 0)
    out = replace(placer.m_frame, size=((max_x - min_x) / TWIPS, (max_y - min_y) / TWIPS))
    out.notes.extend(sorted(placer.m_unsupported))
    return out, placer.m_trails


def place(movie: SMovie, frame_number: int = 1, renderer: uirender.CRenderer | None = None) -> SFrame:
    """The main timeline at ``frame_number`` (1-based; past the last, the last) as a draw list in the stage's pixels.
    ``renderer`` is the reader's (it keeps what it decoded); a frame of no objects is an empty frame of the stage's
    size. ``CFeuError`` for a timeline that moves a depth while it is empty."""
    return place_trailed(movie, frame_number, renderer)[0]

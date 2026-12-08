"""2070's backgrounds as draw items: the state a widget's state shows, the tiles laid out by their flags, one item
per drawn quad, and the cross-fade of ``BLEND_BKG``.

Start at ``tile_items`` (a state of a background over a rectangle) after ``shown_look`` (which state); ``cut_items``
crops items to a rectangle. The rules are in docs/ui/old-gui-engine.md §1.5.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace

from ..uicore.matrices import Rect
from .color2070 import SPaint
from .files import SLook, STile

REPEAT_X, REPEAT_Y, STRETCH_X, STRETCH_Y, FLIP_Y, MIRROR_X, HIDDEN = 1, 2, 4, 64, 8, 16, 32
SCALES_TILES = 4  # a state's flag: every tile scales by the widget's size over the state's design size
REST = ("Normal", "EmptyLayout", "FR_Background", "PB_Background", "DZ_Background")  # shown before any state change
BLEND_MS = 300.0
BLENDING = ({"normal", "normal+mouseover"}, {"checked", "checked+mouseover"})
MAX_REPEATS = 1024  # a damaged tile of a few pixels must not make millions of quads
PLAIN = SPaint()


@dataclass(frozen=True)
class SWedge:
    """The part of the screen between two angles about a point: 0 points up, they run clockwise."""

    centre: tuple[float, float]
    start_deg: float
    end_deg: float


@dataclass(frozen=True)
class SItem:
    """One quad: a rectangle of an atlas drawn over a rectangle of the screen."""

    atlas: str
    source: Rect  # in the atlas's pixels; ``y`` below 0: ``x`` is a cell number of ``width`` x ``height``
    target: Rect
    paint: SPaint = SPaint()
    is_flipped_x: bool = False
    is_flipped_y: bool = False
    is_unclipped: bool = False  # drawn past the parent's clip (an icon with ``ICONCLIP`` 0)
    wedge: SWedge | None = None  # a circular bar's fill: cut to this part


def state_name(state: str, kind: str, is_toggle: bool = False, is_disabled: bool = False) -> str:
    """The state name a widget of ``kind`` asks its background for, when the preview shows ``state``: a button its
    eight, a label ``Normal`` or ``Normal+Disabled``, any other widget ``Normal``."""
    parts = state.split("+")
    base = "Checked" if parts[0] == "Checked" and is_toggle and kind == "BUTTON" else "Normal"
    extra = parts[1] if len(parts) > 1 else ""
    if is_disabled or extra == "Disabled":
        extra = "Disabled"
    if kind != "BUTTON" and not (kind == "LABEL" and extra == "Disabled"):
        extra = ""
    return f"{base}+{extra}" if extra else base


def _named(looks: Mapping[str, SLook], name: str) -> SLook | None:
    wanted = name.lower()
    return next((look for key, look in looks.items() if key.lower() == wanted), None)


def rest_state(looks: Mapping[str, SLook]) -> SLook | None:
    """The state a background shows before any state change."""
    for name in REST:
        found = _named(looks, name)
        if found is not None:
            return found
    return next(iter(looks.values()), None)


def shown_look(looks: Mapping[str, SLook], wanted: str, last: SLook | None = None) -> SLook | None:
    """The state drawn for ``wanted``: a state the background lacks changes nothing, so the picture shown last stays.
    Without ``last``, [I] the widget is taken to have come from its rest: ``Checked`` for a checked state."""
    found = _named(looks, wanted)
    if found is not None:
        return found
    if wanted.lower() == "checked" and _named(looks, "Checked") is None and last is None:
        # [E] a state the background lacks keeps the picture shown last; [I] a checked button was last hovered, as it
        # was clicked
        over = _named(looks, "Normal+MouseOver")
        if over is not None:
            return over
    if last is not None:
        return last
    if wanted.lower().startswith("checked+"):
        checked = _named(looks, "Checked")
        if checked is not None:
            return checked
    return rest_state(looks)


def _sizes(tiles: list[STile | None], total: float, flags: int, axis: int) -> list[float]:
    """One row's widths (``axis`` 0) or one column's heights: fixed tiles keep their size, the stretched and repeated
    ones share what is left."""
    fixed = [0.0 if tile is None else float((tile.w, tile.h)[axis]) for tile in tiles]
    flexible = [
        index for index, tile in enumerate(tiles) if tile is not None and _is_flexible(tile, flags, axis)
    ]  # fmt: skip
    if not flexible:
        return fixed
    left = max(0.0, total - sum(size for index, size in enumerate(fixed) if index not in flexible))
    for index in flexible:
        fixed[index] = left / len(flexible)
    return fixed


def _is_flexible(tile: STile, flags: int, axis: int) -> bool:
    # ``stretch_x`` / ``_y`` also carry a ``.bg2`` grid's rule, whose tiles store no flags
    return bool(tile.flags & flags) or (tile.is_stretched_x if axis == 0 else tile.is_stretched_y)


def tile_cells(look: SLook, width_px: float, height_px: float) -> list[tuple[STile, Rect]]:
    """Each tile of a state with the rectangle it takes, from the widget's top left: widths are shared per row,
    heights per column."""
    columns, rows = max(1, look.columns), max(1, look.rows)
    grid = [look.tiles[index] if index < len(look.tiles) else None for index in range(columns * rows)]
    widths = [
        _sizes(grid[row * columns : (row + 1) * columns], width_px, REPEAT_X | STRETCH_X, 0) for row in range(rows)
    ]
    heights = [_sizes(grid[column::columns], height_px, REPEAT_Y | STRETCH_Y, 1) for column in range(columns)]
    out, tops = [], [0.0] * columns
    for row in range(rows):
        left = 0.0
        for column in range(columns):
            tile = grid[row * columns + column]
            cell = (left, tops[column], widths[row][column], heights[column][row])
            if tile is not None:
                out.append((tile, cell))
            left += cell[2]
            tops[column] += cell[3]
    return out


def design_size(look: SLook) -> tuple[float, float]:
    """[I] A state's design size: its grid at the tiles' own sizes (the compiled field is not in the ``.bkg``)."""
    cells = tile_cells(replace(look, tiles=tuple(replace(t, flags=0, is_stretched_x=False, is_stretched_y=False) for t in look.tiles)), 0, 0)  # fmt: skip
    return (
        max((x + width for _, (x, _y, width, _h) in cells), default=0.0),
        max((y + height for _, (_x, y, _w, height) in cells), default=0.0),
    )


def _quads(tile: STile, cell: Rect, scale: tuple[float, float]) -> list[tuple[Rect, Rect]]:
    """The (source, target) pairs of one tile over its cell: one when stretched, one per repeat when repeated, the
    last repeat cut."""
    x, y, width, height = cell
    source = (float(tile.x), float(tile.y), float(tile.w), float(tile.h))
    step_x = tile.w * scale[0] if tile.flags & REPEAT_X else width
    step_y = tile.h * scale[1] if tile.flags & REPEAT_Y else height
    if step_x <= 0 or step_y <= 0 or width <= 0 or height <= 0:
        return []
    out: list[tuple[Rect, Rect]] = []
    top = 0.0
    while top < height - 1e-6 and len(out) < MAX_REPEATS:
        left = 0.0
        while left < width - 1e-6 and len(out) < MAX_REPEATS:
            part_x, part_y = min(1.0, (width - left) / step_x), min(1.0, (height - top) / step_y)
            out.append(
                (
                    (source[0], source[1], source[2] * part_x, source[3] * part_y),
                    (x + left, y + top, step_x * part_x, step_y * part_y),
                )
            )
            left += step_x
        top += step_y
    return out


def tile_items(look: SLook | None, rect: Rect, paint: SPaint = PLAIN) -> list[SItem]:
    """The quads of a state over ``rect``; a tile flagged 32 takes its place and draws nothing, 8 flips the picture
    upside down, 16 mirrors it."""
    if look is None:
        return []
    x, y, width, height = rect
    scale = (1.0, 1.0)
    if look.flags & SCALES_TILES:
        design_width, design_height = design_size(look)
        if design_width > 0 and design_height > 0:
            scale = (width / design_width, height / design_height)
    cells = tile_cells(look, width / scale[0], height / scale[1])
    out = []
    for tile, (cell_x, cell_y, cell_width, cell_height) in cells:
        if tile.flags & HIDDEN or not tile.atlas or tile.w <= 0 or tile.h <= 0:
            continue
        cell = (x + cell_x * scale[0], y + cell_y * scale[1], cell_width * scale[0], cell_height * scale[1])
        for source, target in _quads(tile, cell, scale):
            out.append(SItem(tile.atlas, source, target, paint, bool(tile.flags & MIRROR_X), bool(tile.flags & FLIP_Y)))
    return out


def cut_items(items: list[SItem], clip: Rect) -> list[SItem]:
    """Items cut to ``clip`` with their sources cut to match, as the game cuts a quad's texture coordinates."""
    out = []
    for item in items:
        x, y, width, height = item.target
        left, top = max(x, clip[0]), max(y, clip[1])
        right, bottom = min(x + width, clip[0] + clip[2]), min(y + height, clip[1] + clip[3])
        if right <= left or bottom <= top:
            continue
        source_x, source_y, source_width, source_height = item.source
        near_x, far_x = (left - x) / width, (x + width - right) / width
        near_y, far_y = (top - y) / height, (y + height - bottom) / height
        start_x = far_x if item.is_flipped_x else near_x  # a mirrored quad reads its source from the other end
        start_y = far_y if item.is_flipped_y else near_y
        source = item.source
        if source_y >= 0:  # a numbered cell is cut by whoever knows the atlas's width
            source = (
                source_x + source_width * start_x,
                source_y + source_height * start_y,
                source_width * (1.0 - near_x - far_x),
                source_height * (1.0 - near_y - far_y),
            )
        out.append(replace(item, source=source, target=(left, top, right - left, bottom - top)))
    return out


def blends(old_state: str, new_state: str) -> bool:
    """Whether ``BLEND_BKG`` cross-fades this change: between rest and hover, checked or not, either way."""
    return {old_state.lower(), new_state.lower()} in BLENDING


def old_alpha(elapsed_ms: float) -> float:
    """The alpha of the old picture, drawn over the new one, ``elapsed_ms`` into a cross-fade."""
    return max(0.0, min(1.0, 1.0 - elapsed_ms / BLEND_MS))


def reversed_start(elapsed_ms: float) -> float:
    """Where a fade starts that turns a running one round: reflected, so it goes on from the same point."""
    return BLEND_MS - max(0.0, min(BLEND_MS, elapsed_ms))

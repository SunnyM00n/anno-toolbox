"""Tables of 2070's rich text: rows, cells, column widths, the spacing between cells and the cells' and the table's
background pictures (``richlayout``'s ``block`` hands a ``display: table`` here).

``lay_table(layout, element, style, ancestors, width)`` is the entry. The engine's own table rules are not read
(docs/ui/old-gui-engine.md, question 7): the widths follow CSS 2's automatic table layout [I], ``rowspan`` is not
built (a cell takes one row), a cell is centred in its row unless it says otherwise [I].
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from . import richstyle
from .richbox import SLaid, SRichBox, backdrop, content_width
from .richmarkup import SElement
from .richstyle import SComputed
from .richtext import Step

if TYPE_CHECKING:
    from .richlayout import CRichLayout

ROW_GROUPS = frozenset({"table-row-group", "table-header-group", "table-footer-group"})


@dataclass
class _SCell:
    element: SElement
    style: SComputed
    column: int
    span: int
    ancestors: tuple[Step, ...]

    @property
    def outside(self) -> float:
        return self.style.padding[1] + self.style.padding[3]


def _rows(layout: CRichLayout, table: SElement, style: SComputed, ancestors: tuple[Step, ...]) -> list[list[_SCell]]:
    """The table's rows (directly or in row groups) and their cells, each cell's column counted over the spans; a
    cell's padding from the sheet, else the table's ``cellpadding``."""
    padding = richstyle.length(table.attrs.get("cellpadding"), style.cell)
    inside = (*ancestors, table.step)
    rows: list[list[_SCell]] = []

    def row(element: SElement, row_style: SComputed, path: tuple[Step, ...]) -> None:
        cells, column = [], 0
        for child in element.children:
            if not isinstance(child, SElement):
                continue
            cell_style = layout.style(child, row_style, path)
            if cell_style.display != "table-cell" and child.name not in ("td", "th"):
                continue
            if padding is not None and cell_style.padding == (0.0,) * 4:
                cell_style = replace(cell_style, padding=(padding,) * 4)
            span = max(1, int(richstyle.length(child.attrs.get("colspan"), 0.0) or 1))
            cells.append(_SCell(child, cell_style, column, span, path))
            column += span
        rows.append(cells)

    def walk(element: SElement, element_style: SComputed, path: tuple[Step, ...]) -> None:
        for child in element.children:
            if not isinstance(child, SElement):
                continue
            child_style = layout.style(child, element_style, path)
            if child_style.display == "table-row" or child.name == "tr":
                row(child, child_style, (*path, child.step))
            elif child_style.display in ROW_GROUPS:
                walk(child, child_style, (*path, child.step))

    walk(table, style, inside)
    return rows


def _declared(table: SElement, count: int, style: SComputed) -> list[tuple[float | None, float | None]]:
    """The ``<col width>`` of each column (in a ``colgroup`` or not): pixels or a share."""
    found: list[tuple[float | None, float | None]] = []
    for element in table.walk():
        if element.name == "col":
            width = element.attrs.get("width")
            found += [(richstyle.length(width, style.cell), richstyle.share(width))] * max(
                1, int(richstyle.length(element.attrs.get("span"), 0.0) or 1)
            )
    return (found + [(None, None)] * count)[:count]


def _column_limits(layout: CRichLayout, rows: list[list[_SCell]], count: int) -> tuple[list[float], list[float]]:
    """Each column's narrowest width (its widest word or box) and its widest (its content on one line), padding
    included; a cell's own ``width`` holds its column at least that wide."""
    lows, highs = [0.0] * count, [0.0] * count
    for cells in rows:
        for cell in cells:
            path = (*cell.ancestors, cell.element.step)
            low = layout.flow(cell.element.children, cell.style, path, 0.0).width + cell.outside
            high = layout.flow(cell.element.children, cell.style, path, None).width + cell.outside
            if cell.style.width is not None:
                low = high = max(low, cell.style.width + cell.outside)
            columns = range(cell.column, min(count, cell.column + cell.span))
            if cell.span == 1:
                lows[cell.column], highs[cell.column] = max(lows[cell.column], low), max(highs[cell.column], high)
                continue
            for limits, need in ((lows, low), (highs, high)):
                missing = need - sum(limits[k] for k in columns)
                for k in columns:
                    limits[k] += max(0.0, missing) / len(columns)
    return lows, highs


def column_widths(lows: list[float], highs: list[float], target: float, is_fixed: bool) -> list[float]:
    """Column widths for a table whose columns share ``target``: each its widest where they all fit (a table of a
    set width shares what is left by their widths), else its narrowest and a share of what is left by how much it
    would grow, else its narrowest [I: CSS 2's automatic layout]."""
    if sum(highs) <= target:
        extra = target - sum(highs) if is_fixed else 0.0
        total = sum(highs)
        if not total:
            return [extra / max(1, len(highs))] * len(highs)
        return [high + extra * high / total for high in highs]
    if sum(lows) >= target:
        return list(lows)
    room, growth = target - sum(lows), sum(high - low for low, high in zip(lows, highs, strict=True))
    return [low + room * (high - low) / growth if growth else low for low, high in zip(lows, highs, strict=True)]


def lay_table(layout: CRichLayout, element: SElement, style: SComputed, ancestors: tuple[Step, ...],
              width: float | None) -> SLaid:  # fmt: skip
    """A table as a block: its margins and padding, ``border-spacing`` (or ``cellspacing``) around every cell, its
    columns (``column_widths``; a ``<col>``'s width wins), its rows as high as their tallest cell, its own and its
    cells' backgrounds behind them."""
    rows = _rows(layout, element, style, ancestors)
    count = max((cells[-1].column + cells[-1].span for cells in rows if cells), default=0)
    spacing = richstyle.length(element.attrs.get("cellspacing"), style.cell)
    spacing = style.spacing if spacing is None else spacing
    top, right, bottom, left = style.margin
    pad_top, pad_right, pad_bottom, pad_left = style.padding
    lows, highs = _column_limits(layout, rows, count)
    outside = right + left + pad_right + pad_left + spacing * (count + 1)
    own = content_width(style, width, outside) if (style.width or style.share) else None
    target = own if own is not None else min(sum(highs), width - outside) if width is not None else sum(highs)
    declared = _declared(element, count, style)
    for k, (pixels, part) in enumerate(declared):
        if pixels is not None or part is not None:
            lows[k] = highs[k] = max(lows[k], pixels if pixels is not None else (part or 0.0) * target)
    widths = column_widths(lows, highs, max(0.0, target), own is not None)
    lefts = [left + pad_left + spacing * (k + 1) + sum(widths[:k]) for k in range(count)]
    out = SLaid(0.0, 0.0)
    y = top + pad_top + spacing
    for cells in rows:
        y += _row(layout, cells, widths, lefts, spacing, y, out) + spacing
    box = (left, top, sum(widths) + spacing * (count + 1) + pad_left + pad_right, y - top + pad_bottom)
    out.items[:0] = backdrop(style, box)
    out.boxes.insert(0, SRichBox("table", element.name, box))
    out.width, out.height = left + box[2] + right, top + box[3] + bottom
    return out


def _row(layout: CRichLayout, cells: list[_SCell], widths: list[float], lefts: list[float], spacing: float,
         y: float, out: SLaid) -> float:  # fmt: skip
    """One row's cells laid at their columns' widths into ``out``; the row's height."""
    laid = []
    for cell in cells:
        columns = range(cell.column, min(len(widths), cell.column + cell.span))
        width = sum(widths[k] for k in columns) + spacing * (len(columns) - 1)
        path = (*cell.ancestors, cell.element.step)
        content = layout.flow(cell.element.children, cell.style, path, max(0.0, width - cell.outside))
        height = cell.style.height if cell.style.height is not None else content.height
        laid.append((cell, width, content, height + cell.style.padding[0] + cell.style.padding[2]))
    tallest = max((height for *_rest, height in laid), default=0.0)
    for cell, width, content, height in laid:
        x = lefts[cell.column] if cell.column < len(lefts) else 0.0
        box = (x, y, width, tallest)
        shift = {"top": 0.0, "bottom": tallest - height}.get(cell.style.valign, (tallest - height) / 2)
        out.items += backdrop(cell.style, box)
        out.items += content.moved(x + cell.style.padding[3], y + cell.style.padding[0] + shift).items
        out.boxes += [SRichBox("cell", cell.element.name, box),
                      *content.moved(x + cell.style.padding[3], y + cell.style.padding[0] + shift).boxes]  # fmt: skip
    return tallest

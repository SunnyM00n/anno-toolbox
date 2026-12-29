"""The info tip and the list of sounds heard, drawn over the UI preview (Qt).

``CTipView`` keeps the tip on show (``uiengine.infotips.SShown``) and draws it as a card of rows (headline, paragraphs,
label and value lines, rules) beside the area it hangs on (``uiengine.infotipplace``) or at the pointer;
``paint_heard`` draws the recent sounds; ``install`` gives a window its design view switch.
The look (a dark blue card, light text) is the preview's own [I]: the game's tip scene draws with pictures and styles
of its own. docs/apps/ui-editor.md "Info tips and sounds in Play mode".
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen

from ..infra.i18n import tr, trn
from ..suite.widgets import widgets
from ..uiengine import infotipplace
from ..uiengine.components import interactions, tipshow
from ..uiengine.infotips import SCard, SRow, SShown
from ..uiengine.layout import apply

CARD, EDGE, TEXT, DIM = QColor(24, 36, 52, 240), QColor(110, 150, 190), QColor(202, 219, 235), QColor(150, 170, 190)
WRAP_PX, PAD_PX, GAP_PX, VALUE_GAP_PX = 380, 10, 8, 16
# row style -> (point size added to the preview's font, bold, italic, dim)
FONTS = {"headline": (4.0, True, False, False), "subheader": (1.0, True, False, False), "subline": (0.0, False, False, True),
         "paragraph": (0.0, False, False, False), "fluff": (0.0, False, True, True), "value": (0.0, False, False, False)}  # fmt: skip


def _font(base: QFont, style: str) -> QFont:
    extra, is_bold, is_italic, _is_dim = FONTS.get(style, FONTS["paragraph"])
    font = QFont(base)
    font.setPointSizeF(max(6.0, base.pointSizeF() + extra))
    font.setBold(is_bold)
    font.setItalic(is_italic)
    return font


def _height(base: QFont, row: SRow) -> float:
    """How tall a row stands in the card."""
    if row.style == "gap":
        return GAP_PX
    if row.style == "line":
        return 5.0
    metrics = QFontMetrics(_font(base, row.style))
    if row.style == "value":
        return float(metrics.height())
    return float(
        metrics.boundingRect(QRectF(0, 0, WRAP_PX, 2000).toRect(), int(Qt.TextFlag.TextWordWrap), row.text).height()
    )


def _rows_of(card: SCard) -> tuple[SRow, ...]:
    """The card's rows and, last, the lines that say how many values the data could not fill and how many elements
    have a condition the preview does not check."""
    notes = (
        *((SRow("subline", trn("ui.tip_held_back", card.held_back)),) if card.held_back else ()),
        *((SRow("subline", trn("ui.tip_unchecked", card.unchecked)),) if card.unchecked else ()),
    )
    return (*card.rows, *notes)


def size_of(base: QFont, card: SCard) -> tuple[float, float]:
    """The card's width and height in pixels: the wrap width (at least the balancing asset's minimum width) and the
    rows' heights plus the footer lines."""
    return max(WRAP_PX + 2 * PAD_PX, card.min_width), sum(_height(base, row) for row in _rows_of(card)) + 2 * PAD_PX


def draw_card(painter: QPainter, card: SCard, at: tuple[float, float]) -> None:
    """The card with its top left at ``at`` (widget pixels)."""
    base = painter.font()
    width, height = size_of(base, card)
    box = QRectF(at[0], at[1], width, height)
    painter.setPen(QPen(EDGE))
    painter.setBrush(CARD)
    painter.drawRect(box)
    y = box.top() + PAD_PX
    for row in _rows_of(card):
        rows_height = _height(base, row)
        area = QRectF(box.left() + PAD_PX, y, WRAP_PX, rows_height)
        if row.style == "line":
            painter.setPen(QPen(DIM, 1))
            painter.drawLine(QPointF(area.left(), y + 2.5), QPointF(area.right(), y + 2.5))
        elif row.style != "gap":
            painter.setFont(_font(base, row.style))
            painter.setPen(DIM if FONTS.get(row.style, FONTS["paragraph"])[3] else TEXT)
            if row.style == "value":
                painter.drawText(area, int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), row.text)
                painter.drawText(area, int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter), row.value)
            else:
                painter.drawText(area, int(Qt.TextFlag.TextWordWrap), row.text)
        y += rows_height
    painter.setFont(base)


class CTipView:
    """The info tip a resting pointer shows over the preview."""

    def __init__(self) -> None:
        self.m_shown: SShown | None = None
        self.m_pointer = QPointF()  # widget pixels

    def set(self, shown: SShown | None, pointer: QPointF) -> None:
        """Show ``shown`` for a pointer at ``pointer`` (widget pixels); None takes the tip down."""
        self.m_shown, self.m_pointer = shown, pointer

    def clear(self) -> bool:
        """Take the tip down; True when one was up."""
        was_up = self.m_shown is not None
        self.m_shown = None
        return was_up

    def text(self) -> str:
        """The tip as plain lines (what a test or the status bar reads)."""
        return self.m_shown.card.plain() if self.m_shown is not None else ""

    def paint(self, painter: QPainter, preview) -> None:
        """Draw the tip (the painter without a transform: widget pixels); ``preview`` gives its offset, zoom and size."""
        if self.m_shown is None:
            return
        width, height = size_of(painter.font(), self.m_shown.card)
        request, bounds = self.m_shown.request, (float(preview.width()), float(preview.height()))
        if request is None or request.is_at_pointer:
            named = request.tip_alignment if request is not None else ""
            at = infotipplace.position(
                (0, 0, 0, 0), (width, height), "", named, bounds, (self.m_pointer.x(), self.m_pointer.y())
            )
        else:
            corners = [apply((preview.m_zoom, 0.0, 0.0, preview.m_zoom, preview.m_offset.x(), preview.m_offset.y()), x, y)
                       for x, y in ((request.area[0], request.area[1]), (request.area[2], request.area[3]))]  # fmt: skip
            area = (corners[0][0], corners[0][1], corners[1][0], corners[1][1])
            at = infotipplace.position(area, (width, height), request.area_alignment, request.tip_alignment, bounds)
        draw_card(painter, self.m_shown.card, at)


def install(window, view_menu, app: str) -> None:
    """The window's info tip: View > Zoom and tools > Show the info tip of the selected element (kept, off by default; the design view's
    way to see a tip, redrawn when the selection changes)."""
    window.design_tip = CTipView()
    window.preview.m_design_tip = window.design_tip
    window.preview.m_on_select = lambda: refresh(window)
    window.tip_action = widgets.kept_switch(
        window,
        view_menu,
        tr("ui.show_info_tip"),
        lambda: refresh(window),
        (app, "info_tip"),
        is_checked_by_default=False,
    )


def refresh(window) -> None:
    """Put the info tip of the selected element up, or take it down: the tip its widget (or its area) asks for, shown
    beside its box as the game would; nothing while Play mode is on (the resting pointer shows tips there)."""
    action, selected, frame = getattr(window, "tip_action", None), window.m_selected, window.m_frame
    if getattr(window, "design_tip", None) is None:  # the window is still being built
        return
    shown, at = None, QPointF()
    if (
        action is not None
        and action.isChecked()
        and selected is not None
        and frame is not None
        and window.m_ctx is not None
    ):
        hits = [hit for hit in frame.hits if hit.element.node is selected.node]
        shown = tipshow.shown_tip(window.m_ctx, frame, interactions.SSession(), hits[-1:])
        if hits:
            preview, (x, y) = window.preview, apply(hits[-1].matrix, hits[-1].size[0] / 2, hits[-1].size[1] / 2)
            at = QPointF(preview.m_offset.x() + x * preview.m_zoom, preview.m_offset.y() + y * preview.m_zoom)
    window.design_tip.set(shown, at)
    window.preview.update()


def paint_heard(painter: QPainter, heard: list, bounds: tuple[float, float]) -> None:
    """The sounds heard (``sound.SSoundEvent``s, the newest last) as a list in the preview's bottom left corner."""
    if not heard:
        return
    base = painter.font()
    lines = [tr("ui.play_sounds_heard"), *(event.line() for event in heard)]
    metrics = QFontMetrics(base)
    width = max(metrics.horizontalAdvance(line) for line in lines) + 2 * PAD_PX
    height = metrics.height() * len(lines) + 2 * PAD_PX
    box = QRectF(PAD_PX, bounds[1] - height - PAD_PX, width, height)
    painter.setPen(QPen(EDGE))
    painter.setBrush(CARD)
    painter.drawRect(box)
    for number, line in enumerate(lines):
        painter.setPen(DIM if number == 0 else TEXT)
        painter.drawText(
            QPointF(box.left() + PAD_PX, box.top() + PAD_PX + metrics.ascent() + number * metrics.height()), line
        )

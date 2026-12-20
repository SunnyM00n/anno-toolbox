"""The old interface in a window page (Qt): a list of the game's dialogs, templates and backgrounds, the dialog drawn
with its backgrounds and texts, and an inspector for the widget under the cursor. Read only.

``COldGuiPage(tree)`` is the widget; ``COldGuiPage.open(path)`` shows a file of the game. The placing is ``scene``, the files
``files``; docs/ui/old-gui.md says what the preview draws and what it leaves out.
"""

from __future__ import annotations

import math
import threading
from collections.abc import Mapping
from dataclasses import replace

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QImage,
    QLinearGradient,
    QPainter,
    QPen,
    QTransform,
)
from PySide6.QtWidgets import (
    QComboBox,
    QHeaderView,
    QLineEdit,
    QSplitter,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..infra.i18n import tr
from ..models.textures import ddsdecode
from ..suite import gamefonts
from ..suite.background import CBackground
from ..uicore import boxcompare, pixelcompare
from ..uicore.drawlist import SDrawItem, SFrame
from ..uicore.framerules import SFrameFinding
from ..uicore.lrucache import CLru
from ..uiedit.canvas import CPainterCanvas, draw
from ..uimodel.edit import EEditOp, SEdit
from . import (
    backgrounds,
    checks2070,
    color2070,
    drawing2070,
    elementpane,
    inspectrows2070,
    labeltext,
    pages2070,
    pictures2070,
    placed,
    placeframe,
    placing,
    richtext,
    scene,
    scroll2070,
    scrollbars2070,
    stagetext2070,
    staleedit,
    tilt2070,
)
from . import files as oldfiles
from .docfacade import COldDocument
from .fontfaces import COldMetrics
from .gui2070 import REFERENCE_SIZE
from .guiedit2070 import SGuiEdit
from .guiverify2070 import expected_file
from .playview import CPlayDriver
from .richlayout import SResources

ROLE = Qt.ItemDataRole.UserRole
BLUR_DIM = 110  # [I] the darkening (alpha of 255) a full blur panel stands for: the stage cannot blur what is behind
PLACEHOLDER_FONTS = {"SuperFont", "Small Caps Login", "UseStyleSetting"}  # in the font table with no family (fonts.md)
STAGE = QColor(34, 36, 40)


def scaled(rect: QRectF, image: QImage, original_px: tuple[int, int]) -> QRectF:
    """``rect``, counted in the pixels of the game's picture, in those of ``image`` (larger when a replaced texture
    was read; docs/texture-intake.md)."""
    if not all(original_px):
        return rect
    ratio_x, ratio_y = image.width() / original_px[0], image.height() / original_px[1]
    return QRectF(rect.x() * ratio_x, rect.y() * ratio_y, rect.width() * ratio_x, rect.height() * ratio_y)


def snapped_top(transform: QTransform, top: float) -> float:
    """A text run's top snapped once to a screen pixel, as the game's texture font does at the draw (the alignment's
    shift stays unrounded until here); the gradient band then runs over the font's cell from this top [R]."""
    device = transform.map(QPointF(0.0, top)).y()
    inverse, is_invertible = transform.inverted()
    if not is_invertible:
        return top
    return inverse.map(QPointF(0.0, float(math.floor(device + 0.5)))).y()


def entry_transform(entry: placed.SPlaced) -> QTransform:
    """A placed widget's own and ancestors' scale and rotation, then its effect panels' tilt (``tilt2070``)."""
    affine = QTransform(*entry.matrix)
    if entry.projection is None:
        return affine
    return affine * QTransform(*tilt2070.qt_order(entry.projection))


def cut(image: QImage, tile: oldfiles.STile, original_px: tuple[int, int]) -> QRectF | None:
    """The rectangle of ``image`` a tile shows: its own, or (a ``.bg2`` icon) the cell its number names; the tile
    counts in the pixels of the game's picture, of ``original_px``."""
    if tile.w <= 0 or tile.h <= 0:
        return None
    if tile.y >= 0:
        return scaled(QRectF(tile.x, tile.y, tile.w, tile.h), image, original_px)
    per_row = max(1, original_px[0] // tile.w)
    cell = QRectF((tile.x % per_row) * tile.w, (tile.x // per_row) * tile.h, tile.w, tile.h)
    return scaled(cell, image, original_px)


class CAtlases:
    """The pictures the backgrounds cut their tiles from, decoded once (``missing`` the names no file was found for)."""

    def __init__(self, tree) -> None:
        self.m_tree, self._m_cache, self.m_missing = tree, {}, set()
        self._m_original_px: dict[str, tuple[int, int]] = {}  # a replaced picture's: the size of the game's file

    def size_of(self, path: str) -> tuple[int, int] | None:
        """The size of the game's picture in pixels, what its layout and rectangles count in; None without one."""
        image = self.get(path)
        if image is None:
            return None
        return self._m_original_px.get(oldfiles.stem(path)) or (image.width(), image.height())

    def get(self, path: str) -> QImage | None:
        stem = oldfiles.stem(path)
        if stem not in self._m_cache:
            self._m_cache[stem] = self._load(stem) if stem else None
            if self._m_cache[stem] is None and stem:
                self.m_missing.add(path)
        return self._m_cache[stem]

    def _load(self, stem: str) -> QImage | None:
        for candidate in (f"{stem}_0.dds", f"{stem}.dds", f"{stem}.tga", f"{stem}.png", f"{stem}.jpg"):
            if not self.m_tree.exists(candidate):
                continue
            data = self.m_tree.read(candidate)
            if original_px := self.m_tree.original_size(candidate):
                self._m_original_px[stem] = original_px
            if candidate.endswith(".dds"):
                try:
                    rgba = ddsdecode.CDdsFile(data).level(0)
                except (ddsdecode.CUnsupportedDds, ValueError, IndexError):
                    continue
                height, width = rgba.shape[:2]
                return QImage(rgba.tobytes(), width, height, width * 4, QImage.Format.Format_RGBA8888).copy()
            image = QImage.fromData(data)
            if not image.isNull():
                return image
        return None


class CStage(QWidget):
    """Draws the open dialog scaled to fit; a click picks the widget under it."""

    picked = Signal(object)
    edit_asked = Signal(float, float)  # a double click, in the widget's pixels

    def mouseDoubleClickEvent(self, event) -> None:  # Qt's name
        self.edit_asked.emit(event.position().x(), event.position().y())

    def __init__(self, atlases: CAtlases) -> None:
        super().__init__()
        self.m_atlases, self.m_root = atlases, None
        self.m_selected: scene.SNode | None = None
        self.m_faces: dict[str, str] = {}  # a font file of the game -> the family it was loaded as (``COldGuiPage``)
        self.m_faces_lock = threading.Lock()  # ``m_faces`` and the page's font data: read off the window's thread too
        self.m_states: list[tuple[str, oldfiles.SLook]] = []  # a background shown on its own: its states
        self.m_screen: tuple[float, float] = REFERENCE_SIZE  # the space the dialog was placed in (``scene.SCREENS``)
        self.m_files: oldfiles.COldGui | None = None  # for the fonts and the icons inside texts
        self.m_state = "Normal"  # the state the widgets' pictures are drawn in (``scene.STATES``)
        self.m_text_scale = 1.0  # screen pixels per virtual pixel: the scale the game's fonts are made at
        self.m_is_layout_only = False  # only the widgets' own rectangles (``SPictures.frame``): a placement comparison
        self._m_text: labeltext.CLabelText | None = None  # the text layout of ``m_files`` (``text_layout``)
        self._m_is_bare = False  # the draw in progress leaves the outlines out (``draw_into``)
        self.m_play = None  # the Play mode driving the dialog (``playview.CPlayDriver``), None: the design view
        self.m_pages: pages2070.CPageStack | None = (
            None  # the page stack whose fade and blur the stage draws in Play mode
        )
        self._m_page_alpha = 1.0  # the page's fade, multiplied into every widget's opacity (``draw_into``)
        self._m_bar_looks: dict[str, Mapping[str, oldfiles.SLook]] = {}  # a bar template's background states
        self.m_pictures = drawing2070.COldPictures(atlases)  # what the shared backends draw with (``drawing``)
        self.m_drawing = drawing2070.drawing_of(self.paint_text)
        self._m_geometry = drawing2070.geometry_of(atlases)
        self._m_kept: tuple[CLru, CLru] | None = None  # the painter backend's picture caches, kept between paints
        self._m_entries: list[placed.SPlaced] = []  # the placed widgets of the frame drawn last (the outlines)
        self.setMinimumSize(320, 256)

    def set_root(self, root: scene.SNode | None) -> None:
        """Draw a placed dialog."""
        self.m_root = root
        self._m_bar_looks = {}

    @property
    def text_layout(self) -> labeltext.CLabelText:
        """The labels' text layout over the files' fonts and sheet (made again when the files or the scale change)."""
        metrics = self._m_text.m_layout.m_metrics if self._m_text is not None else None
        if metrics is None or metrics.m_files is not self.m_files or metrics.m_scale != self.m_text_scale:
            resources = SResources(self._icon_size, self.m_atlases.size_of, self._background_size)
            sheet = self.m_files.sheet if self.m_files is not None else richtext.CStyleSheet()
            self._m_text = labeltext.CLabelText(COldMetrics(self.m_files, self.m_text_scale), sheet, resources)
        return self._m_text  # type: ignore[return-value]

    def _icon_size(self, guid: str) -> tuple[float, float] | None:
        tile = self.m_files.icon(guid) if self.m_files is not None else None
        return (float(tile.w), float(tile.h)) if tile is not None else None

    def _background_size(self, path: str) -> tuple[float, float] | None:
        look = scene.rest_look(self.m_files, path) if self.m_files is not None else None
        return backgrounds.design_size(look) if look is not None else None

    def _scale(self) -> tuple[float, float, float]:
        width, height = self.m_screen
        zoom = min(self.width() / width, self.height() / height)
        return zoom, (self.width() - width * zoom) / 2, (self.height() - height * zoom) / 2

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        self.draw_into(painter)
        painter.end()

    def draw_into(self, painter: QPainter, is_bare: bool = False) -> None:
        """The open file onto ``painter``, scaled to the widget's size; ``is_bare`` leaves out the stage's own backdrop
        and the widgets' outlines, so only the dialog's pixels are drawn (a comparison with a screenshot)."""
        painter.save()
        if not is_bare:
            painter.fillRect(self.rect(), self.palette().window())
        zoom, offset_x, offset_y = self._scale()
        painter.translate(offset_x, offset_y)
        painter.scale(zoom, zoom)
        if not is_bare:
            painter.fillRect(QRectF(0, 0, *self.m_screen), STAGE)
        self._m_is_bare = is_bare
        if self.m_states:
            self._draw_frame(painter, self.states_frame())
            self._label_states(painter)
        elif self.m_root is not None:
            self._m_page_alpha = 1.0
            if self.m_play is not None and self.m_pages is not None:
                now_ms = self.m_play.m_now_ms()
                self._m_page_alpha = self.m_pages.fade(now_ms)
                dim = int(BLUR_DIM * self.m_pages.blur(now_ms))
                painter.fillRect(QRectF(0, 0, *self.m_screen), QColor(0, 0, 0, dim))  # the blur panel behind a sub page
            self._draw_frame(painter, self.frame())
            if not self._m_is_bare and self.m_play is None:
                self._outlines(painter)
            if self.m_play is not None:
                self.m_play.paint(painter)
        painter.restore()

    def _draw_frame(self, painter: QPainter, frame: SFrame) -> None:
        """A placed frame through the shared painter backend, with this page's pictures and drawing."""
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        canvas = CPainterCanvas(painter, self.m_drawing, self._m_kept)
        draw(frame, canvas, self.m_pictures, self.m_drawing, zoom=self._scale()[0])
        self._m_kept = canvas.kept

    def new_frame(self) -> placeframe.CFrameBuilder:
        return placeframe.CFrameBuilder(self.m_screen, self._m_geometry)

    def states_frame(self) -> SFrame:
        """One cell per state of a background, each filled at 360 x 200 (the state's own size when smaller)."""
        builder = self.new_frame()
        for i, (_name, look) in enumerate(self.m_states):
            x, y = 20 + (i % 3) * 400, 20 + (i // 3) * 240
            builder.quads(placeframe.SPlacing(), self._fill_items(look, (x, y, 360, 200)))
        return builder.frame()

    def _label_states(self, painter: QPainter) -> None:
        for i, (name, _look) in enumerate(self.m_states):
            painter.setPen(QColor(200, 200, 200))
            painter.drawText(QPointF(20 + (i % 3) * 400, 20 + (i // 3) * 240 + 216), name)

    def _fill_items(self, look: oldfiles.SLook | None, box: tuple[float, float, float, float]) -> list:
        """A background state over ``box``, with its own tint."""
        if look is None or self.m_files is None and look.tint is not None:
            return []
        paint = color2070.paint_of(self.m_files.color, {}, look.tint) if self.m_files else color2070.SPaint()
        return backgrounds.tile_items(look, box, paint)

    def draw_items(self, painter: QPainter, items: list[backgrounds.SItem]) -> None:
        """Quads in order: straight alpha over what is there, sampled linearly."""
        builder = self.new_frame()
        builder.quads(placeframe.SPlacing(), items)
        self._draw_frame(painter, builder.frame())

    def pictures_of(
        self, node: scene.SNode, is_disabled: bool = False, scale: tuple[float, float] = (1.0, 1.0)
    ) -> pictures2070.SPictures:
        """A placed widget's quads in the page's state, around its text; ``is_disabled`` by an ancestor, ``scale`` as
        the painter draws it. The painter applies the widget's alpha, matrix and clip."""
        if self.m_files is None:
            return pictures2070.SPictures()
        state = str(node.props.get("FILLSTATE") or self.m_state)  # a fill plan's own state for this widget
        look = self.m_play.look(node) if self.m_play is not None else None
        if look is not None:
            state = look.state
        subject = pictures2070.SSubject(node.kind, node.props, node.background, node.rect, placing.client(node), node.icon,
                                        state, scale=scale, is_disabled=is_disabled)  # fmt: skip
        size = self.m_atlases.size_of(str(node.props.get("PICTURE") or "")) if node.kind == "PICTUREBOX" else None
        sources = pictures2070.SPictureSources(self.m_files.background, self.m_files.color)
        if look is None:
            return pictures2070.widget_pictures(sources, subject, size)
        return pictures2070.widget_pictures(sources, subject, size, look.previous, look.elapsed_ms)

    def frame(self) -> SFrame:
        """The open dialog as a draw list: its widgets in draw order, each with its clip, matrix and alpha
        (``placed.frame_of``)."""
        disabled: set[scene.SNode] = set()  # the widgets below a disabled one
        entries = self._m_entries = placed.frame_of(self.m_root) if self.m_root is not None else []
        bars = {} if self.m_is_layout_only else scrollbars2070.due_after(entries, self._bars_of)
        builder = self.new_frame()
        for position, entry in enumerate(entries):
            self._place_bars(builder, bars.get(position, []))
            node = entry.node
            by_ancestor = node in disabled
            if pictures2070.is_disabled(node.props, by_ancestor):
                disabled.update(node.children)
            builder.box(entry)
            placing = self._placing(entry)
            pictures = self.pictures_of(node, by_ancestor, entry.scale)
            builder.quads(placing, pictures.frame if self.m_is_layout_only else pictures.under)
            if node.text and not self.m_is_layout_only:  # the text box is the client area, at least 1 x 1
                x, y, width, height = entry.client
                self._text(builder, placing, node, (x, y, max(1.0, width), max(1.0, height)))
            builder.quads(placing, [] if self.m_is_layout_only else pictures.over)
        self._place_bars(builder, bars.get(len(entries), []))
        return builder.frame()

    def _placing(self, entry: placed.SPlaced) -> placeframe.SPlacing:
        """The widget's placing with the page's fade in its alpha."""
        return replace(placeframe.placing_of(entry), alpha=entry.alpha * self._m_page_alpha)

    def _outlines(self, painter: QPainter) -> None:
        for entry in self._m_entries:
            painter.save()
            painter.setTransform(entry_transform(entry), True)
            self._outline(painter, entry.node, QRectF(*entry.rect))
            painter.restore()

    def _bars_of(self, node: scene.SNode) -> list[scrollbars2070.SBar]:
        """The bars a scroll box shows now: at its played position, else at 0."""
        if self.m_files is None or not scroll2070.is_scrolling(node):
            return []
        scroll = self.m_play.scroll(node) if self.m_play is not None else None
        looks = {bar: self._bar_looks(node, bar) for bar in scroll2070.AXES}
        return scrollbars2070.bars_of(
            scroll or scroll2070.CScroll(node), looks, not pictures2070.is_disabled(node.props)
        )

    def _bar_looks(self, node: scene.SNode, bar: str):
        name = scrollbars2070.template_name(node, bar)
        if name not in self._m_bar_looks:
            self._m_bar_looks[name] = scrollbars2070.looks_of(self.m_files, name)  # type: ignore[arg-type]
        return self._m_bar_looks[name]

    def _place_bars(
        self, builder: placeframe.CFrameBuilder, due: list[tuple[placed.SPlaced, scrollbars2070.SBar]]
    ) -> None:
        for entry, bar in due:
            builder.quads(self._placing(entry), scrollbars2070.items(bar))

    def _outline(self, painter: QPainter, node: scene.SNode, box: QRectF) -> None:
        """Every widget's outline, the picked one's stronger."""
        pen = QPen(QColor(255, 160, 40) if node is self.m_selected else QColor(110, 150, 190, 90))
        pen.setCosmetic(True)
        pen.setWidthF(2.0 if node is self.m_selected else 1.0)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(box)

    def _text(self, builder: placeframe.CFrameBuilder, placing: placeframe.SPlacing, node: scene.SNode,
              box: tuple[float, float, float, float]) -> None:  # fmt: skip
        """A widget's text laid out by the engine (``labeltext``) in its text box, placed item by item."""
        look = labeltext.SLabelFont(node.font, node.text_color, node.selector)
        setting = labeltext.setting_of(node.props)
        laid = self.text_layout.lay(node.text, look, setting, (box[2], box[3]))
        builder.text(placing, laid.items, (box[0], box[1]), self._text_hooks())
        note = checks2070.overflow_note(node.text, laid.width, box[2], setting.is_wrapping, setting.has_dots)
        if note is not None:
            builder.note(note)

    def _text_hooks(self) -> placeframe.STextHooks:
        def background(name: str, rect) -> list:
            look = scene.rest_look(self.m_files, name) if self.m_files is not None else None
            return self._fill_items(look, rect)

        return placeframe.STextHooks(background, lambda guid: self.m_files.icon(guid) if self.m_files else None)

    def draw_text_items(self, painter: QPainter, items: list[SDrawItem]) -> None:
        """A laid-out text's items: colours, background pictures, icons, loose pictures and glyph runs."""
        builder = self.new_frame()
        builder.text(placeframe.SPlacing(), items, (0.0, 0.0), self._text_hooks())
        self._draw_frame(painter, builder.frame())

    def paint_text(self, painter: QPainter, item: SDrawItem) -> None:
        """A text item on the backend's painter, whose transform is the item's (``SDrawing.painter_text``)."""
        self._glyphs(painter, item)

    def _glyphs(self, painter: QPainter, item: SDrawItem) -> None:
        """A run of one style, glyph by glyph at the engine's advances (Qt's own would place them otherwise), on the
        baseline of its glyph cell; a gradient from the colour at the cell's top to ``gradient`` at its bottom."""
        style, metrics = item.style, self.text_layout.m_layout.m_metrics
        if style is None:
            return
        font = metrics.font(style.font)
        sized = metrics.sized(font, style.size, style.is_bold)
        x, y = 0.0, 0.0  # the painter's transform is the run's own
        y = snapped_top(painter.transform(), y)
        painter.setFont(self.qfont(font, metrics.em(font, style.size), style.is_bold, style.is_italic))
        gradient = item.effects.get("gradient", {}).get("color")
        if gradient is not None:
            fill = QLinearGradient(0.0, y, 0.0, y + item.size[1])  # the font's cell, from the snapped top [R]
            fill.setColorAt(0.0, QColor(*item.color))
            fill.setColorAt(1.0, QColor(*gradient))
            painter.setPen(QPen(QBrush(fill), 1.0))
        else:
            painter.setPen(QColor(*item.color))
        for char in item.text:
            painter.drawText(QPointF(x, y + sized.ascent), char)
            x += sized.advance(char)

    def qfont(self, font: oldfiles.SFont | None, em_px: float, is_bold: bool, is_italic: bool) -> QFont:
        """The game's face (loaded from the file it ships), else its family by name, at an em of ``em_px``."""
        out = QFont(self.font())
        if font is not None:
            out.setFamily((self.m_faces.get(font.file) if font.file else None) or font.family)
        out.setPixelSize(max(1, round(em_px)))
        out.setBold(is_bold)
        out.setItalic(is_italic)
        out.setKerning(False)
        return out

    def measure(self, text: str, font: oldfiles.SFont | None, width_px: float, style=None) -> tuple[float, float]:
        """A text's size in its font and class (``placing.Measure``), wrapped at ``width`` when that is not 0, from
        the font files (any thread)."""
        return self.text_layout.measure(text, font, width_px, style)

    def point_of(self, position: QPointF) -> tuple[float, float]:
        """A point of the widget in the virtual screen's space."""
        zoom, offset_x, offset_y = self._scale()
        return (position.x() - offset_x) / zoom, (position.y() - offset_y) / zoom

    def mousePressEvent(self, event) -> None:
        if self.m_root is None:
            return
        if self.m_play is not None:  # Play mode: the input goes to the dialog, nothing is picked
            if event.button() in (Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton):
                self.m_play.pointer(
                    "press", self.point_of(event.position()), event.button() == Qt.MouseButton.RightButton
                )
            return
        self.picked.emit(placed.pick(placed.frame_of(self.m_root), *self.point_of(event.position())))

    def mouseMoveEvent(self, event) -> None:
        if self.m_play is not None:
            self.m_play.pointer("move", self.point_of(event.position()))

    def mouseReleaseEvent(self, event) -> None:
        if self.m_play is not None and event.button() in (Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton):
            self.m_play.pointer(
                "release", self.point_of(event.position()), event.button() == Qt.MouseButton.RightButton
            )

    def wheelEvent(self, event) -> None:
        if self.m_play is None:
            return super().wheelEvent(event)
        delta = event.angleDelta()
        self.m_play.wheel(self.point_of(event.position()), delta.y() or delta.x(), not delta.y() and bool(delta.x()))
        event.accept()

    def keyPressEvent(self, event) -> None:
        if self.m_play is not None and self.m_play.key(
            event.key(), bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        ):
            event.accept()
        else:
            super().keyPressEvent(event)

    def focusNextPrevChild(self, next_child: bool) -> bool:
        """While playing, Tab is the dialog's: Qt does not move the window's focus."""
        return False if self.m_play is not None else super().focusNextPrevChild(next_child)

    def leaveEvent(self, _event) -> None:
        if self.m_play is not None:
            self.m_play.pointer("leave")


class COldGuiPage(QWidget):
    """The old interface of one game: files on the left, the drawing in the middle, the inspector on the right."""

    message = Signal(str)  # something for the host's status line
    edited = Signal()  # the page's ``m_edit`` changed (a text edit or its undo)

    def __init__(self, tree) -> None:
        super().__init__()
        self.m_files, self.m_atlases = oldfiles.COldGui(tree), CAtlases(tree)
        self.m_edit = SGuiEdit()  # what was changed in the dialogs; the game's files are never touched
        self._m_documents: dict[str, COldDocument] = {}
        self.m_is_editable = False  # the host gives a page its project's edit (``uiedit.oldedit``); until then none
        self.m_root: scene.SNode | None = None
        self.m_background = CBackground(self)
        self.m_is_synchronous = False  # read a file on this thread (tests)
        self._m_font_data: dict[str, bytes | None] = {}  # font files read off the window's thread, to be loaded on it
        self._m_wanted: tuple | None = None  # (file, state, screen) asked for last: an older one is not shown
        self.m_state = QComboBox()
        self.m_state.addItems(scene.STATES)
        self.m_state.setToolTip(tr("ui.tip.state_widgets_drawn_where_background"))
        self.m_screen = QComboBox()
        self.m_screen.addItems(list(scene.SCREENS))
        self.m_screen.setToolTip(tr("ui.tip.screens_aspect_dialog_placed_visible"))
        self.m_find = QLineEdit(placeholderText=tr("ui.find_dialog_template_background"))
        self.m_list = QTreeWidget()
        self.m_list.setHeaderLabels([tr("common.file"), tr("ui.kind")])
        head = self.m_list.header()  # the file name takes the width: at the default 100 px every name read "mai..."
        head.setStretchLastSection(False)
        head.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        head.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.m_stage = CStage(self.m_atlases)
        self.m_stage.m_files = self.m_files
        self.m_play = CPlayDriver(self.m_stage)
        self.m_pages: pages2070.CPageStack | None = None  # the main menu's page stack, from the first page called
        self._m_is_paging = False  # a page was called and is being opened: its fade starts when it shows
        self.m_is_playing = False
        self.m_inspector = QTreeWidget()
        self.m_inspector.setHeaderLabels([tr("ui.property"), tr("common.value")])
        left = QWidget()
        lay = QVBoxLayout(left)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.m_find)
        lay.addWidget(self.m_state)
        lay.addWidget(self.m_screen)
        lay.addWidget(self.m_list, 1)
        self.m_elements = QTreeWidget()  # the open dialog's widgets, the shared tree (``elementpane``)
        self.m_elements.setHeaderHidden(True)
        lay.addWidget(self.m_elements, 1)
        elementpane.install(self)
        split = QSplitter(self)
        for panel in (left, self.m_stage, self.m_inspector):
            split.addWidget(panel)
        split.setSizes([300, 760, 380])
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.addWidget(split)
        self.m_find.textChanged.connect(self.fill)
        self.m_list.currentItemChanged.connect(
            lambda item, _old: self._open_listed(item.data(0, ROLE)) if item else None
        )
        self.m_play.page_requested.connect(self.call_page)
        self.m_stage.picked.connect(self.inspect)
        self.m_stage.edit_asked.connect(lambda x, y: stagetext2070.begin(self, x, y))
        for choice in (self.m_state, self.m_screen):
            choice.currentTextChanged.connect(lambda _s: self.open(self._m_wanted[0] if self._m_wanted else None))
        self.fill()

    def findings(self) -> list[SFrameFinding]:
        """The layout checks of the open dialog (``checks2070``); none while none is open."""
        stage = self.m_stage
        if stage.m_root is None:
            return []
        faded, stage._m_page_alpha = (
            stage._m_page_alpha,
            1.0,
        )  # the checks judge the page at full opacity, not at the last Play fade
        try:
            return checks2070.findings(stage.frame())
        finally:
            stage._m_page_alpha = faded

    def compare(self, game: np.ndarray) -> pixelcompare.SPixelReport | None:
        """The open dialog held against a screenshot of the game (an 8-bit rgb picture): drawn at its size and judged
        by ``pixelcompare`` on the pixels its pictures cover; None while no dialog is open."""
        if self.m_root is None or self._m_wanted is None or self.m_files is None:
            return None
        height, width = game.shape[:2]
        screen = self.m_stage.m_screen
        if (
            abs(screen[0] * height / screen[1] - width) > 1.0
        ):  # not the shape of the dialog's screen: the boxes would not line up
            return None
        other = CStage(self.m_atlases)
        other.m_files, other.m_screen, other.m_text_scale = self.m_files, screen, height / screen[1]
        other.m_faces, other.m_faces_lock = self.m_stage.m_faces, self.m_stage.m_faces_lock
        other.resize(width, height)
        root = scene.build(
            self.m_files, self.m_files.dialog(self._m_wanted[0]), self._m_wanted[1], screen, other.measure
        )
        other.set_root(root)
        frame = other.frame()  # once: the picture and its boxes are the same frame
        zoom, offset_x, offset_y = other._scale()
        image = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(0)
        painter = QPainter(image)
        painter.translate(offset_x, offset_y)
        painter.scale(zoom, zoom)
        other._draw_frame(painter, frame)
        painter.end()
        shown = image.convertToFormat(QImage.Format.Format_RGBA8888_Premultiplied)
        texels = np.frombuffer(shown.constBits(), np.uint8).reshape(height, shown.bytesPerLine())
        texels = texels[:, : 4 * width].reshape(height, width, 4)
        names = {id(node): node.name for node in root.walk()}
        boxes = boxcompare.compare_boxes(
            frame, root.name, zoom, lambda owner: names.get(owner, ""), offset=(offset_x, offset_y)
        )
        return pixelcompare.compare(texels[..., :3].copy(), game, texels[..., 3].astype(np.float32) / 255.0, boxes)

    def edit_text(self, node: scene.SNode, text: str) -> None:
        """Set the stored ``TEXT`` of the widget of ``node`` in the page's edit and draw the dialog again."""
        path = self._m_wanted[0] if self._m_wanted else None
        if path is None or node.widget.uid is None:
            return
        document = self.document(path)
        try:
            document.apply(SEdit(EEditOp.SET_PROPERTY, str(node.widget.uid), "TEXT", text))
        except ValueError as error:
            self.message.emit(str(error))
            return
        self.edited.emit()
        self.open(path)

    def set_edit(self, edit: SGuiEdit) -> None:
        """Take ``edit`` (the project's, read) as the page's edit; the dialogs are drawn with it from the next open."""
        self.m_edit = edit
        self._m_documents.clear()

    def document(self, path: str) -> COldDocument:
        """The neutral view of the dialog ``path`` over the page's edit (one for each dialog, so its undo steps stay)."""
        if path not in self._m_documents:
            self._m_documents[path] = COldDocument(self.m_files, path, self.m_edit)
        return self._m_documents[path]

    def undo(self) -> None:
        """Take back the last text edit of the open dialog, if there is one."""
        path = self._m_wanted[0] if self._m_wanted else None
        document = self._m_documents.get(path or "")
        if document is not None and document.history.undo():
            self.edited.emit()
            self.open(path)

    def _open_listed(self, path: str | None) -> None:
        """A file picked in the list starts a page stack of its own."""
        self.m_pages = self.m_stage.m_pages = None
        self.open(path)

    def call_page(self, request) -> None:
        """A played dialog called the main menu's page stack: open the page it leads to (``pages2070``)."""
        if self.m_pages is None:
            if self._m_wanted is None:
                return
            self.m_pages = self.m_stage.m_pages = pages2070.CPageStack(self._m_wanted[0])
        dialogs = [path for path, entry in self.m_files.m_entries.items() if entry.kind == "dialog"]
        shown = self.m_pages.apply(request, dialogs)
        if shown is not None:
            self._m_is_paging = True  # the fade starts when the page shows (``_opened``), not when it was asked for
            self.open(shown)

    def set_play(self, is_on: bool) -> None:
        """Play mode on or off: on plays the open dialog (and each opened afterwards), off shows it as designed."""
        self.m_is_playing = is_on
        if is_on:
            self.m_play.start()
        else:
            self.m_play.stop()

    def fill(self) -> None:
        self.m_list.clear()
        words = self.m_find.text().lower().split()
        groups = {"dialog": tr("ui.dialogs"), "template": tr("assets.templates"), "background": tr("ui.backgrounds")}
        tops = {k: QTreeWidgetItem(self.m_list, [text, ""]) for k, text in groups.items()}
        for path, entry in sorted(self.m_files.m_entries.items()):
            if "__custom" in path or (words and not all(word in path for word in words)):
                continue
            item = QTreeWidgetItem(tops[entry.kind], [path.rsplit("/", 1)[-1], entry.kind])
            item.setToolTip(0, path)
            item.setData(0, ROLE, path)
        for kind, top in tops.items():
            top.setText(0, f"{groups[kind]} ({top.childCount()})")
        tops["dialog"].setExpanded(True)

    def open(self, path: str | None) -> None:
        """Show a file: a dialog drawn, a background's states, a template's properties. The file, the templates and the
        pictures are read off the window's thread (the first dialog reads every template of the game)."""
        entry = self.m_files.m_entries.get(path or "")
        if entry is None:
            return
        screen = scene.SCREENS.get(self.m_screen.currentText(), REFERENCE_SIZE)
        wanted = self._m_wanted = (entry.path, self.m_state.currentText(), screen)  # read here: the window thread's
        self.m_background.run(
            lambda: self._read(entry, *wanted[1:]),
            lambda result: self._opened(entry, result, wanted),
            self.m_is_synchronous,
        )

    def _read(self, entry: oldfiles.SEntry, state: str, screen=REFERENCE_SIZE):
        """What showing ``entry`` in ``state`` on ``screen`` needs, with every picture its backgrounds, icons and the
        icons inside its texts cut from decoded."""
        if entry.kind == "dialog":
            kept, _stale = staleedit.current(self.m_files, self.m_edit)  # what names a gone widget is skipped
            dialog = expected_file(self.m_files.dialog(entry.path), kept, entry.path)  # the edit on top
            shown = scene.build(self.m_files, dialog, state, screen, self.m_stage.measure)
            looks = [scene_node.look for scene_node in shown.walk() if scene_node.look is not None]
            for font in self.m_files.fonts.values():  # a text's sheet may name any face of the table
                self._read_font(font)
            for scene_node in shown.walk():
                if scene_node.background:  # the state drawn may be another than the one it was placed in
                    looks += self.m_files.background(scene_node.background).values()
                self.m_files.sequence(str(scene_node.props.get("EVENT_REACTION_SEQUENCE") or ""))  # for Play mode
                if scene_node.kind == "PICTUREBOX":
                    self.m_atlases.get(str(scene_node.props.get("PICTURE") or ""))
                tiles = [scene_node.icon] + [self.m_files.icon(guid) for guid in richtext.icon_guids(scene_node.text)]
                for picture in [
                    icon_tile.atlas for icon_tile in tiles if icon_tile is not None
                ] + richtext.picture_paths(scene_node.text):
                    self.m_atlases.get(picture)
                pictures = richtext.box_pictures(scene_node.text, self.m_files.sheet, scene_node.around)
                boxes = (scene.rest_look(self.m_files, background) for background in pictures)
                looks += [look for look in boxes if look is not None]  # the backgrounds of its boxes
        elif entry.kind == "background":
            shown = list(self.m_files.background(entry.path).items())
            looks = [look for _, look in shown]
        else:
            return self._template_rows(entry.path)
        for tile in {icon_tile for look in looks for icon_tile in look.tiles if icon_tile.atlas}:
            self.m_atlases.get(tile.atlas)
        return shown

    def _read_font(self, font: oldfiles.SFont) -> None:
        """A face's file into ``_m_font_data`` unless it is loaded or read already (the file itself outside the lock)."""
        if not font.file:
            return
        with self.m_stage.m_faces_lock:
            if font.file in self.m_stage.m_faces or font.file in self._m_font_data:
                return
        data = self.m_files.font_file(font)
        with self.m_stage.m_faces_lock:
            if font.file not in self.m_stage.m_faces:
                self._m_font_data.setdefault(font.file, data)

    def _opened(self, entry: oldfiles.SEntry, result, wanted: tuple) -> None:
        if wanted != self._m_wanted:  # another file or state was asked for meanwhile (and may have been read sooner)
            return
        self.m_play.stop()
        self.m_stage.m_states, self.m_stage.m_selected = [], None
        self.m_stage.set_root(None)
        elementpane.fill(self, "")
        if isinstance(result, Exception):
            self.m_root = None
            self._fill_inspector([(tr("ui.error"), f"{type(result).__name__}: {result}")])
        elif entry.kind == "dialog":
            self.m_root = result
            self.m_stage.set_root(result)
            self.m_stage.m_screen, self.m_stage.m_state = wanted[2], wanted[1]
            elementpane.fill(self, entry.path)
            stale = [line for line in staleedit.current(self.m_files, self.m_edit)[1] if f" in {entry.path}:" in line]
            if stale:
                self.message.emit(tr("ui.old_edit_stale", count=len(stale), first=stale[0]))
            self._load_faces(result)
            self.inspect(self.m_root)
        elif entry.kind == "background":
            self.m_stage.m_states = result
            self.m_inspector.clear()
        else:
            self.m_root = None
            self._fill_inspector(result)
        if self._m_is_paging and self.m_pages is not None:
            self._m_is_paging = False
            self.m_pages.m_changed_ms = self.m_play.m_now_ms()
        if self.m_is_playing:
            self.m_play.start()
        self.m_stage.update()

    def _load_faces(self, root: scene.SNode) -> None:
        """The font files of the font table (read by ``_read``), loaded into the page once to draw with (Qt's font
        database: the window's thread); the texts are measured from the files themselves (``fontfaces``)."""
        with self.m_stage.m_faces_lock:
            for file, data in list(self._m_font_data.items()):
                if file not in self.m_stage.m_faces:
                    self.m_stage.m_faces[file] = (gamefonts.load(data) if data else None) or ""
                del self._m_font_data[file]
        notes = {}
        if not root.is_settled:
            notes["", "settle"] = tr("ui.preview_did_not_settle")
        for font in {scene_node.font for scene_node in root.walk() if scene_node.font is not None}:
            if font.name in PLACEHOLDER_FONTS and not font.family:  # no family, no file (docs/ui/fonts.md)
                notes.setdefault(font.name, tr("common.font_placeholder", name=font.name))
            elif not font.file:  # a Windows family the game names and ships no file for (1404, 1701, 2070's console)
                notes.setdefault(font.name, tr("common.font_system_family", name=font.family or font.name))
            elif not self.m_stage.m_faces.get(font.file):
                notes.setdefault(font.name, tr("common.font_not_in_install", font=font.file))
        self.m_stage.setToolTip("\n".join(notes.values()))  # why a font is a system one

    def inspect(self, node: scene.SNode | None, is_from_tree: bool = False) -> None:
        self.m_stage.m_selected = node
        if not is_from_tree:
            elementpane.select(self, node)
        self.m_stage.update()
        if node is not None:
            self._fill_inspector(self._widget_rows(node))

    def _widget_rows(self, node: scene.SNode) -> list[tuple[str, object]]:
        widget = node.widget
        x, y, width, height = node.rect
        head = [
            (tr("ui.kind"), widget.kind),
            (tr("common.name"), widget.path_id),
            (tr("ui.unique_id"), widget.uid if widget.uid is not None else ""),
            (tr("assets.templates"), ", ".join(widget.templates)),
            (tr("ui.rectangle"), f"{x:g}, {y:g}, {width:g} x {height:g}"),
            (tr("assets.text"), node.text),
            (tr("ui.background"), node.background),
            (tr("ui.visible"), tr("mods.yes") if node.is_visible else tr("mods.no")),
        ]
        events = [(tr("ui.event_type", type=event.type), event.slot) for event in widget.events]
        return [*head, *events, *inspectrows2070.rows(node), *node.props.items()]  # the tilt, bars, transition

    def _template_rows(self, path: str) -> list[tuple[str, object]]:
        widget = self.m_files.dialog(path)
        return [
            (tr("ui.kind"), widget.kind),
            (tr("common.name"), widget.path_id),
            (tr("assets.templates"), ", ".join(widget.templates)),
            *widget.props.items(),
        ]

    def _fill_inspector(self, rows: list[tuple[str, object]]) -> None:
        self.m_inspector.clear()

        def add(parent, key: str, value: object) -> None:
            if isinstance(value, dict):
                item = QTreeWidgetItem(parent, [key, ""])
                for k, text in value.items():
                    add(item, k, text)
            else:
                QTreeWidgetItem(parent, [key, str(value)])

        for key, value in rows:
            add(self.m_inspector, str(key), value)
        self.m_inspector.expandToDepth(0)

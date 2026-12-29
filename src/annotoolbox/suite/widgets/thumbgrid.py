"""A grid of picture tiles for any app (Qt): the tiles in view get their pictures one after another off the window's
thread, and a picture once made is kept on disk.

``CThumbGrid`` shows ``STile``s; its ``m_load(tile)`` (the app's, run off the window's thread) gives a tile's picture
as PNG bytes with a small record, ``m_mime`` what a dragged tile carries. ``CThumbCache(folder)`` keeps pictures by a
name the app makes from what the picture depends on, each with its record, written whole. docs/tool-suite.md,
"The thumbnail grid".
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFontMetrics, QIcon, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QAbstractItemView, QListView, QListWidget, QListWidgetItem

from ...infra import keptclean, keptplace, keptstore
from ..background import CBackground
from ..look import theme

TILE_PX = (144, 96)  # [I] a tile's picture: large enough to tell widgets apart, four across a 640 pixel dock
SETTLE_MS = 80  # [I] how long the view rests after a scroll or a resize before the tiles in view are asked for
MARK = "mark"  # a record's key: a short word drawn in the picture's corner (the app's, already translated)
KEY_ROLE = Qt.ItemDataRole.UserRole


@dataclass(frozen=True)
class STile:
    """One tile: ``key`` names it in the grid, ``title`` is under its picture, ``tip`` its tool tip, ``payload``
    what the app gets back; ``has_picture`` False: a tile of text only, never asked for."""

    key: str
    title: str
    tip: str = ""
    payload: object = None
    has_picture: bool = True


THUMB_KIND = keptstore.register(keptstore.SKind("thumbnail", 1, "install", False, "pictures", is_pickled=True))
THUMB_KEY = keptstore.SKey("thumbnail")  # a picture's own name says what it was made from; its record says the files


class CThumbCache:
    """Pictures kept in one folder, one file each (``<name>.kept``, the store's entry): the PNG with its record (what
    it was made from)."""

    def __init__(self, folder: Path) -> None:
        self.m_folder = Path(folder)

    def get(self, name: str) -> tuple[bytes, dict] | None:
        """The picture ``name`` and its record, None where the file is missing, damaged or of another shape."""
        path = self.m_folder / f"{name}{keptplace.ENTRY_SUFFIX}"
        kept = keptstore.read(path, THUMB_KIND, THUMB_KEY)
        if (
            not isinstance(kept, dict)
            or not isinstance(kept.get("png"), bytes)
            or not isinstance(kept.get("record"), dict)
        ):
            return None
        keptclean.touch(path)  # its time says when a picture was last used: the cap drops the oldest first
        return (kept["png"], kept["record"]) if kept["png"] else None

    def put(self, name: str, data: bytes, record: dict) -> None:
        """Keep a picture whole or not at all."""
        keptstore.write(
            self.m_folder / f"{name}{keptplace.ENTRY_SUFFIX}", THUMB_KIND, THUMB_KEY, {"png": data, "record": record}
        )


class CThumbGrid(QListWidget):
    """``chosen(payload)``: a double click or Enter on a tile; ``menu_asked(payload, point)``: its context menu at a
    screen point; ``shown(key)``: a tile got its picture."""

    chosen = Signal(object)
    menu_asked = Signal(object, object)
    shown = Signal(str)

    def __init__(self, tile_px: tuple[int, int] = TILE_PX, parent=None) -> None:
        super().__init__(parent)
        self.m_tile_px = tile_px
        self.m_load: Callable[[STile], tuple[bytes, dict]] | None = None  # runs off the window's thread
        self.m_mime: Callable[[STile, QImage | None], object] | None = None  # what a dragged tile carries
        self.m_is_waiting = False  # load on this thread (tests)
        self.m_tiles: dict[str, STile] = {}
        self.m_pictures: dict[str, QImage] = {}  # the pictures the tiles shown now have
        self._m_failed: set[str] = set()  # tiles whose picture could not be made: not asked for again
        self._m_generation = 0  # raised when the tiles change: a picture that comes late is dropped
        self._m_is_loading = False
        self._m_background = CBackground(self)
        self._m_settle = QTimer(self, singleShot=True, interval=SETTLE_MS)
        self._m_settle.timeout.connect(self._load_next)
        self.setViewMode(QListView.ViewMode.IconMode)
        self.setResizeMode(QListView.ResizeMode.Adjust)
        self.setMovement(QListView.Movement.Static)
        self.setUniformItemSizes(True)
        self.setWordWrap(True)
        self.setIconSize(QSize(*tile_px))
        self.setGridSize(QSize(tile_px[0] + 16, tile_px[1] + 2 * QFontMetrics(self.font()).height() + 12))
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setDragEnabled(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragOnly)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._menu)
        self.itemActivated.connect(lambda item: self.chosen.emit(self.m_tiles[item.data(KEY_ROLE)].payload))
        self.verticalScrollBar().valueChanged.connect(lambda _value: self._m_settle.start())

    def set_tiles(self, tiles: list[STile]) -> None:
        """Show ``tiles`` in place of the ones shown; pictures made for a tile of the same key are kept, and so is
        one being made now for a tile that stays (a search typed while it is drawn does not draw it twice)."""
        self.m_tiles = {tile.key: tile for tile in tiles}
        self.m_pictures = {key: image for key, image in self.m_pictures.items() if key in self.m_tiles}
        self.clear()
        blank = QIcon(self._tile_picture(None, ""))
        for tile in tiles:
            item = QListWidgetItem(
                blank if tile.has_picture else QIcon(self._tile_picture(None, "", tile.title)), tile.title
            )
            item.setData(KEY_ROLE, tile.key)
            item.setToolTip(tile.tip)
            item.setTextAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            self.addItem(item)
            if tile.key in self.m_pictures:
                item.setIcon(QIcon(QPixmap.fromImage(self.m_pictures[tile.key])))
        self._m_settle.start()

    def cancel(self) -> None:
        """Ask for no more pictures until the view moves or the tiles change; one being made is dropped."""
        self._m_generation += 1
        self._m_settle.stop()

    def forget_pictures(self) -> None:
        """What the pictures were made from changed: the tiles in view are asked for again."""
        self._m_generation += 1  # one being made now was made from what was
        self.m_pictures.clear()
        self._m_failed.clear()
        self.set_tiles(list(self.m_tiles.values()))

    def in_view(self) -> list[str]:
        """The keys of the tiles the view shows now, in their order."""
        area = self.viewport().rect()
        return [
            self.item(row).data(KEY_ROLE)
            for row in range(self.count())
            if self.visualItemRect(self.item(row)).intersects(area)
        ]

    def _load_next(self) -> None:
        """Ask for the picture of the first tile in view that has none; one at a time."""
        if self._m_is_loading or self.m_load is None or not self.isVisible():
            return
        wanted = (key for key in self.in_view() if key not in self.m_pictures and key not in self._m_failed)
        key = next((key for key in wanted if self.m_tiles[key].has_picture), None)
        if key is None:
            return
        self._m_is_loading = True
        tile, load, generation = self.m_tiles[key], self.m_load, self._m_generation
        self._m_background.run(
            lambda: load(tile), lambda result: self._loaded(generation, key, result), self.m_is_waiting
        )

    def _loaded(self, generation: int, key: str, result) -> None:
        self._m_is_loading = False
        if generation == self._m_generation and key in self.m_tiles:
            image = QImage.fromData(result[0]) if isinstance(result, tuple) else QImage()
            if image.isNull():  # the app's loader failed: the tile stays blank and is not asked for again
                self._m_failed.add(key)
            else:
                mark = str(result[1].get(MARK, "")) if isinstance(result[1], dict) else ""
                self.m_pictures[key] = self._tile_picture(image, mark).toImage()
                item = next(
                    (self.item(row) for row in range(self.count()) if self.item(row).data(KEY_ROLE) == key), None
                )
                if item is not None:
                    item.setIcon(QIcon(QPixmap.fromImage(self.m_pictures[key])))
                self.shown.emit(key)
        if generation == self._m_generation:
            self._load_next()
        else:
            self._m_settle.start()

    def _tile_picture(self, image: QImage | None, mark: str, text: str = "") -> QPixmap:
        """A tile's picture: ``image`` centred on the tile's ground with ``mark`` in its corner; without one a plain
        tile, with ``text`` on it for a tile of text only."""
        width, height = self.m_tile_px
        colors = theme.colors()
        pixmap = QPixmap(width, height)
        pixmap.fill(QColor(colors["field"]))
        painter = QPainter(pixmap)
        if image is not None:
            scaled = image  # a picture smaller than the tile keeps its size: blown up it would only blur
            if image.width() > width or image.height() > height:
                scaled = image.scaled(
                    width, height, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                )
            painter.drawImage((width - scaled.width()) // 2, (height - scaled.height()) // 2, scaled)
        if text:
            painter.setPen(QColor(colors["dim"]))
            painter.drawText(
                pixmap.rect().adjusted(4, 4, -4, -4), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, text
            )
        if mark:
            metrics = QFontMetrics(painter.font())
            box = metrics.boundingRect(mark).adjusted(-3, -1, 3, 1)
            box.moveBottomRight(pixmap.rect().bottomRight())
            painter.fillRect(box, QColor(colors["raised"]))
            painter.setPen(QColor(colors["text"]))
            painter.drawText(box, Qt.AlignmentFlag.AlignCenter, mark)
        painter.end()
        return pixmap

    def _menu(self, point) -> None:
        item = self.itemAt(point)
        if item is not None:
            self.menu_asked.emit(self.m_tiles[item.data(KEY_ROLE)].payload, self.viewport().mapToGlobal(point))

    def mimeData(self, items):
        tile = self.m_tiles.get(items[0].data(KEY_ROLE)) if items else None
        if tile is None or self.m_mime is None:
            return super().mimeData(items)
        return self.m_mime(tile, self.m_pictures.get(tile.key))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._m_settle.start()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._m_settle.start()

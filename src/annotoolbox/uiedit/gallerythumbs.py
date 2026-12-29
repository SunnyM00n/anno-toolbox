"""The Gallery's thumbnails: a widget file drawn small by the preview's engine with sample values, on files of its
own so that it runs beside the window's layout, and kept on disk by what it was drawn from.

``CThumbMaker(tree, index, overlay, view)`` is made once per open game; ``load(key)`` (off the window's thread, one
call at a time) gives a file's picture as PNG bytes with its record, from the cache where every file the picture
was drawn from is still the same. docs/apps/ui-editor.md, "The Gallery".
"""

from __future__ import annotations

import threading
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice
from PySide6.QtGui import QImageWriter

from ..infra import buildcache, keptstore
from ..infra.i18n import tr
from ..sources import gameplace
from ..suite.widgets.thumbgrid import MARK, TILE_PX, CThumbCache
from ..uicore import regiondraw
from ..uiengine import layout, playstate, uifiles, viewmodels
from ..uiengine.pictures import CPictures
from . import canvas, fonts, phoenixdraw

VERSION = 1  # of how a thumbnail is drawn: raised when the drawing changes, so kept pictures are made again
MAX_SIDE = 4096.0  # [I] the largest side of what a thumbnail shows, in the file's units: past it, the file's own size
FILES, SAMPLE = "files", "sample"  # a record's keys: the files the picture was drawn from, whether it shows samples
# the digests of the game's own files per game build: reading 4,830 files to digest them cost seconds at every start
DIGESTS_KIND = keptstore.register(keptstore.SKind("thumbnail-digests", 1, "install", False, "indexes"))
SAVE_DIGESTS_EVERY = 100  # [I] new digests between two writes: the whole table is written each time


@dataclass(frozen=True)
class SThumbView:
    """What a thumbnail is drawn under besides its files: the language of the game's texts and the tile's size."""

    language: str = "english"
    tile_px: tuple[int, int] = TILE_PX

    def key(self) -> str:
        return f"{self.language}|{self.tile_px[0]}x{self.tile_px[1]}|{VERSION}"


def cache_name(key: str, view: SThumbView) -> str:
    """The name a file's thumbnail is kept under: the file and what it is drawn under; the files it was drawn from
    are in its record (``is_fresh``), since they are known only once it is drawn."""
    return buildcache.digest(key, view.key())


def content_bounds(frame) -> tuple[float, float, float, float]:
    """The rectangle a thumbnail shows: what the frame draws, else (nothing drawn, or more than ``MAX_SIDE`` a
    side) the file's own size."""
    drawn = [layout.bounds(item.matrix, *item.size) for item in frame.items if not item.is_mask and min(item.size) > 0]
    whole = (0.0, 0.0, max(frame.size[0], 1.0), max(frame.size[1], 1.0))
    if not drawn:
        return whole
    left, top = min(box[0] for box in drawn), min(box[1] for box in drawn)
    right, bottom = max(box[2] for box in drawn), max(box[3] for box in drawn)
    is_sane = 0 < right - left <= MAX_SIDE and 0 < bottom - top <= MAX_SIDE
    return (left, top, right, bottom) if is_sane else whole


class CThumbMaker:
    """Draws thumbnails of one game's widget files with the project's kept files over them."""

    def __init__(self, tree, index: Path | None, overlay: dict[str, bytes], view: SThumbView) -> None:
        self.m_view = view
        self.m_files = uifiles.CUiFiles(tree, index)  # its own: nothing the window edits or lays out is shared
        self.m_files.lay_over(overlay)
        self.m_cache = CThumbCache(Path(index) / "thumbs") if index is not None else None
        self.m_fonts = fonts.CFontMetrics(self.m_files)
        self.m_samples = viewmodels.CSamples()
        self.m_ctx = layout.CContext(self.m_files, self.m_samples, self.m_fonts.measure, m_fonts=self.m_fonts.family)
        self.m_ctx.m_language = view.language
        self.m_pictures = CPictures(self.m_files)
        self.m_digests: dict[str, str] = {}  # a file's content, digested once
        self.m_made, self.m_kept = 0, 0  # how many pictures were drawn, how many came from the cache
        self._m_lock = threading.Lock()  # two grids (the Gallery, the start page) ask from threads of their own
        place = gameplace.place_of_tree(tree) if index is not None else None
        self._m_digest_entry = (place.entry(DIGESTS_KIND), place.key(tree.m_stamp)) if place is not None else None
        self._m_kept_digests = self._read_digests()
        self._m_unsaved = 0

    def _read_digests(self) -> dict[str, str]:
        """The digests of the game's own files kept by the last session of this game build."""
        if self._m_digest_entry is None:
            return {}
        found = keptstore.read(*self._m_digest_entry[:1], DIGESTS_KIND, self._m_digest_entry[1])
        return {k: v for k, v in found.items() if isinstance(v, str)} if isinstance(found, dict) else {}

    def _save_digests(self) -> None:
        if self._m_digest_entry is not None and self._m_unsaved >= SAVE_DIGESTS_EVERY:
            keptstore.write(*self._m_digest_entry[:1], DIGESTS_KIND, self._m_digest_entry[1], self._m_kept_digests)
            self._m_unsaved = 0

    def locked(self, work):
        """Run ``work()`` while no thumbnail is being made (it reads this maker's files)."""
        with self._m_lock:
            return work()

    def digest(self, key: str) -> str:
        """The digest of a file's bytes as the thumbnails read it ("" for a file that is not there)."""
        if key not in self.m_digests:
            is_own = key not in self.m_files.m_extra  # a file the project laid over the game's is read every session
            kept = self._m_kept_digests.get(key) if is_own else None
            if kept is not None:
                self.m_digests[key] = kept
                return kept
            try:
                self.m_digests[key] = buildcache.digest(self.m_files.read(key))
            except (KeyError, OSError):
                self.m_digests[key] = ""
            if is_own and self.m_digests[key]:
                self._m_kept_digests[key] = self.m_digests[key]
                self._m_unsaved += 1
        return self.m_digests[key]

    def is_fresh(self, record: dict) -> bool:
        """Whether every file a kept picture was drawn from still has the content it had then."""
        files = record.get(FILES)
        return isinstance(files, dict) and bool(files) and all(self.digest(key) == was for key, was in files.items())

    def load(self, key: str) -> tuple[bytes, dict]:
        """A file's thumbnail and its record: the kept one while it is fresh, else drawn now and kept."""
        with self._m_lock:
            found = self._load(key)
            self._save_digests()
            return found

    def _load(self, key: str) -> tuple[bytes, dict]:
        name = cache_name(key, self.m_view)
        kept = self.m_cache.get(name) if self.m_cache is not None else None
        if kept is not None and self.is_fresh(kept[1]):
            self.m_kept += 1
            return kept[0], self._shown(kept[1])
        data, record = self.make(key)
        if self.m_cache is not None:
            self.m_cache.put(name, data, record)
        self.m_made += 1
        return data, self._shown(record)

    def _shown(self, record: dict) -> dict:
        """A record with the corner mark the grid draws: the preview's word for values that are samples."""
        return {**record, MARK: tr("ui.gallery_sample")} if record.get(SAMPLE) else record

    def make(self, key: str) -> tuple[bytes, dict]:
        """Lay the file out with sample values and draw what it shows at the tile's size; ``ValueError`` for a file
        that is not there or does not decode."""
        root = self.m_files.root(key)
        if root is None:
            raise ValueError(key)
        frame = layout.place(key, root, self.m_ctx)
        placed = {key, *(span.key for span in playstate.walk_spans(frame.spans))}
        has_samples = any(seen in self.m_samples.m_generated for seen in self.m_samples.m_seen)
        region = content_bounds(frame)
        part = regiondraw.region_frame(frame, region)
        zoom = min(self.m_view.tile_px[0] / part.size[0], self.m_view.tile_px[1] / part.size[1], 1.0)
        image = canvas.render(part, self.m_pictures, phoenixdraw.DRAWING, zoom)
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        QImageWriter(buffer, QByteArray(b"png")).write(image)
        record = {FILES: {name: self.digest(name) for name in sorted(placed)}, SAMPLE: has_samples}
        return bytes(buffer.data().data()), record

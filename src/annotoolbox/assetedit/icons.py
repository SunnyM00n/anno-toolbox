"""The icons of assets, from the game's own icon files: the PNG or DDS a ``Standard/IconFilename`` names, or the tile
of an atlas that ``icons.xml`` gives a GUID (2070, 1404, 1701), decoded once.

``CIconSource(read)`` takes ``read(path)`` (the game file's bytes, FileNotFoundError or KeyError without it); ``key_of``
names where an asset's icon is, ``image`` decodes a key (off the window's thread: a ``QImage``), ``icon`` and ``picture``
make the tree's small icon and the Icons tab's picture. ``use_atlases`` switches the atlas route on (docs/apps/asset-editor.md).
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QImage, QPixmap

from ..gamedata.assets.assetdoc import CAssetDocument
from ..infra.i18n import tr
from ..models.textures import ddsdecode
from ..sources import icons2070

SIZE = 28  # pixels: the tree row's icon
SHEET_LONGEST = 1 << 16  # an atlas is decoded at its top level: its tiles keep every texel


def candidates(path: str) -> list[str]:
    """The files that can hold the picture an icon path names: the path itself, then the ``_0`` texture the games
    ship beside a UI picture, as PNG and as DDS, and the same under the folders 117 ships its pictures in (a path
    names the ``fhd`` size; the files are ``4k``, also under ``2kimages``)."""
    homes = [path]
    if "/ui/fhd/" in path:
        homes += [path.replace("/ui/fhd/", "/ui/4k/", 1), path.replace("/ui/fhd/", "/ui/2kimages/4k/", 1)]
    out = []
    for home in homes:
        stem = home.rsplit(".", 1)[0] if "." in home.rsplit("/", 1)[-1] else home
        out += [home, f"{stem}_0.png", f"{stem}.png", f"{stem}_0.dds", f"{stem}.dds"]
    return list(dict.fromkeys(out))


def decode(data: bytes, longest: int = 256) -> QImage | None:
    """A PNG (or any format Qt reads) or a DDS as an image; None where neither reads. A DDS is read at the first
    mip level that is at most ``longest`` pixels along its long side (an icon needs no more)."""
    image = QImage.fromData(data)
    if not image.isNull():
        return image
    if data[:4] == b"DDS ":
        try:
            dds = ddsdecode.CDdsFile(data)
            mip = next(
                (level for level in range(dds.m_info.mips) if max(dds.size_of(level)) <= longest), dds.m_info.mips - 1
            )
            rgba = dds.level(mip)
        except (ddsdecode.CUnsupportedDds, ValueError, IndexError):
            return None
        height_px, width_px = rgba.shape[:2]
        return QImage(rgba.tobytes(), width_px, height_px, width_px * 4, QImage.Format.Format_RGBA8888).copy()
    return None


ATLAS = "atlas:"  # a key ``atlas:<guid>`` (``atlas:<guid>:<n>`` for the n-th icon): a tile of icons.xml, not a file


def atlas_key(guid: int, position: int = 0) -> str:
    return f"{ATLAS}{guid}" + (f":{position}" if position else "")


def _split_key(key: str) -> tuple[int, int]:
    guid, _, position = key[len(ATLAS) :].partition(":")
    return int(guid), int(position or 0)


class CIconSource:
    def __init__(self, read: Callable[[str], bytes]) -> None:
        self.m_read = read
        self._m_images: dict[str, QImage | None] = {}
        self._m_sheets: dict[str, QImage | None] = {}  # atlas path -> its top level
        self._m_atlases: dict[int, icons2070.SIconAtlas] = {}
        self._m_refs: dict[int, list[icons2070.SIconRef]] = {}
        self.m_edits: dict[int, list[list[int]]] = {}  # the open change set's icons (``CChangeSet.m_icons``), live

    def use_atlases(self, atlases: dict, refs: dict) -> None:
        """The game's atlases and GUID -> icons table (``icons2070.load_icon_data``); the tree's keys follow them."""
        self._m_atlases, self._m_refs = atlases, refs
        self._m_images.clear()  # another game's pictures are not this one's
        self._m_sheets.clear()

    def image(self, key: str) -> QImage | None:
        if key not in self._m_images:
            self._m_images[key] = self._tile(*_split_key(key)) if key.startswith(ATLAS) else self._load(key)
        return self._m_images[key]

    def _load(self, path: str) -> QImage | None:
        """The first of ``candidates(path)`` that reads and decodes, as an icon (``decode``)."""
        return self._first(path)

    def _first(self, path: str, longest: int = 256) -> QImage | None:
        for candidate in candidates(path):
            try:
                data = self.m_read(candidate)
            except (FileNotFoundError, KeyError, OSError):
                continue
            image = decode(data, longest)
            if image is not None:
                return image
        return None

    def _sheet(self, path: str) -> QImage | None:
        """An atlas decoded once, at its top level: the pixels ``iconfilemap.xml`` counts in."""
        if path not in self._m_sheets:
            self._m_sheets[path] = self._first(path, SHEET_LONGEST)
        return self._m_sheets[path]

    @property
    def editable(self) -> bool:
        """Whether the game keeps its icons in ``icons.xml`` (the atlases are known): an icon can be set."""
        return bool(self._m_atlases)

    def count_of(self, guid: int) -> int:
        """How many icons the asset's entry has (the game's, or the change set's when it adds one)."""
        return max(len(self._m_refs.get(guid, ())), len(self.m_edits.get(guid, ())))

    def ref_of(self, guid: int, position: int = 0) -> icons2070.SIconRef | None:
        """The asset's icon number ``position``: the change set's, else the game's."""
        edited = self.m_edits.get(guid, [])
        if position < len(edited) and edited[position]:
            return icons2070.SIconRef(*edited[position])
        game = self._m_refs.get(guid, [])
        return game[position] if position < len(game) else None

    def forget(self, guid: int) -> None:
        """The asset's tiles changed: decode them again next time."""
        for key in list(self._m_images):  # a copy: the tree's icon job adds pictures from its own thread
            if key.startswith(ATLAS) and _split_key(key)[0] == guid:
                self._m_images.pop(key, None)

    def _tile(self, guid: int, position: int) -> QImage | None:
        ref = self.ref_of(guid, position)
        atlas = self._m_atlases.get(ref.file_id) if ref else None
        sheet = self._sheet(atlas.path) if atlas else None
        if sheet is None:
            return None
        box = icons2070.tile_box(atlas, sheet.width(), sheet.height(), ref.index)
        return sheet.copy(*box) if box else None

    @staticmethod
    def path_of(doc: CAssetDocument, guid: int) -> str:
        found = doc.layers(guid).lookup(("Standard", "IconFilename")) if doc.exists(guid) else None
        return (found.text if found else "").strip()

    def key_of(self, doc: CAssetDocument, guid: int) -> str:
        """Where the asset's icon is: the file its ``Standard/IconFilename`` names, else its atlas tile; "" for none."""
        return self.key_for(guid, self.path_of(doc, guid))

    def key_for(self, guid: int, path: str = "") -> str:
        """``path`` (a file the asset names), else the key of its atlas tile; "" for none."""
        if path:
            return path
        ref = self.ref_of(guid)
        return atlas_key(guid) if ref is not None and ref.file_id in self._m_atlases else ""

    @staticmethod
    def icon(image: QImage | None) -> QIcon | None:
        if image is None:
            return None
        return QIcon(QPixmap.fromImage(image.scaled(SIZE, SIZE, Qt.AspectRatioMode.KeepAspectRatio,
                                                    Qt.TransformationMode.SmoothTransformation)))  # fmt: skip

    def describe(self, key: str) -> str:
        """The line the Icons tab shows for a key: the file path, or which tile of which atlas."""
        if not key.startswith(ATLAS):
            return key
        ref = self.ref_of(*_split_key(key))
        atlas = self._m_atlases.get(ref.file_id) if ref else None
        return tr("assets.tile_index_of_path", index=ref.index, path=atlas.path) if ref and atlas else key

    def picture(self, key: str) -> QPixmap:
        image = self.image(key) if key else None
        return QPixmap.fromImage(image) if image is not None else QPixmap()

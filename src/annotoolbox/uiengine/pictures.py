"""The pictures of a game's UI: an ``ImageAsset``'s ``ImageId`` (or a picture named at run time) found among the
game's textures and decoded (``uicore.picturedecode``) at the level that covers the size it is drawn at.

``CPictures(files).get(ref, size_px)`` is the entry, ``ref`` the draw list's ``SPictureRef``. The name rules: ``x.png`` is stored as ``x_0.dds``;
the ``fhd`` folder is stored as ``4k`` (docs/apps/ui-editor.md, "Pictures"). Needs numpy (the ``desktop`` extra).
"""

from __future__ import annotations

import re
import zlib

from ..uicore import picturedecode
from ..uicore.drawlist import SPictureRef
from ..uicore.picturedecode import SPicture, size_level
from . import previewdefaults

ICON_FOLDER = re.compile(r"/(?:icon[a-z_]*|3dicons|icons)/")  # where the games keep their icon pictures
GENERIC_WORDS = {"icon", "image", "picture", "texture", "dynamic", "sprite"}  # no help in choosing an icon
# [O] our stand-in for a picture the game fills at run time: per word of the slot's name ("": any other) the icon
# folders to take it from, as the running game drew them most (docs/ui/117/layout.md "Measured, open"; Anno 117
# 3.0.2: of 249 `2DHolder` pictures 161 came from these five folders, 23 from the portraits, of which 20 for `2DHolder_Cover`)
ICON_FOLDERS = (("portrait", ("/portraits/",)), ("profile", ("/portraits/",)), ("holdercover", ("/portraits/",)),
    ("logo", ("/logos/",)), ("emblem", ("/logos/",)),
    ("2dholder", ("/generic/", "/production_goods/", "/attributes/", "/religion/", "/building/")),
    ("production", ("/production_goods/",)),
    ("good", ("/production_goods/",)), ("status", ("/city_status/",)), ("need", ("/building/", "/generic/")),
    ("minimap", ("/hud_minimap/",)), ("", ("/icon_content/generic/", "/icon_content/attributes/")))  # fmt: skip


def candidates(image_id: str) -> list[str]:
    """The game paths a picture's name may be stored under, the likeliest first; a 4k copy before the 2k one (a
    small drawing size takes a small level of it)."""
    name = image_id.replace("\\", "/").lower().strip()
    stem = re.sub(r"\.(png|tga|jpg|dds)$", "", name)
    out = [f"{stem}_0.dds", f"{stem}.dds"]
    if stem.startswith("data/ui/fhd/"):
        out.insert(0, "data/ui/4k/" + stem[len("data/ui/fhd/") :] + "_0.dds")
    if "/2kimages/" in stem:
        out.insert(0, stem.replace("/2kimages/", "/4kimages/") + "_0.dds")
    if name.endswith((".png", ".tga", ".jpg")):
        out.append(name)  # the History Editions ship their pictures as plain files at the name
    return out


class CPictures:
    """Decoded pictures by name, kept; ``missing`` the names no texture was found for."""

    def __init__(self, files) -> None:
        self.m_files = files
        self._m_cache: dict[tuple[str, int], SPicture | None] = {}
        self.m_missing: set[str] = set()
        self.m_standins: set[str] = set()  # the run-time slots no game icon could stand in for
        self._m_samples: dict[tuple, SPicture | None] = {}
        self._m_icons: list[str] | None = None
        self.m_defaults = None  # the preview's ``previewdefaults.SDefaults`` (None: the campaign's)

    def get(self, ref: SPictureRef | None, size_px=(0.0, 0.0)) -> SPicture | None:
        """The picture a resolved reference names (``uicore.interfaces.IPictureSource``); None when the game has none."""
        name = ref.name if ref is not None else ""
        if not name:
            return None
        level = size_level(size_px)
        if (name, level) in self._m_cache:
            return self._m_cache[name, level]
        found = None
        for path in candidates(name):
            if self.m_files.m_tree.exists(path):
                found = picturedecode.decode(self.m_files.m_tree, name, path, level)
                if found is not None:
                    break
        if found is None:
            self.m_missing.add(name)
        self._m_cache[name, level] = found
        return found

    def sample(self, slot: str, size_px=(0.0, 0.0)) -> SPicture | None:
        """A real icon of the game for a picture slot the game fills at run time (docs/apps/ui-editor.md "Pictures"): the
        picture of the character the slot names (a portrait, an emblem: ``previewdefaults.picture_for``), else the
        icon whose file name shares the longest word with the slot's name, else one picked by the name; None when the
        game has no icon files (the canvas then draws its tile, and ``standins`` lists the slot)."""
        defaults = self.m_defaults or previewdefaults.CAMPAIGN_DEFAULTS
        key = (slot, defaults.key(), size_level(size_px))
        if key not in self._m_samples:
            named = previewdefaults.picture_for(slot, defaults)
            found = self.get(SPictureRef(named), size_px) if named else None
            path = None if found is not None else self._sample_path(slot)
            found = found or (self.get(SPictureRef(path), size_px) if path else None)
            self._m_samples[key] = found
            if found is None:
                self.m_standins.add(slot)
        return self._m_samples[key]

    def _icon_paths(self) -> list[str]:
        if self._m_icons is None:
            paths = getattr(self.m_files.m_tree, "m_paths", None) or ()
            self._m_icons = [path for path in paths if ICON_FOLDER.search(path) and path.endswith(("_0.dds", ".png"))]
        return self._m_icons

    def _sample_path(self, slot: str) -> str | None:
        """An icon for a run-time slot: one sharing the longest word of the slot's name, looked for in the folders the
        game chooses for such a name in their order (``ICON_FOLDERS``); without a match, one of the first of those
        folders that holds an icon, else of every icon folder."""
        icons = self._icon_paths()
        if not icons:
            return None
        low = slot.lower().replace("_", "")
        folders = next(folder_name for word, folder_name in ICON_FOLDERS if word in low)
        groups = [hits for hits in ([path for path in icons if name in path] for name in folders) if hits] or [icons]
        words = [
            candidate_word
            for candidate_word in re.findall(r"[A-Z]?[a-z]+|\d+", slot)
            if len(candidate_word) > 3 and candidate_word.lower() not in GENERIC_WORDS
        ]
        for group in groups:
            for word in sorted(words, key=len, reverse=True):
                hits = [path for path in group if word.lower() in path.rsplit("/", 1)[-1]]
                if hits:
                    return hits[zlib.crc32(slot.encode()) % len(hits)]
        return groups[0][zlib.crc32(slot.encode()) % len(groups[0])]

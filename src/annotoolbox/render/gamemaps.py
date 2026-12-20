"""The maps of many materials on the device once per file: an island's object parts name the same ``.dds`` files
over and over (a continental island's 891 parts held 13 GB of them, 3.2 GB distinct; island-117-view.md "Speed").

``CMapPool(rhi)`` holds one single-layer texture array per file, made at its first use and destroyed with its last,
and until then the levels of the file it will upload, once (``pending``); ``CPooledTable(material, pool)`` stands where a
``gametextures.CTextureTable`` stands for a material: each of its files is one of the bindless stand-in's arrays
(``gameadapt.CLASSES``, the first the null texture), its slots point at layer 0 of their file's array; it takes the
material's maps (``material.maps`` is empty after: a part not drawn yet held its own copy of each map).
"""

from __future__ import annotations

import itertools
from dataclasses import replace

import numpy as np

from . import gameadapt, gamedraw, gametextures

NULL = "<null>"  # the engine's null texture: white
_UNNAMED = itertools.count()  # a map of no known file: a key of its own, never given again (an id() would be)


MOST_DROPPED = 4  # the levels a map can lose at most [R] (quality.md "How the Texture level works")


class _CCoarser:
    """A stored map from its level ``skip`` down: what the device gets when the quality drops its finer levels."""

    def __init__(self, dds, skip: int) -> None:
        self.m_dds, self.m_skip = dds, skip
        i = dds.m_info
        self.m_info = replace(
            i, width_px=max(1, i.width_px >> skip), height_px=max(1, i.height_px >> skip), mips=i.mips - skip
        )

    def stored(self, level: int = 0, face: int = 0) -> bytes:
        return self.m_dds.stored(level + self.m_skip, face)

    def level(self, level: int = 0, face: int = 0):
        return self.m_dds.level(level + self.m_skip, face)


class _CKept:
    """A stored map's levels below the dropped ones, copied out of its file (the file let go): what a map waits in the
    pool as until its array is made (the dropped levels are not uploaded, so they are not kept either)."""

    def __init__(self, dds, dropped_levels: int) -> None:
        coarse = smaller(dds, dropped_levels)
        self.m_info = coarse.m_info
        self.m_levels = [bytes(coarse.stored(k)) for k in range(self.m_info.mips)]

    def stored(self, level: int = 0, face: int = 0) -> bytes:
        return self.m_levels[level]


def droppable(width_px: int, height_px: int, mips: int, dropped_levels: int) -> int:
    """How many of ``dropped_levels`` top levels a map of that size and ``mips`` levels loses, as the game drops them:
    both sides stay a multiple of 4, one level at least stays, ``MOST_DROPPED`` at most."""
    dropped = 0
    while dropped < min(dropped_levels, MOST_DROPPED, mips - 1):
        halved = (width_px >> (dropped + 1), height_px >> (dropped + 1))
        if any(not side or side % 4 for side in halved):
            break
        dropped += 1
    return dropped


def levels_dropped(quality) -> int:
    """The top levels the rendering ``quality`` (``render.quality.SQuality``; None: the best) drops from each map: the
    one reading of the game's Texture rule (``TEXTURE_DROP``) that the views' uploads share."""
    return getattr(quality, "dropped_levels", 0)


def smaller(dds, dropped_levels: int):
    """``dds`` without the top levels the quality drops (``droppable``; as it is when it loses none)."""
    if not dropped_levels or dds is None:
        return dds
    i = dds.m_info
    skip = droppable(i.width_px, i.height_px, i.mips, dropped_levels)
    return _CCoarser(dds, skip) if skip else dds


class CMapPool:
    """One texture array per map file on the device, counted by the tables that name it (module docstring)."""

    def __init__(self, rhi, dropped_levels: int = 0) -> None:
        self.m_rhi = rhi
        self.m_dropped_levels = dropped_levels  # of each map's top levels (``render.quality``)
        self.m_arrays: dict[str, object] = {}
        self.m_users: dict[str, int] = {}
        self.m_pending: dict[str, object] = {}  # path -> its ``DdsFile`` until its array is made

    def want(self, path: str, dds) -> None:
        """One more table names ``path``; its pixels kept once until its array is made."""
        self.m_users[path] = self.m_users.get(path, 0) + 1
        if path not in self.m_arrays and path != NULL and path not in self.m_pending:
            stored, _key = gametextures.map_kind(dds)
            self.m_pending[path] = _CKept(dds, self.m_dropped_levels) if stored else dds

    def take(self, batch, path: str) -> object:
        """The array of ``path`` (made from its pixels and uploaded in ``batch`` on first use)."""
        texture_array = self.m_arrays.get(path)
        if texture_array is None:
            if path == NULL:
                pixels = [np.full((4, 4, 4), 255, np.uint8)]
            else:
                dds = self.m_pending.pop(path)
                dds = dds if isinstance(dds, _CKept) else smaller(dds, self.m_dropped_levels)
                stored, _key = gametextures.map_kind(dds)
                pixels = [dds if stored else dds.level(0)]
            texture_array = self.m_arrays[path] = gametextures.class_array(self.m_rhi, batch, pixels)
        return texture_array

    def give_back(self, paths) -> None:
        """One table fewer names each of ``paths``; an array (or pixels) no table names is let go."""
        for path in paths:
            left = self.m_users.get(path, 0) - 1
            if left > 0:
                self.m_users[path] = left
                continue
            self.m_users.pop(path, None)
            self.m_pending.pop(path, None)
            texture_array = self.m_arrays.pop(path, None)
            if texture_array is not None:
                texture_array.destroy()

    def __len__(self) -> int:
        return len(self.m_arrays)

    def release(self) -> None:
        for texture_array in self.m_arrays.values():
            texture_array.destroy()
        self.m_arrays, self.m_users, self.m_pending = {}, {}, {}


class CPooledTable:
    """A material's maps as the bindless stand-in reads them from ``pool``: ``slots`` (parameter -> bindless index)
    and ``words`` (index -> array << 16, layer 0) at once, ``create`` the arrays bound (made in the pool when new);
    a material of more files than arrays reads the null texture for the rest (as ``CTextureTable``)."""

    def __init__(self, material: gamedraw.SMaterial, pool: CMapPool) -> None:
        self.m_pool = pool
        self.m_slots: dict[str, int] = {}
        self.m_words = np.zeros(gameadapt.SLOTS, np.uint32)
        self.m_files: list[str] = []  # the path of each array after the null one
        unnamed: dict[int, str] = {}  # the ids of maps alive here: a map named twice is one array
        for name, dds in material.maps.items():
            path = material.paths.get(name) or unnamed.setdefault(id(dds), f"<map {next(_UNNAMED)}>")
            if path not in self.m_files:
                if len(self.m_files) + 1 == gameadapt.CLASSES:
                    continue  # the parameter reads the null texture
                self.m_files.append(path)
                pool.want(path, dds)
            slot = len(self.m_slots) + 1
            self.m_slots[name] = slot
            self.m_words[slot] = (self.m_files.index(path) + 1) << 16
        pool.want(NULL, None)
        material.maps.clear()  # the pool's now
        self.m_is_made = False

    def create(self, rhi, batch) -> list:
        """The arrays to bind (``gameadapt.CLASSES`` of them: the null texture, the files, the null again)."""
        if self.m_is_made:
            raise RuntimeError("a pooled table's arrays are made once")
        null = self.m_pool.take(batch, NULL)
        out = [null] + [self.m_pool.take(batch, path) for path in self.m_files]
        self.m_is_made = True
        return out + [null] * (gameadapt.CLASSES - len(out))

    def drop_pixels(self) -> None:
        """Nothing to drop: the pool holds the pixels once until the arrays are made."""

    def release(self) -> None:
        """Give the files back to the pool (the last table that names one lets it go)."""
        self.m_pool.give_back([NULL, *self.m_files])
        self.m_files = []

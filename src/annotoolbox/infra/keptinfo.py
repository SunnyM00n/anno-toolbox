"""What the Toolbox keeps, counted by group for the Storage page and ``anno-toolbox toolbox info`` (docs/build-cache.md,
"Cleanup and caps").

``sizes(workspace)`` gives each group's files and bytes; ``clear_group`` deletes one group (the next use builds it
again, never different). A count walks the folders: run it off the window's thread.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from . import buildcache, keptclean, keptplace

INDEXES = "indexes"  # archive lists, UI and asset indexes, reference graphs: what a game build's entries are
PICTURES = "pictures"  # the gallery's thumbnails
MODELS = "models"  # the island editor's models and pictures (the workspace's ``editor-cache``)
SHADERS = "shaders"  # the compiled game shaders (``game-shaders*`` of the build cache)
GROUPS = (INDEXES, PICTURES, MODELS, SHADERS)
EDITOR_CACHE = "editor-cache"  # below the workspace
SHADER_STEPS = ("game-shaders", "game-shaders-manifest", "game-shaders-native", "shader-prebuild")  # under steps/


@dataclass(frozen=True)
class SSize:
    """One group's files and bytes."""

    files: int
    size_bytes: int


def _count(folders: list[Path]) -> SSize:
    files, total = 0, 0
    for folder in folders:
        for _used, size, _path in keptclean.files_of(folder):
            files, total = files + 1, total + size
    return SSize(files, total)


def folders_of(group: str, workspace: Path | str | None = None) -> list[Path]:
    """The folders a group's files lie in (the pictures group by its entries is counted in ``sizes``)."""
    if group == MODELS:
        return [Path(workspace) / EDITOR_CACHE] if workspace else []
    if group == SHADERS:
        return [buildcache.root() / name for name in SHADER_STEPS]
    if group == PICTURES:
        return [
            install / keptclean.PICTURES_FOLDER
            for game in keptclean.subfolders(keptplace.toolbox_root())
            for install in keptclean.subfolders(game)
        ]
    return [keptplace.toolbox_root()]


def sizes(workspace: Path | str | None = None) -> dict[str, SSize]:
    """Each group's files and bytes. The indexes are the toolbox root without the pictures; the pictures are the
    thumbnail folders and the entries of every kind of the pictures group."""
    pictures = keptclean.picture_files()
    picture = SSize(len(pictures), sum(size for _used, size, _path in pictures))
    everything = _count(folders_of(INDEXES))
    out = {
        INDEXES: SSize(max(everything.files - picture.files, 0), max(everything.size_bytes - picture.size_bytes, 0)),
        PICTURES: picture,
        MODELS: _count(folders_of(MODELS, workspace)),
        SHADERS: _count(folders_of(SHADERS)),
    }
    return out


def clear_group(group: str, workspace: Path | str | None = None) -> keptclean.SRemoved:
    """Delete one group's files (the pictures: every entry of the group; the indexes: every game build's entries).
    Files in use stay and are named in the result."""
    if group not in GROUPS:
        raise ValueError(f"unknown group {group!r}: one of {', '.join(GROUPS)}")
    if group == PICTURES:
        return keptclean.prune_pictures(0)
    if group == INDEXES:  # every build folder and index set of every install; the thumbnails under ``ui`` stay
        items = [
            keptclean.SUnused(path, keptclean.tree_size(path)[0], "older build")
            for game in keptclean.subfolders(keptplace.toolbox_root())
            for install in keptclean.subfolders(game)
            for path in keptclean.subfolders(install)
            if path.name != "ui"
        ]
        return keptclean.remove(items)
    items = [
        keptclean.SUnused(folder, keptclean.tree_size(folder)[0], "old copy") for folder in folders_of(group, workspace)
    ]
    return keptclean.remove([item for item in items if item.path.exists()], workspace)

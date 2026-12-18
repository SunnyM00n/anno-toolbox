"""Cleanup of what the Toolbox keeps (docs/build-cache.md, "Cleanup and caps").

``plan`` names what may go: builds beyond the current and one previous per game and install, installs whose folder is
gone, and the leftovers of the older layouts (``leftovers``, known names only). ``remove`` deletes it, whole folders
inside the cache root or the workspace's cache folders, never anything else; a folder in use is named and deleted at
the next start (``retry_pending``). ``prune_pictures`` holds the pictures under a size cap, least recently used first.
Nothing here runs by itself: the window asks, shows the sizes and the user confirms (``suite/cachestatus``).
"""

from __future__ import annotations

import os
import shutil
import time
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from . import buildcache, keptplace, keptstore

PENDING_FILE = "pending-delete.txt"  # one path a line: what could not be deleted while it was in use
PICTURES_CAP_BYTES = 10 * 1024**3  # 10 GB, decision 7 of toolbox-cache-design
TEST_FOLDER_MAX_BYTES = 2 * 1024 * 1024  # [I] a per-install folder this small holds an index of a synthetic tree
TEST_FOLDER_IDLE_S = 3600.0  # [I] and was not touched in the last hour (a run may be filling it)
TOUCH_EVERY_S = 3600.0  # [I] a read picture's time is renewed at most this often
WORKSPACE_FOLDERS = (
    "game-index",
    "asset-cache",
    "editor-cache",
)  # the only places of the workspace a removal may touch
PICTURES_FOLDER = "ui/thumbs"  # below an install's folder: the gallery's thumbnails, kept across builds
OLD_INDEX_FOLDERS = ("index", "index117")  # the per-archive indexes of a game's folder in the workspace's game-index
OLD_UI_FILES = ("ui-index.json", "ui-users.json")  # what the UI index kept there; field-names.json is the user's


@dataclass(frozen=True)
class SUnused:
    """One thing that may be deleted: a file or a folder, its size and why."""

    path: Path
    size_bytes: int
    why: str  # "older build" | "install gone" | "old lists" | "small source folder" | "old copy"


@dataclass(frozen=True)
class SRemoved:
    """What ``remove`` did: how many items went, the bytes freed, and the paths that were in use (kept for later)."""

    count: int
    freed_bytes: int
    busy: tuple[str, ...]


def tree_size(path: Path) -> tuple[int, float]:
    """(bytes, newest modification time) of a file or of everything below a folder; (0, 0) where there is none."""
    try:
        if path.is_file():
            st = path.stat()
            return st.st_size, st.st_mtime
    except OSError:
        return 0, 0.0
    total, newest = 0, 0.0
    for here, _folders, names in os.walk(path):
        for name in names:
            try:
                st = os.stat(os.path.join(here, name))
            except OSError:
                continue
            total += st.st_size
            newest = max(newest, st.st_mtime)
    return total, newest


def scan_builds() -> list[keptstore.SBuildSeen]:
    """Every build folder under the toolbox root, with the time its newest file was written."""
    seen: list[keptstore.SBuildSeen] = []
    root = keptplace.toolbox_root()
    for game in subfolders(root):
        for install in subfolders(game):
            for build in subfolders(install):
                if not keptplace.is_build_name(build.name):  # ``index``, ``index117``, ``ui``: shared by every build
                    continue
                seen.append(keptstore.SBuildSeen(game.name, install.name, build.name, tree_size(build)[1]))
    return seen


def subfolders(parent: Path) -> list[Path]:
    try:
        return sorted(child for child in parent.iterdir() if child.is_dir())
    except OSError:
        return []


def gone_installs() -> list[Path]:
    """The install folders whose ``source.json`` names a folder that is not there any more."""
    gone: list[Path] = []
    for game in subfolders(keptplace.toolbox_root()):
        for install in subfolders(game):
            source = keptplace.source_of(install)
            if source is not None and _is_reachable(Path(source["folder"])) and not Path(source["folder"]).exists():
                gone.append(install)
    return gone


def _is_reachable(folder: Path) -> bool:
    """Whether the drive or share ``folder`` lies on is there: an install on an unplugged drive is not gone."""
    anchor = folder.anchor
    return not anchor or Path(anchor).exists()


def leftovers(workspace: Path | str | None) -> list[SUnused]:
    """The leftovers of the older layouts, by known names only: the old lists, small idle per-install source folders (mostly test leftovers), and
    the workspace's old index folders. ``workspace`` None leaves the workspace's out."""
    found: list[SUnused] = []
    base = buildcache.cache_base()
    lists = [path for path in (base / "lists").glob("*.pkl") if path.is_file()]
    found += [SUnused(path, tree_size(path)[0], "old lists") for path in lists]
    now = time.time()
    for folder in subfolders(base):
        if buildcache.SOURCE_FOLDER.fullmatch(folder.name):
            size, newest = tree_size(folder)
            if size <= TEST_FOLDER_MAX_BYTES and now - newest >= TEST_FOLDER_IDLE_S:
                found.append(SUnused(folder, size, "small source folder"))
    found += _old_thumbnails()
    if workspace:
        found += _workspace_leftovers(Path(workspace))
    return found


def _old_thumbnails() -> list[SUnused]:
    """The ``<name>.png`` and ``<name>.json`` pairs of the thumbnails' earlier layout, moved with the folder and never
    read again (the pictures are ``.kept`` entries now); they count toward the cap."""
    found: list[SUnused] = []
    for game in subfolders(keptplace.toolbox_root()):
        for install in subfolders(game):
            found += _old_pairs(install / PICTURES_FOLDER)
    return found


def _old_pairs(folder: Path) -> list[SUnused]:
    return [_old(path) for pattern in ("*.png", "*.json") for path in folder.glob(pattern) if path.is_file()]


def _workspace_leftovers(workspace: Path) -> list[SUnused]:
    found: list[SUnused] = []
    for game in subfolders(workspace / "game-index"):
        for name in OLD_INDEX_FOLDERS:
            found.append(_old(game / name))
        found += [_old(game / "ui" / name) for name in OLD_UI_FILES]
        found += [_old(path) for path in game.glob("*-references.json")]
        found += _old_pairs(game / PICTURES_FOLDER)  # what the move left (the new place had a folder already)
    for name in ("files", "asset-index"):
        found.append(_old(workspace / "asset-cache" / name))
    return [item for item in found if item.size_bytes or item.path.exists()]


def _old(path: Path) -> SUnused:
    return SUnused(path, tree_size(path)[0], "old copy")


def plan(current: Mapping[tuple[str, str], str] | None = None, workspace: Path | str | None = None) -> list[SUnused]:
    """What may go now. ``current`` names the build folder of each (game, install) in use (``keptplace.folder_name``
    of its stamp), so it is never offered; without it the newest written is current."""
    gone = gone_installs()
    gone_names = {(path.parent.name, path.name) for path in gone}
    items = [SUnused(path, tree_size(path)[0], "install gone") for path in gone]
    seen = [entry for entry in scan_builds() if (entry.game, entry.install) not in gone_names]
    for entry in keptstore.superseded_builds(seen, current):
        path = keptplace.toolbox_root() / entry.game / entry.install / entry.build
        items.append(SUnused(path, tree_size(path)[0], "older build"))
    return items + leftovers(workspace)


def _real(path: Path) -> str:
    return os.path.normcase(os.path.realpath(path))


def _inside(path: Path, parents: list[Path], may_be_parent: tuple[Path, ...] = ()) -> bool:
    """Whether ``path`` lies below one of ``parents`` (or is one of ``may_be_parent``), the links of both sides
    resolved: a junction in the cache that leads elsewhere is outside."""
    resolved = _real(path)
    if any(resolved == _real(parent) for parent in may_be_parent):
        return True
    return any(resolved.startswith(_real(parent) + os.sep) for parent in parents)


def remove(items: list[SUnused], workspace: Path | str | None = None) -> SRemoved:
    """Delete ``items`` (only paths below the cache root, or of the workspace below ``game-index``, ``asset-cache`` and
    ``editor-cache``). A path that is in use stays, is named in the result and is written to the pending list for
    ``retry_pending``."""
    base = Path(workspace) if workspace else None
    allowed = [buildcache.cache_base()]
    if base is not None:
        allowed += [base / WORKSPACE_FOLDERS[0], base / WORKSPACE_FOLDERS[1], base / WORKSPACE_FOLDERS[2]]
    count, freed, busy = 0, 0, []
    for item in items:
        if not _inside(item.path, allowed, (base / WORKSPACE_FOLDERS[2],) if base is not None else ()):
            continue
        try:
            if item.path.is_dir():
                shutil.rmtree(item.path)
            else:
                item.path.unlink(missing_ok=True)
        except OSError:
            busy.append(str(item.path))
            continue
        count, freed = count + 1, freed + item.size_bytes
    if busy:
        _add_pending(busy)
    return SRemoved(count, freed, tuple(busy))


def _pending_file() -> Path:
    return keptplace.toolbox_root() / PENDING_FILE


def _add_pending(paths: list[str]) -> None:
    known = _read_pending()
    try:
        text = "\n".join(dict.fromkeys([*known, *paths])) + "\n"
        buildcache.write_atomic(_pending_file(), text.encode("utf-8"), is_synchronous=False)
    except OSError:
        pass


def _read_pending() -> list[str]:
    try:
        return [line for line in _pending_file().read_text(encoding="utf-8").splitlines() if line]
    except OSError:
        return []


def retry_pending(workspace: Path | str | None = None) -> SRemoved:
    """Delete what an earlier ``remove`` could not (called at the start); what is still in use stays listed."""
    names = _read_pending()
    result = remove([SUnused(Path(name), 0, "pending") for name in names], workspace)
    still = set(result.busy)
    left = [name for name in names if name in still]
    try:
        if left:
            buildcache.write_atomic(_pending_file(), ("\n".join(left) + "\n").encode("utf-8"), is_synchronous=False)
        else:
            _pending_file().unlink(missing_ok=True)
    except OSError:
        pass
    return result


def picture_files(extra_folders: Iterable[Path] = ()) -> list[tuple[float, int, Path]]:
    """(last used, size, file) of every entry of a kind of the pictures group below the toolbox root, and every file of
    ``extra_folders`` (the island editor's models and pictures)."""
    pictures = {kind.name for kind in keptstore.kinds() if kind.budget_group == "pictures"}
    found: list[tuple[float, int, Path]] = [file for folder in extra_folders for file in files_of(Path(folder))]
    for game in subfolders(keptplace.toolbox_root()):
        for install in subfolders(game):
            found += files_of(install / PICTURES_FOLDER)
            for build in subfolders(install):
                if not keptplace.is_build_name(build.name):
                    continue
                found += [file for kind in subfolders(build) if kind.name in pictures for file in files_of(kind)]
    return found


def files_of(folder: Path) -> list[tuple[float, int, Path]]:
    out: list[tuple[float, int, Path]] = []
    for here, _subfolders, names in os.walk(folder):
        for name in names:
            path = Path(here) / name
            try:
                st = path.stat()
            except OSError:
                continue
            out.append((st.st_mtime, st.st_size, path))
    return out


def touch(path: Path) -> None:
    """Note that a picture was used (its file's time stands for the last use), at most once in ``TOUCH_EVERY_S``."""
    try:
        if time.time() - path.stat().st_mtime >= TOUCH_EVERY_S:
            os.utime(path)
    except OSError:
        pass


def prune_pictures(cap_bytes: int = PICTURES_CAP_BYTES, extra_folders: Iterable[Path] = ()) -> SRemoved:
    """Delete the least recently used pictures (and files of ``extra_folders``) until the group is under ``cap_bytes``."""
    files = sorted(picture_files(extra_folders))
    total = sum(size for _used, size, _path in files)
    count, freed, busy = 0, 0, []
    for _used, size, path in files:
        if total <= cap_bytes:
            break
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        except OSError:
            busy.append(str(path))
            continue
        count, freed, total = count + 1, freed + size, total - size
    return SRemoved(count, freed, tuple(busy))

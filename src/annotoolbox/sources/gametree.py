"""Any installed Anno game as one tree of game paths: its archives in the game's own order, a mod folder or a folder of
loose files over them, and for each path the archive (or folder) it is read from.

``open_game(key, folder, cache)`` is the entry (117 by its archive map, 2070 by its overlay, the others by their
archive order: ``othergames.installs``); ``game_stamp`` says what changes with the game without opening it;
``CGameTree.over(folder)`` lays a mod folder on top, ``loose_tree`` reads a plain folder (``local_of`` then gives a
path's real file). ``origins`` names every archive that carries a path (the winner first), ``deleted`` the paths 117's
archive map takes away. Paths are keys: lower case, forward slashes (``overlay.normalize``). docs/tool-suite.md 6.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Iterable
from pathlib import Path

from ..formats.imagehead import CImageHeadError
from ..formats.packedmod import CPackedMod, CPackError, packed_folders
from ..formats.rda import CRdaError
from ..infra import keptplace, keptservice
from ..othergames import installs, linuxfinder
from ..paths import documents_dir
from . import textureintake2070
from .overlay import normalize

GAMES = {
    "anno117": "Anno 117",
    "anno1800": "Anno 1800",
    "anno2205": "Anno 2205",
    "anno2070": "Anno 2070",
    "anno1404": "Anno 1404",
    "anno1701": "Anno 1701",
}
DOCUMENTS = {key: game.documents for key, game in installs.GAMES.items() if game.documents}  # under Documents
EXES = {key: game.exes[0] for key, game in installs.GAMES.items()}  # relative to the install


class CGameFolderError(FileNotFoundError):
    """A game's folder is not set in the settings, or is not there; ``m_game`` is the game's key, so a window can
    offer to set the folder (``suite.widgets.gamefolder``)."""

    def __init__(self, game: str, message: str) -> None:
        super().__init__(message)
        self.m_game = game


class CGameTree:
    """A game's files by key: ``paths`` (sorted), ``exists``, ``read``, ``origin`` (where a path is read from);
    ``holders(key)`` lists every archive carrying a path (read order), ``deleted`` what the game has taken away."""

    def __init__(
        self,
        name: str,
        read: Callable[[str], bytes],
        paths: Iterable[str],
        origin: Callable[[str], str | None],
        game: str = "",
        holders: Callable[[str], list[str]] | None = None,
        deleted: Iterable[str] = (),
        stamp: str = "",
    ) -> None:
        self.m_name, self.m_game, self.m_stamp = name, game, stamp  # stamp: what changes when the files do
        self._m_read, self._m_origin, self._m_holders = read, origin, holders
        self.m_local_of: Callable[[str], Path | None] | None = None  # a key's real file, where the files are loose
        # a key's size in the game's own file, where ``read`` may give a replaced texture
        self.m_original_size_of: Callable[[str], tuple[int, int] | None] | None = None
        self.m_folder: Path | None = None  # the install it was opened from (its tools: the shader compiler)
        self.m_paths = sorted({normalize(path) for path in paths})
        self._m_known = set(self.m_paths)
        self.m_deleted = sorted({normalize(path) for path in deleted} - self._m_known)

    def exists(self, path: str) -> bool:
        return normalize(path) in self._m_known

    def read(self, path: str) -> bytes:
        if not self.exists(path):
            raise FileNotFoundError(path)
        return self._m_read(normalize(path))

    def origin(self, path: str) -> str | None:
        """The archive file (``data3.rda``) or the folder a path is read from; None when the game has no such file."""
        return self._m_origin(normalize(path)) if self.exists(path) else None

    def origins(self, path: str) -> list[str]:
        """Every archive (or folder) that carries ``path``: the one it is read from first, then the others it
        overrides, the latest first; a deleted path lists the archives that still carry it."""
        key = normalize(path)
        held = self._m_holders(key) if self._m_holders is not None else []
        winner = self.origin(key)
        rest = [entry for entry in reversed(held) if entry != winner]
        return ([winner] if winner else []) + rest

    def original_size(self, path: str) -> tuple[int, int] | None:
        """The size in pixels of the game's own picture where ``read`` may give a larger replacement; None where the
        file read is the game's (or no picture)."""
        return self.m_original_size_of(normalize(path)) if self.m_original_size_of is not None else None

    def local(self, path: str) -> Path | None:
        """The real file a path is read from when the tree is loose files (a folder, a mod folder), else None."""
        return self.m_local_of(normalize(path)) if self.m_local_of is not None and self.exists(path) else None

    def under(self, prefix: str) -> list[str]:
        """The keys below a folder (``data/graphics/``), in order."""
        prefix = normalize(prefix)
        return [path for path in self.m_paths if path.startswith(prefix)]

    def over(self, folder: Path, label: str = "") -> CGameTree:
        """This tree with the loose files of ``folder`` (a mod folder: its files win) laid over it."""
        top = loose_tree(folder, label)
        merged = CGameTree(
            f"{self.m_name} + {top.m_name}",
            lambda key: top.read(key) if top.exists(key) else self.read(key),
            [*self.m_paths, *top.m_paths],
            lambda key: top.origin(key) if top.exists(key) else self.origin(key),
            self.m_game,
            lambda key: [*self.origins(key)[::-1], *top.origins(key)],
            self.m_deleted,
            keptplace.stamp_of([], f"{self.m_stamp}|{top.m_stamp}"),
        )
        merged.m_local_of = lambda key: top.local(key) if top.exists(key) else None
        merged.m_original_size_of = lambda key: None if top.exists(key) else self.original_size(key)
        return merged


def loose_tree(folder: Path, label: str = "") -> CGameTree:
    """The files below ``folder`` by their path relative to it (a mod folder, an unpacked game, a test tree), then the
    members of the archives a packed mod's descriptor lists (a loose file wins)."""
    root = Path(folder)
    files = {normalize(file.relative_to(root).as_posix()): file for file in sorted(root.rglob("*")) if file.is_file()}
    archived = _archived_members(root, files)
    name = label or root.name

    def read(key: str) -> bytes:
        return files[key].read_bytes() if key in files else archived[key].read(key)

    tree = CGameTree(name, read, [*files, *archived], lambda key: name, stamp=keptplace.stamp_of(files.values()))
    tree.m_local_of = files.get
    return tree


def _archived_members(root: Path, loose: dict[str, Path]) -> dict[str, CPackedMod]:
    """The packed mod's archive members the loose files do not hold: path -> the view that reads it. A damaged
    descriptor or archive leaves its members out (the pack check names it)."""
    found: dict[str, CPackedMod] = {}
    for folder in packed_folders(root):
        try:
            view = CPackedMod(root, folder)
        except (CPackError, CRdaError, OSError):
            continue
        for member, _archive, _size in view.members():
            if (key := normalize(member)) not in loose:
                found.setdefault(key, view)
    return found


def _record(key: str) -> installs.SGame:
    if key not in GAMES:
        raise ValueError(f"unknown game {key!r}: one of {', '.join(GAMES)}")
    return installs.GAMES[key]


def user_dir(key: str) -> Path:
    """Where the game keeps its mods, logs and saves (the moved Documents folder included; off Windows the folder in
    the Wine prefix of an install found, ``othergames.linuxfinder``, else the one under Documents)."""
    if key not in DOCUMENTS:
        raise ValueError(f"{key} has no folder under Documents")
    if linuxfinder.applies() and (found := linuxfinder.user_dir(key)) is not None:
        return found
    return documents_dir() / DOCUMENTS[key]


def game_stamp(key: str, folder: Path) -> str:
    """What changes when the installed game ``key`` at ``folder`` does (its archives' names, sizes and times), read
    without opening an archive; a folder that is no install stamps its loose files."""
    folder = Path(folder)
    game = _record(key)
    archives = game.archives(folder) if game.present(folder) else []
    return (
        keptplace.stamp_of(archive for archive in archives if archive.is_file())
        if archives
        else keptplace.stamp_of(_some_files(folder))
    )


LOOSE_OPEN_FILES = 200_000  # the most a folder that is no install may hold to be read as loose files
LOOSE_STAMP_FILES = 2000  # a folder that is no install is stamped by its first files only: never a whole game folder


def _some_files(folder: Path, cap: int = LOOSE_STAMP_FILES) -> list[Path]:
    """Up to ``cap`` files below ``folder``, breadth first, so the top of a tree is always in."""
    found: list[Path] = []
    queue = [folder]
    while queue and len(found) < cap:
        try:
            with os.scandir(queue.pop(0)) as entries:
                for entry in sorted(entries, key=lambda x: x.name):
                    if entry.is_dir(follow_symlinks=False):
                        queue.append(Path(entry.path))
                    elif entry.is_file() and len(found) < cap:
                        found.append(Path(entry.path))
        except OSError:
            continue
    return found


def open_game(key: str, folder: Path, cache: Path | None = None, texture_intake: Path | None = None) -> CGameTree:
    """The installed game ``key`` (a key of ``GAMES``) at ``folder``; a folder without the game's archives is read as
    loose files. Opening indexes every archive (117: a few seconds). ``texture_intake``: a folder or archive of
    higher-resolution textures 2070's files are read from (docs/texture-intake.md; other games have no rules yet)."""
    folder = Path(folder)
    game = _record(key)
    if not game.present(folder):
        if len(_some_files(folder, LOOSE_OPEN_FILES + 1)) > LOOSE_OPEN_FILES:  # a drive root, a home folder
            raise ValueError(f"{folder} is no {key} install and holds more than {LOOSE_OPEN_FILES} files: not read")
        return _named(loose_tree(folder), key)
    index = game.index(folder, cache)
    stamp = game_stamp(key, folder)
    intake = textureintake2070.intake(texture_intake) if texture_intake and key == "anno2070" else None
    if intake is not None:
        index.m_intake = intake  # 2070's overlay: set before anything is read
        stamp = keptplace.stamp_of([], f"{stamp}|{intake.fingerprint()}")
    if hasattr(index, "holders"):  # 117's archive map
        found = CGameTree(
            GAMES[key], index.read, index.iter_paths(""), index.archive_of, key, index.holders, index.deleted(), stamp
        )
    else:  # an overlay of archives
        found = CGameTree(
            GAMES[key], index.read_bytes, index.iter_paths(), _archive_file(index), key, _candidates(index), (), stamp
        )
    found.m_folder = folder
    if intake is not None:
        found.m_original_size_of = _original_sizes(index)
    return found


def _build_lists(game: str, folder: Path) -> None:
    """Open the game so its archive list is built and kept (a build ahead after an update)."""
    open_game(game, folder, keptplace.install_folder_of(game, folder))


keptservice.register_ahead(keptservice.SAheadJob("archive-lists", tuple(GAMES), _build_lists, rank=0))


def _original_sizes(overlay) -> Callable[[str], tuple[int, int] | None]:
    def original_size(key: str) -> tuple[int, int] | None:
        try:
            return overlay.original_size(key)
        except CImageHeadError:  # a head that does not read: the picture's own size serves
            return None

    return original_size


def _archive_file(tree) -> Callable[[str], str | None]:
    def origin(key: str) -> str | None:
        found = tree.archive_file(key)
        return found.name if found is not None else None

    return origin


def _candidates(tree) -> Callable[[str], list[str]]:
    """Every archive of an overlay carrying a path, lowest priority first (``SourceTree.candidates``)."""

    def holders(key: str) -> list[str]:
        return [where.split("!", 1)[0] if "!" in where else name for name, where in tree.candidates(key)]

    return holders


def _named(tree: CGameTree, key: str) -> CGameTree:
    tree.m_game = key
    return tree

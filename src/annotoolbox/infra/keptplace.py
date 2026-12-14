"""Where the Toolbox keeps what it builds: ``<cache root>/toolbox/<game>/<install>/<build>/<kind>/`` (docs/build-cache.md,
"Where it lies").

``place_of(game, folder, build)`` names one game build of one install; ``SPlace.entry`` is the file of a kind's entry in
it and ``SPlace.key`` the key that entry is stored under. A ``source.json`` beside each install says which folder it
is for, so a folder of an install that is gone can be found (``keptclean``).
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from . import buildcache, keptstore

TOOLBOX_DIR = "toolbox"
SOURCE_FILE = "source.json"
ENTRY_SUFFIX = ".kept"
UNKNOWN = "unknown"  # the folder of a game or an install that the key does not name
_SAFE_NAME = re.compile(r"[0-9A-Za-z._-]{1,40}")
_BUILD_NAME = re.compile(r"[0-9a-f]{16}")  # ``stamp_of`` gives 16 hex digits, and ``folder_name`` hashes to as many


def toolbox_root() -> Path:
    """The folder of everything the Toolbox keeps (inside the cache root, ``ANNO2070_CACHE`` moves it)."""
    return buildcache.cache_base() / TOOLBOX_DIR


def folder_name(text: str) -> str:
    """``text`` as a folder name: itself when it is short and plain, else a hash of it."""
    if not text:
        return UNKNOWN
    return text if _SAFE_NAME.fullmatch(text) and text not in (".", "..") else buildcache.digest(text)[:16]


@dataclass(frozen=True)
class SPlace:
    """One game build of one install. ``folder`` is the install's folder as written, for ``remember``."""

    game: str
    install: str  # ``keptstore.install_id`` of the folder
    build: str  # the game's stamp (``sources.gametree.game_stamp``)
    folder: str = ""

    @property
    def install_folder(self) -> Path:
        return toolbox_root() / folder_name(self.game) / folder_name(self.install)

    @property
    def build_folder(self) -> Path:
        return self.install_folder / folder_name(self.build)

    def entry(self, kind: keptstore.SKind, name: str = "entry") -> Path:
        """The file of ``kind``'s entry ``name`` (one file per kind unless a kind keeps several)."""
        return self.build_folder / kind.name / f"{name}{ENTRY_SUFFIX}"

    def key(self, inputs: str, settings: tuple[tuple[str, str], ...] = (), pack: str = "") -> keptstore.SKey:
        """The key of an entry made in this place from ``inputs`` (the kind's own signature)."""
        return keptstore.SKey(inputs, self.game, self.install, self.build, settings, pack)


def stamp_of(files: Iterable[Path], extra: str = "") -> str:
    """What changes when any of ``files`` does (their names, sizes and times): the build a game's entries are kept
    under. A file that cannot be read is left out."""
    parts = [extra] if extra else []
    for file in sorted(files):
        try:
            stat_result = file.stat()
        except OSError:
            continue
        parts.append(f"{file.name}:{stat_result.st_size}:{stat_result.st_mtime_ns}")
    return hashlib.sha1("|".join(parts).encode()).hexdigest()[:16]


def place_of(game: str, folder: Path | str, build: str) -> SPlace:
    """The place of the game build ``build`` of the install at ``folder``."""
    return SPlace(game, keptstore.install_id(folder), build, str(Path(folder).absolute()))


def install_folder_of(game: str, folder: Path | str) -> Path:
    """The folder of everything kept for the install of ``game`` at ``folder`` (all its builds); one for an unset
    folder."""
    return SPlace(game, keptstore.install_id(folder) if str(folder) else "", "").install_folder


def place_of_key(key: keptstore.SKey) -> SPlace:
    """The place a key belongs to (what it names: game, install and build)."""
    return SPlace(key.game, key.install, key.build)


def entry_of(kind: keptstore.SKind, scope: str, key: keptstore.SKey) -> Path:
    """The file of a kind's entry for ``scope`` (what tells one entry of a kind from another: a list's roots), in the
    place the key names."""
    return place_of_key(key).entry(kind, buildcache.digest(scope)[:16])


def is_build_name(name: str) -> bool:
    """Whether a folder name in an install's folder is a build's (the 16 hex digits of a stamp), not one of what every
    build shares (``index``, ``index117``, ``ui``)."""
    return _BUILD_NAME.fullmatch(name) is not None


def build_folders(place: SPlace) -> list[Path]:
    """The build folders an install has on disk (the current build's too, once something was kept in it)."""
    try:
        return sorted(
            folder for folder in place.install_folder.iterdir() if folder.is_dir() and is_build_name(folder.name)
        )
    except OSError:
        return []


def remember(place: SPlace) -> None:
    """Write the install's ``source.json`` (its game and folder) unless it says so already; a failure to write is no
    failure."""
    if not place.folder:
        return
    path = place.install_folder / SOURCE_FILE
    wanted = {"game": place.game, "install": place.install, "folder": place.folder}
    try:
        if json.loads(path.read_text(encoding="utf-8")) == wanted:
            return
    except (OSError, ValueError):
        pass
    try:
        buildcache.write_atomic(path, json.dumps(wanted, indent=1).encode("utf-8"), is_synchronous=False)
    except OSError:
        pass


def source_of(install_folder: Path) -> dict | None:
    """What an install's ``source.json`` says (``game``, ``install``, ``folder``); None where it is missing, damaged or
    no object."""
    try:
        data = json.loads((install_folder / SOURCE_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) and isinstance(data.get("folder"), str) else None

"""An Anno 2070 installation as the game sees it: every path resolved through the archive override order.

The game mounts ``data0..5``, the language pack, ``patch1..8``, ``exedata``, the add-on and its language pack,
then ``patch9``, and a later archive replaces earlier files path by path (engine-notes "Anno 2070 archives";
``classify_archive`` ranks the names that way). The root is the ``maindata`` folder (or the install that holds
it), whose ``.rda`` files are read in place, or a folder with each archive extracted into a sub-folder of its
name (``Data0``, ``patch1``, ``eng0``); both can be mixed. A file inside an ``.rda`` is read directly when the
bytes suffice and extracted into the cache folder when a caller needs a real path (an external tool).
"""

from __future__ import annotations

import bisect
import fnmatch
import hashlib
import re
import threading
import time
import warnings
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from ..formats.imagehead import kind_of, read_head
from ..formats.rda import CRdaArchive
from ..infra import buildcache, keptplace, keptstore, listcache

if TYPE_CHECKING:  # the intake imports ``normalize`` from here
    from .textureintake import CTextureIntake, SReplacement

_ARCHIVE_RE = re.compile(
    r"""^(?:
        (?P<data>data)(?P<data_n>\d+)
      | (?P<exedata>exedata)
      | (?P<addon>addon)(?P<addon_n>\d+)
      | (?P<patch>patch)(?P<patch_n>\d+)
      | addon_(?P<alang>[a-z]{3})(?P<alang_n>\d+)
      | (?P<lang>[a-z]{3})(?P<lang_n>\d+)
    )$""",
    re.IGNORECASE | re.VERBOSE,
)

TEXTURE_EXTENSIONS = (".dds", ".png", ".jpg")
HELD_TRIES = 6  # [I] opens of an extracted file another process holds (wait_readable): 1.5 s of waits in all
HELD_WAIT_S = 0.1  # [I] the first wait; each further one is longer by as much
HELD_YOUNG_S = 60.0  # [I] a scanner holds a file it saw written for seconds; an older one is no longer held
_g_held_said = False  # a held file was said in this process (wait_readable)
# What ``listcache`` keeps of an overlay. Raise the format number when the code that builds the list changes
# (docs/build-cache.md, "Format numbers"; tests/sources/test_listformats.py fails until then).
LIST_KIND = keptstore.register(keptstore.SKind("overlay-index", 3, "install", False, "indexes", is_pickled=True))
STUDIO_PATH = re.compile(
    r"^[a-z]:/(?:[^/]+/)*?(?=(data|shared)/)", re.IGNORECASE
)  # a drive's path up to the game's folders


@dataclass(frozen=True)
class SArchive:
    """One archive (extracted folder or ``.rda`` file) and its place in the override order."""

    name: str
    path: Path
    rank: int
    language: str | None = None
    rda: CRdaArchive | None = None
    unique_id: str = ""  # names the archive's cache files; ``name`` repeats in 1404 (data0 in maindata and addon)

    @property
    def kind(self) -> str:
        return "rda" if self.rda is not None else "folder"

    @property
    def cache_id(self) -> str:
        return self.unique_id or self.name


def by_folder(source: str, folder: str, names: tuple[str, str]) -> str:
    """The second of ``names`` for an island file whose path (``source``) runs through ``folder`` (a southern or an
    underwater island's), else the first: an island in the editor has no place on a world map to select its set by."""
    return names[1] if f"/{folder}/" in source.replace("\\", "/").lower() else names[0]


def classify_archive(name: str) -> tuple[int, str | None] | None:
    """Return (rank, language) for an archive name, or None if unknown."""
    match = _ARCHIVE_RE.match(name)
    if not match:
        return None
    if match.group("data"):
        return 100 + int(match.group("data_n")), None
    if match.group("lang"):
        return 200 + int(match.group("lang_n")), match.group("lang").lower()
    if match.group("patch"):
        patch_number = int(match.group("patch_n"))
        return (300 if patch_number < 9 else 700) + patch_number, None  # patch9 is mounted after the add-on
    if match.group("exedata"):
        return 400, None
    if match.group("addon"):
        return 500 + int(match.group("addon_n")), None
    if match.group("alang"):
        return 600 + int(match.group("alang_n")), match.group("alang").lower()
    return None


class CLanguageError(ValueError):
    """The install has language packs, but not the one asked for, and more than one other: the message names them."""


def installed_languages(root: str | Path) -> list[str]:
    """The language packs (``eng``, ``ger`` ...) the install at ``root`` holds, the add-on's included; sorted."""
    found: set[str] = set()
    folder = archive_root(Path(root))
    if folder.is_dir():
        for child in folder.iterdir():
            info = (
                classify_archive(child.name if child.is_dir() else child.stem)
                if child.suffix.lower() != ".db"
                else None
            )
            if info is not None and info[1]:
                found.add(info[1])
    return sorted(found)


def language_for(root: str | Path, asked: str) -> str:
    """The language a conversion of the install at ``root`` reads: ``asked`` when its pack is installed or the install
    has no language packs at all; the only pack an install has when ``asked`` is not it; ``CLanguageError`` naming the
    packs when there are several and none is ``asked``."""
    have = installed_languages(root)
    if not have or asked.lower() in have:
        return asked
    if len(have) == 1:
        warnings.warn(
            f"the install at {root} has only the '{have[0]}' language pack, not '{asked}': the texts are 2070's {have[0]}",
            RuntimeWarning,
            stacklevel=2,
        )
        return have[0]
    raise CLanguageError(f"no language pack '{asked}' in {root}; found: {', '.join(have)}. Use --lang with one of them")


def is_addon_archive(name: str) -> bool:
    """Whether the archive is the add-on's (``addon0..1`` or its language pack ``addon_<lang>0..1``): the layers the
    base view leaves out (docs/branch-build.md 8.13)."""
    info = classify_archive(name)
    return info is not None and 500 <= info[0] < 700


def archive_root(root: str | Path) -> Path:
    """The folder holding the archives: ``root`` itself, or its ``maindata`` folder."""
    root = Path(root)
    if not CSourceTree._has_archives(root) and CSourceTree._has_archives(root / "maindata"):
        return root / "maindata"
    return root


def archive_paths(root: str | Path) -> list[Path]:
    """Every archive of an install (``.rda`` files and extracted folders with an archive's name), the language packs
    of every language included, without indexing any: what a run's fingerprint is taken over."""
    out = []
    for child in sorted(archive_root(root).iterdir()):
        name = child.name if child.is_dir() else child.stem if child.suffix.lower() == ".rda" else ""
        if name and classify_archive(name):
            out.append(child)
    return out


def archive_files(root: str | Path) -> list[Path]:
    """The files a fingerprint of an install is taken over: every archive of ``archive_paths``, and for an archive
    extracted into a folder the files in it (a folder's own time does not change with them)."""
    files: list[Path] = []
    for path in archive_paths(root):
        files += (
            [file_path for file_path in sorted(path.rglob("*")) if file_path.is_file()] if path.is_dir() else [path]
        )
    return files


def normalize(rel: str | Path, *, should_lower: bool = True, should_cut_studio_path: bool = False) -> str:
    """A game path as a key: forward slashes, no ``./``, leading or doubled slash (1800 writes ``maps//x.psd``),
    lower case unless ``should_lower`` is False; ``should_cut_studio_path`` cuts a path on the studio's machine (``d:/projects/anno8/game/
    data/x``, 117) back to its ``data/`` or ``shared/`` folder."""
    text = str(rel)
    if (
        not should_cut_studio_path
        and "\\" not in text
        and "//" not in text
        and not text.startswith(("/", "./"))
        and text == text.strip()
    ):
        return (
            text.lower() if should_lower else text
        )  # the usual key, already clean: the half-million of an install's list
    text = re.sub(r"/{2,}", "/", text.replace("\\", "/").strip())
    if should_cut_studio_path and (rooted := STUDIO_PATH.match(text)):
        text = text[rooted.end() :]
    while text.startswith("./"):
        text = text[2:]
    text = text.lstrip("/")
    return text.lower() if should_lower else text


def _find_nocase(base: Path, key: str) -> Path | None:
    """The file ``key`` (a lower-case game path) names below ``base``, whatever case its folders and file are
    written in on disk (the index keys are lower case; a case-sensitive file system needs the real spelling)."""
    here = base
    for part in key.split("/"):
        if not part:
            continue
        next_path = here / part
        if not next_path.exists():
            try:
                next_path = next((child for child in here.iterdir() if child.name.lower() == part), None)
            except OSError:
                return None
            if next_path is None:
                return None
        here = next_path
    return here if here.is_file() else None


def files_directly_in(tree, folder: str, suffix: str) -> dict[str, str]:
    """name (the file name without ``suffix``) -> game path of the files of ``tree`` directly in ``folder``, not in
    its subfolders, sorted by name. ``tree`` is anything with ``iter_paths(prefix, suffix=)``."""
    out = {}
    for path in tree.iter_paths(folder, suffix=suffix):
        rel = path[len(folder) :]
        if "/" not in rel:
            out[rel[: -len(suffix)]] = path
    return dict(sorted(out.items()))


def wait_readable(path: Path, *, is_young_only: bool = False) -> Path:
    """``path`` once it opens for reading. A scanner or a search indexer holds a file it saw written for a moment, and
    Windows refuses every other process meanwhile (run-state "A held folder"): retried ``HELD_TRIES`` times with a
    growing wait, and said once per process (``reset_held``). ``is_young_only``: a file kept from an earlier run (not
    written within ``HELD_YOUNG_S``) is returned as it is, without the open that costs 17 ms of scanning on Windows."""
    global _g_held_said
    if is_young_only:
        try:
            if time.time() - path.stat().st_mtime > HELD_YOUNG_S:
                return path
        except OSError:
            pass
    for attempt in range(HELD_TRIES):
        try:
            with path.open("rb"):
                return path
        except PermissionError:
            if attempt == HELD_TRIES - 1:
                raise
            if not _g_held_said:
                _g_held_said = True
                warnings.warn(f"{path} is held by another process; waiting for it", RuntimeWarning, stacklevel=2)
            time.sleep(HELD_WAIT_S * (attempt + 1))
    return path


_g_archives: dict[tuple[str, str, int, int], CRdaArchive] = {}  # (path, index folder, size, time) -> the archive
_g_archives_lock = threading.Lock()
ARCHIVES_KEPT = 128  # archive objects (each holds its parsed index) a process keeps; the oldest goes first


def shared_archive(path: Path, cache_dir: Path) -> CRdaArchive:
    """The archive at ``path`` as one object per process: the language packs open seven trees over the same archives,
    and each used to load the same index again (87 loads in one build). An archive replaced on disk (its size or time)
    is another object."""
    st = path.stat()
    key = (str(path), str(cache_dir), st.st_size, st.st_mtime_ns)
    with _g_archives_lock:
        found = _g_archives.pop(key, None)  # popped and put back last: the order is the use
        if found is None:
            found = CRdaArchive(path, cache_dir=cache_dir)
        _g_archives[key] = found
        while len(_g_archives) > ARCHIVES_KEPT:
            _g_archives.pop(next(iter(_g_archives)))
        return found


def reset_held() -> None:
    """Say the next held file again (``wait_readable``)."""
    global _g_held_said
    _g_held_said = False


def default_cache_dir(root: Path) -> Path:
    """Per-source cache folder for extracted files and archive indexes."""
    base = buildcache.cache_base()
    digest = hashlib.sha1(str(root.resolve()).lower().encode("utf-8")).hexdigest()[:10]
    return base / f"{root.name}-{digest}"


class CSourceTree:
    """Index of a 2070 installation honouring the archive order."""

    LIST_KIND = LIST_KIND  # the kind of its kept list; a tree with another rule for the index has its own

    def __init__(
        self,
        root: str | Path,
        language: str = "eng",
        cache_dir: str | Path | None = None,
        *,
        archives: list[SArchive] | None = None,
        skip: tuple[str, ...] = (),
        intake: CTextureIntake | None = None,
        place: keptplace.SPlace | None = None,
        only: tuple[str, ...] | None = None,
    ) -> None:
        """Index the 2070 install at ``root``; with ``archives`` given, index just those (``from_archives``);
        ``skip``: archive names (``patch9``) to leave out, such as the one the island editor wrote; ``intake``: a set
        of higher-resolution textures read in place of the game's (docs/texture-intake.md; None, the default: off).
        ``place`` (``installs.SGame.place``) says where the kept list lies; without it, it lies in the folder of
        lists. ``only``: the archive names to index of those found (a worker opens its run's tree, same layers)."""
        self.m_root = Path(root)
        self.m_place = place
        self.m_only = None if only is None else {name.lower() for name in only}
        self.m_intake = intake
        self.m_language = language.lower()
        self.m_skip = {name.lower() for name in skip}
        self.m_ignored_folders: list[str] = []
        if archives is None:
            if not self.m_root.is_dir():
                raise FileNotFoundError(f"source root is not a directory: {self.m_root}")
            self.m_root = archive_root(self.m_root)
        self.m_cache_dir = Path(cache_dir) if cache_dir else default_cache_dir(self.m_root)
        self.m_archives = archives if archives is not None else self._discover()
        # key -> (rank, archive index, stored path inside the archive / physical path)
        self._m_index: dict[str, tuple[int, int, str]] = {}
        self._m_rda_key_tables: dict[str, dict[str, str]] = {}
        self._m_keys_lock = threading.Lock()
        self.m_base_view: CSourceTree | None = None  # ``base_view``, made on the first ask
        # the index's keys in order, made by the first ``iter_paths``: the index is written only while it is built
        self._m_sorted_keys: list[str] | None = None
        self._build_index()

    @classmethod
    def from_archives(
        cls, files, cache_dir: str | Path | None = None, *, place: keptplace.SPlace | None = None
    ) -> CSourceTree:
        """The same lookups over archives given in their override order (later wins): the other games'
        installs (``othergames.installs``), whose archive names and order 2070's rules do not know. ``place``:
        where the kept list lies (``__init__``)."""
        files = [Path(file) for file in files if Path(file).is_file()]
        if not files:
            raise FileNotFoundError("no archives to read")
        root = files[0].parent
        cache = Path(cache_dir) if cache_dir else default_cache_dir(root)
        archives: list[SArchive] = []
        seen: set[str] = set()
        for rank, file in enumerate(files):
            uid = f"{file.parent.name}-{file.stem}"
            if uid in seen:  # the same folder and name under two roots
                uid = f"{uid}-{rank}"
            seen.add(uid)
            rda = CRdaArchive(file, cache_dir=cache / "index" / uid)
            archives.append(SArchive(file.stem, file, rank, None, rda, uid))
        return cls(root, "", cache, archives=archives, place=place)

    # Construction

    @staticmethod
    def _has_archives(folder: Path) -> bool:
        if not folder.is_dir():
            return False
        for child in folder.iterdir():
            if child.is_dir() or child.suffix.lower() == ".rda":
                if classify_archive(child.stem if child.is_file() else child.name):
                    return True
        return False

    def _discover(self) -> list[SArchive]:
        """The archives of ``root`` in rank order; a name that is no archive goes to ``ignored_folders``."""
        archives: list[SArchive] = []
        for child in sorted(self.m_root.iterdir()):
            if child.is_dir():
                name = child.name
            elif child.suffix.lower() == ".rda":
                name = child.stem
            else:
                continue
            if name.lower() in self.m_skip or (self.m_only is not None and name.lower() not in self.m_only):
                continue
            archive_info = classify_archive(name)
            if archive_info is None:
                self.m_ignored_folders.append(child.name)
                continue
            rank, language = archive_info
            if language is not None and language != self.m_language:
                continue
            rda = shared_archive(child, self.m_cache_dir / "index") if child.is_file() else None
            archives.append(SArchive(name, child, rank, language, rda))
        return sorted(archives, key=lambda archive: archive.rank)

    def _list_key(self) -> keptstore.SKey:
        """What the kept list was made from: the archives (an extracted folder by its listing), their order, the
        language and the skipped ones."""
        folders = [member.path for member in self.m_archives if member.rda is None]
        files = [member.path for member in self.m_archives if member.rda is not None]
        stamp = buildcache.digest(
            listcache.files_signature(files), *(listcache.folder_signature(folder) for folder in folders)
        )
        inputs = buildcache.digest(stamp, *(f"{m.name}:{m.rank}:{m.path}" for m in self.m_archives))
        settings = (("language", self.m_language), ("skip", ",".join(sorted(self.m_skip))))
        if self.m_place is not None:  # the game's own stamp names the folder; the listing above is the input signature
            return self.m_place.key(inputs, settings)
        return keptstore.SKey(inputs, install=keptstore.install_id(self.m_root), build=stamp, settings=settings)

    def _build_index(self) -> None:
        """The index: the kept list while the archives are the same, else read from them and kept (``LIST_KIND``,
        1701's tree has its own)."""
        key = self._list_key()
        scope = "|".join(
            [str(self.m_root), self.m_language, *sorted(self.m_skip), *(str(member.path) for member in self.m_archives)]
        )
        did_build = False

        def build() -> dict:
            nonlocal did_build
            did_build = True
            self._read_index()
            return self._list()

        if self.m_place is not None:
            keptplace.remember(self.m_place)
        kept = listcache.cached(self.LIST_KIND, scope, key, build)
        if not did_build and not self._take_list(kept):
            listcache.store(self.LIST_KIND, scope, key, build())

    def _read_index(self) -> None:
        for i, archive in enumerate(self.m_archives):  # ascending rank: later writes win
            if archive.rda is not None:
                for entry in archive.rda:
                    self._m_index[normalize(entry.path)] = (archive.rank, i, entry.path)
            else:
                base = archive.path
                for path in base.rglob("*"):
                    if path.is_file():
                        key = normalize(path.relative_to(base).as_posix())
                        self._m_index[key] = (archive.rank, i, str(path))

    def _list(self) -> dict[str, tuple[int, str | int]]:
        """The index as plain data for ``listcache``: the archive's place, and the stored path (0: the key itself)."""
        return {
            key: (archive_index, 0 if stored == key else stored)
            for key, (_rank, archive_index, stored) in self._m_index.items()
        }

    def _take_list(self, kept) -> bool:
        try:
            index = {
                key: (self.m_archives[archive_index].rank, archive_index, key if stored == 0 else stored)
                for key, (archive_index, stored) in kept.items()
            }
        except (AttributeError, TypeError, ValueError, IndexError):  # none kept, or not what ``_list`` writes
            return False
        self._m_index = index
        return True

    # The add-on's layers (docs/branch-build.md 8.13)

    @property
    def has_addon(self) -> bool:
        """Whether the tree mounts an add-on archive."""
        return any(is_addon_archive(archive.name) for archive in self.m_archives)

    def base_view(self) -> CSourceTree:
        """The tree without the add-on's layers: what the base game alone shows. A component converts the base from
        this view, so its output depends on the base's files only; a tree without an add-on is its own base view."""
        if not self.has_addon:
            return self
        if self.m_base_view is None:
            kept = [archive for archive in self.m_archives if not is_addon_archive(archive.name)]
            self.m_base_view = CSourceTree(
                self.m_root, self.m_language, self.m_cache_dir, archives=kept, intake=self.m_intake, place=self.m_place
            )
        return self.m_base_view

    def addon_paths(self, prefix: str = "", suffix: str | None = None) -> list[str]:
        """The paths an add-on archive supplies (new ones and the ones it replaces), sorted: the add-on's delta over
        the base view."""
        addon_ranks = {archive.rank for archive in self.m_archives if is_addon_archive(archive.name)}
        return [path for path in self.iter_paths(prefix, suffix) if self._m_index[path][0] in addon_ranks]

    def set_signatures(self) -> dict[str, str]:
        """What each content set reads of the install, as one digest: ``base`` over the base's archives, ``addon`` (only
        with an add-on) over the add-on's. The record keeps them per set, so a later run sees which set's input changed
        (docs/branch-build.md 8.13)."""

        def signature(archives: list[SArchive]) -> str:
            folders = [archive.path for archive in archives if archive.rda is None]
            files = [archive.path for archive in archives if archive.rda is not None]
            return buildcache.digest(
                listcache.files_signature(files),
                *(listcache.folder_signature(folder) for folder in folders),
                *(f"{archive.name}:{archive.rank}" for archive in archives),
            )

        addon = [archive for archive in self.m_archives if is_addon_archive(archive.name)]
        base = [archive for archive in self.m_archives if not is_addon_archive(archive.name)]
        return {"base": signature(base), **({"addon": signature(addon)} if addon else {})}

    # Lookups

    def __len__(self) -> int:
        return len(self._m_index)

    def _hit(self, rel: str | Path) -> tuple[SArchive, str] | None:
        hit = self._m_index.get(normalize(rel))
        if hit is None:
            return None
        return self.m_archives[hit[1]], hit[2]

    def _replacement(self, rel: str | Path) -> SReplacement | None:
        """The intake's accepted replacement of a path the game has; None without an intake, a file or a pass."""
        if self.m_intake is None:
            return None
        key = normalize(rel)
        if key not in self._m_index:
            return None
        return self.m_intake.accepted(key, lambda: self._read_game(key))

    def texture_scale(self, rel: str | Path) -> int:
        """How many pixels of the replacement stand for one of the game's file along a side; 1 without one."""
        replaced = self._replacement(rel)
        return replaced.scale if replaced is not None else 1

    def original_size(self, rel: str | Path) -> tuple[int, int] | None:
        """The game's file's size in pixels from its head, replaced or not; None for a path it lacks or no picture
        (``imagehead.CImageHeadError`` for a picture whose head does not read)."""
        key = normalize(rel)
        kind = kind_of(key)
        if kind is None or key not in self._m_index:
            return None
        return read_head(self._read_game(key), kind).size_px

    def resolve(self, rel: str | Path) -> Path | None:
        """Return a real file for the path, extracting from an archive if needed."""
        if self.m_intake is not None and (replaced := self._replacement(rel)) is not None:
            return self.m_intake.path(replaced.key)
        hit = self._hit(rel)
        if hit is None:
            return None
        archive, stored = hit
        if archive.rda is None:
            return Path(stored)
        return self._materialize(archive, stored)

    def _materialize(self, archive: SArchive, stored: str) -> Path:
        assert archive.rda is not None
        entry = archive.rda.entries[stored]
        relative = normalize(stored)
        if ".." in relative.split("/") or re.match(r"[a-z]:|/", relative):  # a hostile archive's path leaving the cache
            raise ValueError(f"{archive.name}: the path {stored!r} leaves the cache folder")
        dest = self.m_cache_dir / "files" / archive.cache_id / relative
        try:
            # an archive replaced after the extraction (a game update) leaves a stale file of the same size
            is_kept = dest.stat().st_size == entry.size and dest.stat().st_mtime_ns >= archive.path.stat().st_mtime_ns
            is_stale = not is_kept
        except OSError:
            is_kept = is_stale = False
        if is_kept:
            return wait_readable(dest, is_young_only=True)
        dest.parent.mkdir(parents=True, exist_ok=True)
        data = archive.rda.read(stored)
        if is_stale:
            buildcache.write_atomic(dest, data, is_synchronous=False)
        else:  # never over a copy another worker made meanwhile, which a third may be reading
            buildcache.write_new(dest, data)
        return wait_readable(dest)

    def locate(self, rel: str | Path) -> str | None:
        """Describe where the path comes from without extracting anything."""
        if (replaced := self._replacement(rel)) is not None:
            return replaced.source
        hit = self._hit(rel)
        if hit is None:
            return None
        archive, stored = hit
        return stored if archive.rda is None else f"{archive.path.name}!{stored}"

    def exists(self, rel: str | Path) -> bool:
        return normalize(rel) in self._m_index

    def archive_of(self, rel: str | Path) -> str | None:
        hit = self._hit(rel)
        return hit[0].name if hit else None

    def archive_file(self, rel: str | Path) -> Path | None:
        """The archive file (or folder) the path is read from."""
        hit = self._hit(rel)
        return hit[0].path if hit else None

    def entry_of(self, rel: str | Path):
        """The ``SRdaEntry`` the path is read from (its timestamp, size), or None for a folder or a missing path."""
        hit = self._hit(rel)
        return hit[0].rda.entries.get(hit[1]) if hit and hit[0].rda is not None else None

    def candidates(self, rel: str | Path) -> list[tuple[str, str]]:
        """Every archive that carries this path, lowest priority first."""
        key = normalize(rel)
        out = []
        for archive in self.m_archives:
            if archive.rda is not None:
                if (stored := self._rda_keys(archive).get(key)) is not None:
                    out.append((archive.name, f"{archive.path.name}!{stored}"))
            elif (candidate := _find_nocase(archive.path, key)) is not None:
                out.append((archive.name, str(candidate)))
        return out

    def _rda_keys(self, archive: SArchive) -> dict[str, str]:
        """An archive's normalised path -> stored path, made on the first ask (``candidates`` is a diagnostic)."""
        table = self._m_rda_key_tables.get(archive.cache_id)
        if table is None:
            with self._m_keys_lock:  # the first ask takes seconds on 1800: a second thread waits for it, not repeats it
                table = self._m_rda_key_tables.get(archive.cache_id)
                if table is None:
                    table = {}
                    for entry in archive.rda:
                        table.setdefault(normalize(entry.path), entry.path)
                    self._m_rda_key_tables[archive.cache_id] = table
        return table

    def read_bytes(self, rel: str | Path) -> bytes:
        if self.m_intake is not None and (replaced := self._replacement(rel)) is not None:
            return self.m_intake.read_bytes(replaced.key)
        return self._read_game(rel)

    def _read_game(self, rel: str | Path) -> bytes:
        """The game's own file at the path, never a replacement."""
        hit = self._hit(rel)
        if hit is None:
            raise FileNotFoundError(rel)
        archive, stored = hit
        if archive.rda is None:
            return Path(stored).read_bytes()
        return archive.rda.read(stored)

    def read_text(self, rel: str | Path, encoding: str = "utf-8", errors: str = "replace") -> str:
        return self.read_bytes(rel).decode(encoding, errors)

    def cache_stamps(self) -> list[str]:
        """What a cache key of work done from this tree takes besides the archives: the intake's fingerprint, nothing
        without one (so those keys stay as they are)."""
        return [] if self.m_intake is None else [self.m_intake.fingerprint()]

    def texture_intake_report(self) -> list[SReplacement]:
        """Every file of the intake's set with its state (``textureintake.SReplacement``); empty when it is off."""
        if self.m_intake is None:
            return []
        return self.m_intake.report(lambda key: self._read_game(key) if key in self._m_index else None)

    def iter_paths(self, prefix: str = "", suffix: str | None = None) -> Iterator[str]:
        prefix = normalize(prefix)
        suffix = suffix.lower() if suffix else None
        keys = self._m_sorted_keys
        if keys is None:
            keys = self._m_sorted_keys = sorted(self._m_index)
        for position in range(bisect.bisect_left(keys, prefix), len(keys)):  # those with the prefix are neighbours
            key = keys[position]
            if not key.startswith(prefix):
                break
            if suffix and not key.endswith(suffix):
                continue
            yield key

    def glob(self, pattern: str) -> list[str]:
        pattern = normalize(pattern)
        return sorted(k for k in self._m_index if fnmatch.fnmatchcase(k, pattern))

    def resolve_texture(self, rel: str | Path) -> Path | None:
        """Resolve a texture reference to a real file (see :meth:`texture_key`)."""
        key = self.texture_key(rel)
        return self.resolve(key) if key else None

    def texture_key(self, rel: str | Path) -> str | None:
        """Return the indexed key a texture reference maps to, or None.

        Configs reference textures as ``maps/foo_diff.png`` but the archives ship
        them as ``maps/foo_diff_0.dds`` (mip 0) with ``_1`` and ``_2`` as smaller
        levels. Try the literal path first, then the shipped variants.
        """
        key = normalize(rel)
        if key in self._m_index:
            return key
        stem, _dot, _ext = key.rpartition(".")
        if not stem:
            return None
        for extension in TEXTURE_EXTENSIONS:
            for variant in (f"{stem}_0{extension}", f"{stem}{extension}"):
                if variant in self._m_index:
                    return variant
        return None

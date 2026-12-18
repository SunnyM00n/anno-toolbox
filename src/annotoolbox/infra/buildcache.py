"""Content-addressed caches of the slow, deterministic build steps (docs/build-cache.md).

A step (a texconv run, an ffmpeg encode, a whole island) is keyed by a hash of everything
that decides its output: the input bytes, its parameters, the identity of the external tool and the source of
the modules that make the step (``code_version``). A hit returns the bytes the step produced before, so a
cached build is byte-identical to a fresh one. ``--no-cache`` (or ``ANNO2070_NO_CACHE=1``) bypasses it.
"""

from __future__ import annotations

import ast
import functools
import hashlib
import json
import os
import re
import shutil
import struct
import sys
import tempfile
import threading
import time
from collections import Counter
from collections.abc import Iterable
from pathlib import Path

from ..paths import FORMAT_DATA_DIR, FORMAT_DATA_FOLDERS, PACKAGE_DIR, REPO_ROOT, cache_dir

ENV_DISABLE = "ANNO2070_NO_CACHE"
CACHE_ENV_VAR = "ANNO2070_CACHE"
PACKAGE = __name__.partition(".")[0]
STEPS_DIR = "steps"
BLOBS_DIR = "blobs"
# what `cache clear` knows: name -> folders under the cache root; "sources" also covers each install's own folder,
# `<root name>-<10 hex>` (overlay.default_cache_dir), where a tree without --cache keeps its files and indexes
GROUPS = {
    "bc7": ("bc7",),
    "steps": (STEPS_DIR, BLOBS_DIR),
    "lists": ("lists",),  # infra/listcache.py: the lists a tree without a game place keeps
    "toolbox": ("toolbox",),  # infra/keptplace.py: everything the Toolbox keeps per game, install and build
    "pipelines": ("pipelines",),  # render/nativegpu.py: the island view's pipeline library per adapter
    "sources": ("files", "index", "index117"),
}
SOURCE_FOLDER = re.compile(r".+-[0-9a-f]{10}")
# The content switches (docs/content-from-scratch.md) -> the module that reads each; a step whose code closure holds
# the module carries the switch in ``code_version`` (tests/infra/test_buildcache.py ties each name to its module)
CONTENT_SWITCHES = {
    "ANNO_OWN_CONTENT": "mod.owncontent",
    "ANNO_OWN_MAP_FRAME": "world.maptemplate.framebuild",
    "ANNO_OWN_NODE_BASES": "sound.ownbases",
    "ANNO_OWN_VANILLA": "mod.ownvanilla",
    "ANNO_OWN_WIDGETS": "ui.ownwidgets",
    "ANNO_FLAT_PAMSY": "sound.charvoice2070",
    "ANNO_QUAY_POLYGON": "buildings.quay2070",
    "ANNO_UI_BLEND_COMPENSATION": "ui.blendfit",
    "ANNO_UI_DISPLAY_BLEND": "ui.displayblend",
}
# the value a switch has when it is unset: the key carries a switch only when its value differs from it
_DEFAULT_VALUES = {"ANNO_UI_BLEND_COMPENSATION": "1"}  # on unless "0"; every other switch is off unless set


class CCacheError(ValueError):
    """A cache entry that cannot be read back whole (truncated, damaged)."""


_g_stats: Counter[str] = Counter()
_lock = threading.Lock()


def enabled() -> bool:
    return os.environ.get(ENV_DISABLE, "") in ("", "0")


def disable() -> None:
    """Bypass every cache for this process and the processes it starts."""
    os.environ[ENV_DISABLE] = "1"


def cache_base() -> Path:
    """The cache folder (``CACHE_ENV_VAR``, else the tool's cache folder)."""
    env = os.environ.get(CACHE_ENV_VAR)
    return Path(env) if env else cache_dir()


def root() -> Path:
    return cache_base() / STEPS_DIR


# Keys


def digest(*parts: bytes | str | int | float | None) -> str:
    """SHA-256 over the parts, each length-prefixed so that ("ab", "c") and ("a", "bc") differ."""
    hasher = hashlib.sha256()
    for part in parts:
        raw = b"\0none" if part is None else part if isinstance(part, bytes) else str(part).encode("utf-8")
        hasher.update(struct.pack("<Q", len(raw)))
        hasher.update(raw)
    return hasher.hexdigest()


@functools.lru_cache(maxsize=64)
def _file_digest(path: str, size_bytes: int, mtime_ns: int) -> str:
    return file_sha(Path(path))


def file_digest(path: Path) -> str:
    """The content hash of a file (an external tool), remembered while its size and time stay."""
    st = Path(path).stat()
    return _file_digest(str(path), st.st_size, st.st_mtime_ns)


def _imports(source: str, module: str) -> set[str]:
    """Dotted names (without the package) of the package modules the source of ``module`` imports, relative
    (``from ..mod import x``) or absolute (``from annotoolbox.mod import x``); a name may also be an object
    of a module, the caller sorts that out."""
    package = module.split(".")[:-1]
    found: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found.update(alias.name.partition(".")[2] for alias in node.names if alias.name.startswith(PACKAGE + "."))
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.level:  # relative: climb level-1 packages from the module's own, then descend node.module
            if node.level - 1 > len(package):
                continue
            base = package[: len(package) - (node.level - 1)] + (node.module.split(".") if node.module else [])
        elif node.module and node.module.split(".")[0] == PACKAGE:
            base = node.module.split(".")[1:]
        else:
            continue
        if base:
            found.add(".".join(base))
        found.update(".".join([*base, alias.name]) for alias in node.names)
    return found


def _package_dir() -> Path:
    return PACKAGE_DIR


def _repo_dir() -> Path:
    return REPO_ROOT


def _data_names(source: str) -> list[tuple[str, str]]:
    """The data files a module's source names for ``code_version``: ``("format", name)`` for each
    ``format_data("<name>")`` it reads, ``("repo", pattern)`` for each checkout path or pattern of its ``CODE_DATA``."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant):
            called = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
            if called == "format_data" and isinstance(node.args[0].value, str):
                found.append(("format", node.args[0].value))
        elif isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "CODE_DATA" for t in node.targets):
            found += [("repo", str(pattern)) for pattern in ast.literal_eval(node.value)]
    return found


def _data_files(kind: str, name: str) -> list[tuple[str, Path]]:
    """(label, path) of every file a ``code_version`` data name stands for, in label order; ``kind`` "package" is
    a package's own data folder (every file under it)."""
    if kind == "format":
        shipped = _package_dir() / FORMAT_DATA_DIR / name
        path = shipped if shipped.is_file() else _repo_dir() / FORMAT_DATA_FOLDERS.get(name, "docs/formats") / name
        return [(f"format:{name}", path)] if path.is_file() else []
    base = _repo_dir() if kind == "repo" else _package_dir()
    if kind == "repo":
        found = [path for path in base.glob(name) if path.is_file()]
    else:
        found = [path for path in (base / name).rglob("*") if path.is_file()] if (base / name).is_dir() else []
    return sorted((f"{kind}:{path.relative_to(base).as_posix()}", path) for path in found)


def _source_path(folder: Path, name: str) -> Path | None:
    path = folder / (name.replace(".", "/") + ".py")
    if path.is_file():
        return path
    path = folder / name.replace(".", "/") / "__init__.py"  # a subpackage, or a name imported from a module
    return path if path.is_file() else None


@functools.cache
def code_version(*modules: str) -> str:
    """A hash of the source of ``modules`` and of every module of this package they import, however deep, and of
    the data files those modules read (build-cache "Rules"): an edit to any of them makes the cached outputs of
    the step stale. Names are dotted module names without the package (``islands.islandbatch``). A frozen
    program has no source to hash: ``frozen_version`` stands for it."""
    if getattr(sys, "frozen", False):
        return frozen_version(*modules)
    folder = _package_dir()
    todo, sources, data = list(modules), {}, set[tuple[str, str]]()
    while todo:
        name = todo.pop()
        if name in sources:
            continue
        path = _source_path(folder, name)
        sources[name] = path
        if path is None:
            continue
        source = path.read_text(encoding="utf-8")
        todo += _imports(source, name)
        data.update(_data_names(source))
        package = name.rpartition(".")[0] if path.name != "__init__.py" else name
        data.add(("package", (package.replace(".", "/") + "/" if package else "") + "data"))
    hasher = hashlib.sha256()
    for name, path in sorted(sources.items()):
        if path is not None:
            hasher.update(name.encode() + b"\0" + path.read_bytes().replace(b"\r\n", b"\n"))
    for kind, data_name in sorted(data):
        for label, path in _data_files(kind, data_name):
            st = path.stat()
            hasher.update(b"\1" + label.encode() + b"\0" + _text_digest(str(path), st.st_size, st.st_mtime_ns).encode())
    for switch in content_switches(sources):  # a switch changes what the same source writes; none on adds nothing
        hasher.update(b"\2" + switch.encode())
    return hasher.hexdigest()[:20]


def content_switches(modules: Iterable[str] | None = None) -> list[str]:
    """The content switches that differ from their default as ``NAME=value``: only those whose module is among
    ``modules`` (a step's code closure; all of them without). A "0" of an off-by-default switch is its default."""
    found = []
    for name, module in CONTENT_SWITCHES.items():
        value = os.environ.get(name, "")
        default = _DEFAULT_VALUES.get(name, "")
        is_default = value in ("", "0") if default == "" else value in ("", default)
        if not is_default and (modules is None or module in modules):
            found.append(f"{name}={value}")
    return sorted(found)


@functools.lru_cache(maxsize=256)
def _text_digest(path: str, size_bytes: int, mtime_ns: int) -> str:
    """A data file's hash with its line ends made LF (a checkout may have CRLF), kept while its size and time stay."""
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def frozen_version(*modules: str) -> str:
    """The code version of a frozen program: its package version and the content of its executable, which carries
    the compiled modules (so every build differs, an upgrade to the same version number included)."""
    from .. import __version__

    return digest("frozen", __version__, file_digest(Path(sys.executable)), *modules)[:20]


def fingerprint(paths: list[Path]) -> str:
    """Names, sizes and times of the files an input tree is made of (a game's archives): it changes with a patch."""
    parts: list[str | int] = []
    for path in sorted(paths):
        st = Path(path).stat()
        parts += [Path(path).name, st.st_size, st.st_mtime_ns]
    return digest(*parts)


@functools.cache
def libs_version() -> str:
    """The versions of the libraries whose arithmetic a cached image or grid depends on."""
    found = []
    for name in ("PIL", "numpy", "scipy"):
        try:
            found.append(f"{name}={__import__(name).__version__}")
        except ImportError:
            found.append(f"{name}=none")
    return ",".join(found)


# Entries


def pack(files: dict[str, bytes]) -> bytes:
    out = [struct.pack("<I", len(files))]
    for name, data in files.items():
        raw = name.encode("utf-8")
        out += [struct.pack("<II", len(raw), len(data)), raw, data]
    return b"".join(out)


def unpack(blob: bytes) -> dict[str, bytes]:
    """The files of a ``pack`` blob; ``CCacheError`` for a short or damaged one (a slice past the end gives no error)."""
    try:
        (count,) = struct.unpack_from("<I", blob)
        at, out = 4, {}
        for _ in range(count):
            name_length, size_bytes = struct.unpack_from("<II", blob, at)
            at += 8
            if at + name_length + size_bytes > len(blob):
                raise CCacheError(f"entry ends at byte {len(blob)}, its file {len(out) + 1} needs more")
            name = blob[at : at + name_length].decode("utf-8")
            out[name] = blob[at + name_length : at + name_length + size_bytes]
            at += name_length + size_bytes
    except (struct.error, UnicodeDecodeError) as error:
        raise CCacheError(f"damaged entry: {error}") from error
    if at != len(blob):
        raise CCacheError(f"entry has {len(blob) - at} bytes after its files")
    return out


def _entry(namespace: str, key: str) -> Path:
    return root() / namespace / key[:2] / key


def _replace(source: str, dest: Path) -> None:
    """``os.replace`` that waits out a reader (or a virus scanner) holding the target open on Windows."""
    for attempt in range(8):
        try:
            os.replace(source, dest)
            return
        except PermissionError:
            if attempt == 7:
                raise
            time.sleep(0.05 * (attempt + 1))


def read_kept(path: Path, match: dict) -> dict | None:
    """A JSON index kept by ``write_kept``, or None when there is none, it is unreadable or it was made for other
    inputs: ``match`` holds the keys (a version, a stamp, parameters) that must equal the stored ones."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or any(key not in data or data[key] != value for key, value in match.items()):
        return None
    return data


def write_kept(path: Path, data: dict) -> None:
    """Keep a JSON index (whole or not at all, folder made)."""
    write_atomic(Path(path), json.dumps(data).encode("utf-8"))


def write_atomic(path: Path, data: bytes, is_synchronous: bool = True) -> None:
    """Whole or not at all, and a name of its own per process: two runs on one file never meet half a file.
    ``sync`` False skips the flush to disk, for files a later run makes again (extracted cache entries)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, part = tempfile.mkstemp(dir=path.parent, suffix=".part")
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(data)
            if is_synchronous:
                file.flush()
                os.fsync(file.fileno())  # a crash must not leave a renamed but empty file
        _replace(part, path)
    except BaseException:
        Path(part).unlink(missing_ok=True)
        raise


def write_new(path: Path, data: bytes) -> bool:
    """``data`` written to ``path`` whole, unless a file lies there already (another process made it meanwhile): that
    one is kept, never replaced under a process reading it (Windows refuses the open then). Returns whether this call
    wrote the file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, part = tempfile.mkstemp(dir=path.parent, suffix=".part")
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(data)
        try:
            os.link(part, path)  # made whole in one step, and only where nothing is
        except FileExistsError:
            return False
        except OSError:  # a file system without hard links
            _replace(part, path)
        return True
    finally:
        Path(part).unlink(missing_ok=True)


def copy_atomic(source: Path, dest: Path) -> None:
    """``source`` copied to ``dest`` whole or not at all (a copy of its own name beside it, then moved over it); for
    files too big to hold in memory."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, part = tempfile.mkstemp(dir=dest.parent, suffix=".part")
    os.close(fd)
    try:
        shutil.copy2(source, part)
        _replace(part, dest)
    except BaseException:
        Path(part).unlink(missing_ok=True)
        raise


_g_linked: dict[tuple[int, int], tuple[str, int, int]] = {}  # (device, file id) of a linked blob -> (hash, size, time)
_g_link_paths: dict[str, tuple[int, int]] = {}  # where this process linked a blob -> its (device, file id)


def link_file(source: Path, dest: Path, sha: str) -> bool:
    """``source`` (a blob named by ``sha``) made available at ``dest`` without copying its bytes: a hard link, or a
    copy when the volumes differ, the link limit is reached or the file system has no links. True when linked. A
    linked file must never be written through (that would change the blob): ``unlink_under`` makes its files
    a copy of its own again before a caller writes into the folder (docs/island-build.md, "One store")."""
    try:
        os.link(source, dest)
        st = os.stat(dest)
    except OSError:
        shutil.copyfile(source, dest)
        return False
    with _lock:
        _g_linked[(st.st_dev, st.st_ino)] = (sha, st.st_size, st.st_mtime_ns)
        _g_link_paths[str(dest)] = (st.st_dev, st.st_ino)
    return True


def linked_sha(path: Path) -> str | None:
    """The content hash of a file this process linked from a blob (``link_file``) without reading it, None for
    any other file, or when its size or time no longer are the blob's, or it has no other link (a file system
    hands a deleted file's id to a new one)."""
    try:
        st = os.stat(path)
    except OSError:
        return None
    with _lock:
        found = _g_linked.get((st.st_dev, st.st_ino))
    if found is None or found[1] != st.st_size or found[2] != st.st_mtime_ns or st.st_nlink <= 1:
        return None
    return found[0]


def unlink_under(folder: Path) -> int:
    """Every file below ``folder`` that ``link_file`` linked becomes a copy of its own (the blob stays as it is);
    returns how many. For a conversion that may write over a file there."""
    prefix = str(folder).rstrip("\\/") + os.sep
    with _lock:
        mine = [path for path in _g_link_paths if path.startswith(prefix)]
    for path in mine:
        with _lock:
            _g_link_paths.pop(path, None)
        if linked_sha(Path(path)) is not None:
            copy_atomic(Path(path), Path(path))
    return len(mine)


def _count(namespace: str, what: str) -> None:
    with _lock:
        _g_stats[f"{namespace}/{what}"] += 1


def get(namespace: str, key: str) -> bytes | None:
    if not enabled():
        return None
    try:
        data = _entry(namespace, key).read_bytes()
    except OSError:
        _count(namespace, "miss")
        return None
    _count(namespace, "hit")
    return data


def put(namespace: str, key: str, data: bytes) -> None:
    if enabled():
        try:
            write_atomic(_entry(namespace, key), data)
        except OSError:  # a full disk or a folder that cannot be written is no reason to fail a build
            pass


def exists(namespace: str, key: str) -> bool:
    """Whether the entry is there, without a hit or a miss counted (a wait polls it)."""
    return enabled() and _entry(namespace, key).is_file()


def claim(namespace: str, key: str, stale_s: float) -> bool:
    """Take the right to make an entry that is missing: True for one process at a time, the others wait for the entry
    (``exists``) and ``release`` nothing. A claim older than ``stale_s`` seconds belongs to a process that died, and is
    taken over."""
    mark = _entry(namespace, key).with_suffix(".claim")
    mark.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(2):
        try:
            os.close(os.open(mark, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            return True
        except FileExistsError:
            try:
                if time.time() - mark.stat().st_mtime < stale_s:
                    return False
                mark.unlink()
            except OSError:  # released while we looked
                continue
    return False


def refresh_claim(namespace: str, key: str) -> None:
    """Say a held ``claim``'s process still works: its age starts again."""
    try:
        os.utime(_entry(namespace, key).with_suffix(".claim"))
    except OSError:  # released or taken over meanwhile
        pass


def release(namespace: str, key: str) -> None:
    """Give a ``claim`` back, made or not."""
    _entry(namespace, key).with_suffix(".claim").unlink(missing_ok=True)


def get_files(namespace: str, key: str) -> dict[str, bytes] | None:
    blob = get(namespace, key)
    if blob is None:
        return None
    try:
        return unpack(blob)
    except CCacheError:  # a damaged entry is a miss, like a lost one
        _count(namespace, "stale")
        return None


def put_files(namespace: str, key: str, files: dict[str, bytes]) -> None:
    if enabled():
        put(namespace, key, pack(files))


# Trees: a manifest of files kept as blobs by content, so that identical files of different entries are stored once


def _blob(sha: str) -> Path:
    return cache_base() / BLOBS_DIR / sha[:2] / sha


def put_tree(namespace: str, key: str, files: dict[str, tuple[str, Path]]) -> None:
    """Remember ``files`` (relative name -> (content hash, file on disk)) under ``key``."""
    if not enabled():
        return
    manifest = {}
    for rel, (sha, path) in files.items():
        blob = _blob(sha)
        if not blob.is_file():
            try:
                write_atomic(blob, Path(path).read_bytes())
            except OSError:
                return
        manifest[rel] = [sha, blob.stat().st_size]
    put(namespace, key, json.dumps(manifest, sort_keys=True).encode("utf-8"))


def _blob_intact(blob: Path, size_bytes: int) -> bool:
    try:
        return blob.stat().st_size == size_bytes
    except OSError:
        return False


def get_tree(namespace: str, key: str) -> dict[str, tuple[str, Path]] | None:
    """relative name -> (content hash, blob) of an entry whose blobs are all still there."""
    raw = get(namespace, key)
    if raw is None:
        return None
    try:
        manifest = json.loads(raw)
        out = {rel: (sha, _blob(sha)) for rel, (sha, _size_bytes) in manifest.items()}
        intact = all(_blob_intact(blob, manifest[rel][1]) for rel, (_, blob) in out.items())
    except (ValueError, TypeError, AttributeError):  # not a manifest (a damaged entry)
        intact = False
    if not intact:
        _count(namespace, "stale")
        return None
    return out


def file_sha(path: Path) -> str:
    hasher = hashlib.sha256()
    with open(path, "rb") as file:
        while chunk := file.read(1 << 20):
            hasher.update(chunk)
    return hasher.hexdigest()


# Numbers


def stats() -> dict[str, int]:
    with _lock:
        return dict(_g_stats)


def add_stats(other: dict[str, int]) -> None:
    with _lock:
        _g_stats.update(other)


def summary() -> str:
    """ "dds2bc7 412 hits / 38 misses, ..." of this run, or "" when no cache was asked."""
    spaces = sorted({k.rpartition("/")[0] for k in _g_stats})
    parts = []
    for ns in spaces:
        hit, miss = _g_stats[f"{ns}/hit"], _g_stats[f"{ns}/miss"]
        parts.append(f"{ns} {hit} hits / {miss} misses")
    return ", ".join(parts)


def group_folders(group: str) -> list[Path]:
    """The folders under the cache root a group covers (``GROUPS``; the installs' own folders for "sources")."""
    base = cache_base()
    folders = [base / sub for sub in GROUPS[group]]
    if group == "sources" and base.is_dir():
        folders += sorted(
            folder for folder in base.iterdir() if folder.is_dir() and SOURCE_FOLDER.fullmatch(folder.name)
        )
    return folders


def folder_sizes() -> dict[str, tuple[int, int]]:
    """group -> (files, bytes) under the cache root."""
    out = {}
    for group in GROUPS:
        files = size_bytes = 0
        for folder in group_folders(group):
            for path in folder.rglob("*") if folder.is_dir() else ():
                if path.is_file():
                    files += 1
                    size_bytes += path.stat().st_size
        out[group] = (files, size_bytes)
    return out


def namespace_sizes() -> dict[str, tuple[int, int]]:
    """step -> (entries, bytes) of each folder under the steps cache, and of the blobs the island entries share."""
    out = {}
    for folder in sorted([*root().glob("*"), cache_base() / BLOBS_DIR]):
        if folder.is_dir():
            sizes = [path.stat().st_size for path in folder.rglob("*") if path.is_file()]
            out[folder.name] = (len(sizes), sum(sizes))
    return out


def clear(groups: list[str] | None = None) -> dict[str, int]:
    """Delete the caches of ``groups`` (all of ``GROUPS`` by default); returns group -> bytes freed."""
    before = folder_sizes()
    freed = {}
    for group in groups or list(GROUPS):
        for folder in group_folders(group):
            shutil.rmtree(folder, ignore_errors=True)
        freed[group] = before[group][1]
    return freed

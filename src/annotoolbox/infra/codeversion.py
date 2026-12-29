"""The hash of the code that makes a build step (docs/build-cache.md, "Rules"): ``code_version`` of the modules a step
names, with everything they import, the data files they read and the content switches that are on.

``buildcache`` re-exports ``code_version``, ``code_closure``, ``content_switches`` and the switch tables, which is
where steps call them. The parse of each module is kept on disk (``_kept_analysis``), so a part process or a pool worker
reads a module's result instead of parsing its source again.
"""

from __future__ import annotations

import functools
import hashlib
import json
import os
import sys
import time
from collections.abc import Iterable
from pathlib import Path

from ..paths import FORMAT_DATA_DIR, FORMAT_DATA_FOLDERS, PACKAGE_DIR, REPO_ROOT
from . import codewalk, ownswitches

PACKAGE = codewalk.PACKAGE
RACY_NS = 2_000_000_000  # a file this close to its record's time is read again (``_kept_closure``)
KEPT_DIR = "codewalk"  # under the cache folder: one small file per (Python, module name, source)
# The content switches (docs/content-from-scratch.md) -> the module that reads each; a step whose code closure holds
# the module carries the switch in ``code_version`` (tests/infra/test_buildcache.py ties each name to its module)
CONTENT_SWITCHES = {
    **{switch.env: switch.module for switch in ownswitches.SWITCHES},  # the own-content switches' one table
    "ANNO_FLAT_PAMSY": "sound.charvoice2070",
    "ANNO_GAME_BUTTONS": "ui.gamebuttons",  # off unless "1": buttons in 117's own shape (AnnoButtonWT)
}
ON_UNLESS_ZERO = ownswitches.ON_UNLESS_ZERO  # on while unset, off only at "0"

_START_NS = time.time_ns()  # the code this process runs was read from disk at or after this time
_PROCESS_TOKEN = os.urandom(8)  # the key part of a process whose code is older than its files: unique, so never a hit


def _package_dir() -> Path:
    return PACKAGE_DIR


def _repo_dir() -> Path:
    return REPO_ROOT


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


def _changed_since_import(sources: dict[str, Path | None]) -> bool:
    """Whether a module of ``sources`` this process has imported has a file newer than the process: a commit landed
    after it loaded the code, so what it runs is not what the disk holds (build-cache "Rules"). A module not yet imported
    loads the file as it is now, so its hash is right."""
    for name, path in sources.items():
        if path is not None and f"{PACKAGE}.{name}" in sys.modules and path.stat().st_mtime_ns > _START_NS:
            return True
    return False


def _kept_file(source: bytes, module: str) -> Path:
    """Where the analysis of ``source`` is kept: named by a hash of the Python version (the form of the syntax tree),
    the module's name (it decides what a relative import means) and the source."""
    from . import buildcache

    major, minor = sys.version_info[:2]
    key = hashlib.sha256(f"python{major}.{minor}\0{module}\0".encode() + source).hexdigest()
    return buildcache.cache_base() / KEPT_DIR / key[:2] / f"{key}.json"


def _kept_analysis(source: bytes, module: str) -> tuple[tuple[str, ...], tuple[tuple[str, str], ...], str]:
    """``codewalk.analysed`` of a module's source, kept on disk by the source's bytes: the parse of a module happens
    once per edit across every process (a part, a pool worker). A damaged file is made again; nothing is kept when the
    cache is off."""
    from . import buildcache

    text = source.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")  # as ``read_text`` reads it
    if not buildcache.enabled():
        return codewalk.analysed(text, module)
    path = _kept_file(source, module)
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
        return tuple(saved["imports"]), tuple((kind, name) for kind, name in saved["data"]), str(saved["digest"])
    except (OSError, ValueError, KeyError, TypeError):
        pass
    imports, names, code_digest = codewalk.analysed(text, module)
    saved = {"imports": sorted(imports), "data": [list(pair) for pair in names], "digest": code_digest}
    try:
        buildcache.write_atomic(path, json.dumps(saved).encode("utf-8"), is_synchronous=False)
    except OSError:  # a full disk is no reason to fail a build; the next process parses again
        pass
    return imports, names, code_digest


_Walked = tuple[dict[str, Path | None], set[tuple[str, str]], dict[str, str]]


def _kept_closure_file(folder: Path, modules: tuple[str, ...]) -> Path:
    from . import buildcache

    major, minor = sys.version_info[:2]
    key = hashlib.sha256(f"python{major}.{minor}\0{folder}\0{chr(0).join(modules)}".encode()).hexdigest()
    return buildcache.cache_base() / KEPT_DIR / f"closure-{key[:32]}.json"


def _kept_closure(folder: Path, modules: tuple[str, ...]) -> _Walked | None:
    """The walk of ``modules`` as an earlier process kept it, when every file of it still has the size and time it
    had then (no file is read) and no module it found missing has appeared. A file as new as the record is not
    trusted (it may be edited again in the same clock tick), as git treats its index."""
    from . import buildcache

    if not buildcache.enabled():
        return None
    try:
        saved = json.loads(_kept_closure_file(folder, modules).read_text(encoding="utf-8"))
        limit, sources = saved["written_ns"] - RACY_NS, {}
        for name, relative, size_bytes, mtime_ns in saved["sources"]:
            if relative is None:
                if _source_path(folder, name) is not None:
                    return None
                sources[name] = None
                continue
            st = (folder / relative).stat()
            if st.st_size != size_bytes or st.st_mtime_ns != mtime_ns or mtime_ns > limit:
                return None
            sources[name] = folder / relative
        return (
            sources,
            {(kind, name) for kind, name in saved["data"]},
            {str(k): str(v) for k, v in saved["digests"].items()},
        )
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _keep_closure(folder: Path, modules: tuple[str, ...], walked: _Walked, stats: dict[str, os.stat_result]) -> None:
    from . import buildcache

    if not buildcache.enabled():
        return
    sources, data, digests = walked
    rows = []
    for name, path in sources.items():
        if path is None:
            rows.append([name, None, 0, 0])
        else:
            rows.append([name, path.relative_to(folder).as_posix(), stats[name].st_size, stats[name].st_mtime_ns])
    saved = {"written_ns": time.time_ns(), "sources": rows, "data": sorted(data), "digests": digests}
    try:
        buildcache.write_atomic(
            _kept_closure_file(folder, modules), json.dumps(saved).encode("utf-8"), is_synchronous=False
        )
    except OSError:  # the next process walks again
        pass


def _walk(modules: tuple[str, ...]) -> _Walked:
    """The closure of ``modules``: name -> source file (None for a name that is no module), the data names of the
    modules, and name -> the hash of its code as read here (so the hash is of what the walk analysed)."""
    folder = _package_dir()
    if (kept := _kept_closure(folder, modules)) is not None:
        return kept
    todo, sources, data, digests = list(modules), {}, set[tuple[str, str]](), {}
    stats: dict[str, os.stat_result] = {}
    while todo:
        name = todo.pop()
        if name in sources:
            continue
        path = _source_path(folder, name)
        sources[name] = path
        if path is None:
            continue
        stats[name] = path.stat()  # before the read: an edit between the two shows as another time later
        is_package = path.name == "__init__.py"  # its relative imports start in the package itself, not above it
        imports, names, digests[name] = _kept_analysis(path.read_bytes(), f"{name}.__init__" if is_package else name)
        todo += imports
        data.update(names)
        package = name if is_package else name.rpartition(".")[0]
        data.add(("package", (package.replace(".", "/") + "/" if package else "") + "data"))
    walked = sources, data, digests
    _keep_closure(folder, modules, walked, stats)
    return walked


def code_closure(*modules: str) -> tuple[dict[str, Path | None], set[tuple[str, str]]]:
    """What ``code_version`` hashes for ``modules``: name -> source file (None for a name that is no module, such as an
    object imported from one) of each module and everything they import, and the data names of those modules."""
    sources, data, _digests = _walk(modules)
    return sources, data


@functools.cache
def code_version(*modules: str) -> str:
    """A hash of the source of ``modules`` and of every module of this package they import, however deep, and of
    the data files those modules read (build-cache "Rules"): an edit to any of them makes the cached outputs of
    the step stale. Names are dotted module names without the package (``islands.islandbatch``). A frozen
    program has no source to hash: ``frozen_version`` stands for it."""
    if getattr(sys, "frozen", False):
        return frozen_version(*modules)
    sources, data, digests = _walk(modules)
    hasher = hashlib.sha256()
    major, minor = sys.version_info[:2]
    hasher.update(f"python{major}.{minor}".encode())  # the form of the syntax tree is the Python version's
    for name, digest_of_code in sorted(digests.items()):
        hasher.update(name.encode() + b"\0" + digest_of_code.encode())
    # code in memory older than the files hashed: no other run may share its key
    if _changed_since_import(sources):
        hasher.update(b"\3" + _PROCESS_TOKEN)
    for kind, data_name in sorted(data):
        for label, path in _data_files(kind, data_name):
            st = path.stat()
            hasher.update(b"\1" + label.encode() + b"\0" + _text_digest(str(path), st.st_size, st.st_mtime_ns).encode())
    for switch in content_switches(sources):  # a switch changes what the same source writes; none on adds nothing
        hasher.update(b"\2" + switch.encode())
    return hasher.hexdigest()[:20]


def content_switches(modules: Iterable[str] | None = None) -> list[str]:
    """The content switches that are on as ``NAME=value``: only those whose module is among ``modules`` (a step's code
    closure; all of them without). A "0" is off. An unset switch is off, except the own-content switches
    (``ON_UNLESS_ZERO``), which are on (value ``1``) unless set to "0"."""
    found = []
    for name, module in CONTENT_SWITCHES.items():
        value = os.environ.get(name, "")
        if name in ON_UNLESS_ZERO:  # the value the build acts on (the ambients switch needs the core)
            value = "1" if ownswitches.is_on(name) else "0"
        if value not in ("", "0") and (modules is None or module in modules):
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
    from . import buildcache

    return buildcache.digest("frozen", __version__, buildcache.file_digest(Path(sys.executable)), *modules)[:20]

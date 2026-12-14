"""The store of what is kept between starts: one checked file per entry (docs/build-cache.md, "The store").

A kind (``SKind``, declared with ``register``) says what an entry is and its format number; a key (``SKey``) says what
it was made from. ``fetch`` is the entry: the stored value while kind and key stand, else ``build()``, made by one
process at a time while the others wait. A damaged or mismatched file is deleted and made again, never trusted.
"""

from __future__ import annotations

import contextlib
import gzip
import hashlib
import io
import json
import os
import pickle
import threading
import time
import zlib
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from . import buildcache

MAGIC = "anno-kept-1"  # the header's first field; a change of the file's layout is a new magic
HEADER_LIMIT_BYTES = 64 * 1024
GZIP_FROM_BYTES = 256 * 1024  # [I] a JSON body below this saves too little to be worth the time
CLAIMS = "kept-claims"  # the namespace of the claim files (``buildcache.claim``)
PREVIOUS_BUILDS_KEPT = 1  # beside the current one (toolbox-cache-design decision 6)
BUSY_TRIES = 8  # [I] a file denied for a moment is tried this often (as ``buildcache._replace`` does)
BUSY_PAUSE_S = 0.05  # [I] the pause before the second try; each next one waits a step longer


class CKeptError(ValueError):
    """A stored entry that cannot be read back whole, or two kinds under one name."""


@dataclass(frozen=True)
class SKind:
    """What one sort of entry is. Raise ``format`` whenever the code that builds it gives another result."""

    name: str
    format: int
    scope: str  # what one entry belongs to: "install" (a game's folder and build)
    can_show_stale: bool  # whether a previous build may be shown while the new one is made
    budget_group: str  # which size limit counts it: "indexes" (no limit) or "pictures"
    is_pickled: bool = False  # a pickle of plain data, for the big lists; else JSON


@dataclass(frozen=True)
class SKey:
    """What an entry was made from; every field must be equal for the entry to be read."""

    inputs: str  # the kind's own signature of its inputs
    game: str = ""
    install: str = ""  # ``install_id`` of the game's folder
    build: str = ""  # the game's stamp: its archives' names, sizes and times
    settings: tuple[tuple[str, str], ...] = ()  # what changes the result: language, tile size
    pack: str = ""  # the version of the app pack that owns the kind


@dataclass(frozen=True)
class SWait:
    """How ``fetch`` waits for an entry another process is making."""

    timeout_s: float = 600.0  # [I] then it builds the entry itself: the longest build measured is under 300 s
    stale_s: float = 30.0  # [I] a claim not refreshed this long was left by a process that died
    poll_s: float = 0.2  # [I]


@dataclass(frozen=True)
class SBuildSeen:
    """A game build that has entries on disk, and when the last of them was written."""

    game: str
    install: str
    build: str
    written_s: float


_g_kinds: dict[str, SKind] = {}


def register(kind: SKind) -> SKind:
    """``kind`` entered in the registry and returned; ``CKeptError`` when another kind has its name."""
    found = _g_kinds.setdefault(kind.name, kind)
    if found != kind:
        raise CKeptError(f"two kinds are named {kind.name!r}")
    return kind


def kinds() -> list[SKind]:
    """Every registered kind, by name."""
    return [_g_kinds[name] for name in sorted(_g_kinds)]


def install_id(folder: Path | str) -> str:
    """A short name of a game's folder, the same however the path's case is written."""
    return buildcache.digest(os.path.abspath(folder).lower())[:10]


def _header(kind: SKind, key: SKey) -> dict:
    """The header's fields that must match for an entry to be read."""
    return {
        "magic": MAGIC,
        "kind": kind.name,
        "format": kind.format,
        "game": key.game,
        "install": key.install,
        "build": key.build,
        "inputs": key.inputs,
        "settings": dict(key.settings),
        "pack": key.pack,
    }


def _encode(kind: SKind, value: object) -> tuple[str, bytes]:
    """The body's coding and bytes."""
    if kind.is_pickled:
        return "pickle", pickle.dumps(value, protocol=pickle.HIGHEST_PROTOCOL)
    body = json.dumps(value, separators=(",", ":")).encode("utf-8")
    if len(body) < GZIP_FROM_BYTES:
        return "json", body
    return "json.gz", gzip.compress(body, compresslevel=1)


class _CPlainUnpickler(pickle.Unpickler):
    """Loads containers, strings and numbers only: a stored file can never name code to run."""

    def find_class(self, module: str, name: str):
        raise pickle.UnpicklingError(f"a kept entry may not name a class ({module}.{name})")


def load_plain(body: bytes) -> object:
    """A pickle of plain data; ``CKeptError`` for one that names any class or function, or does not read."""
    try:
        return _CPlainUnpickler(io.BytesIO(body)).load()
    except Exception as error:  # pattern: ok (damaged or hostile bytes make the unpickler raise nearly anything)
        raise CKeptError(f"not a pickle of plain data: {error}") from error


def _decode(coding: str, body: bytes, kind: SKind) -> object:
    if coding == "pickle":
        if not kind.is_pickled:  # only the kinds that say so are ever unpickled
            raise CKeptError(f"{kind.name} is not kept as a pickle")
        return load_plain(body)
    if coding not in ("json", "json.gz"):
        raise CKeptError(f"unknown coding {coding!r}")
    try:
        return json.loads(gzip.decompress(body) if coding == "json.gz" else body)
    except (OSError, EOFError, zlib.error, ValueError, RecursionError) as error:
        raise CKeptError(f"damaged body: {error}") from error


def _read_header(line: bytes) -> dict:
    if not line.endswith(b"\n"):
        raise CKeptError("no header line")
    try:
        header = json.loads(line)
    except (ValueError, RecursionError) as error:
        raise CKeptError(f"damaged header: {error}") from error
    if not isinstance(header, dict) or header.get("magic") != MAGIC:
        raise CKeptError("not a kept entry")
    return header


def parse(data: bytes, kind: SKind, key: SKey) -> object:
    """The value of an entry's bytes; ``CKeptError`` when they are damaged or were made for another kind or key. The
    header is checked first, so a mismatch costs no reading of the body."""
    end = data.find(b"\n", 0, HEADER_LIMIT_BYTES) + 1
    header = _read_header(data[:end])
    for name, wanted in _header(kind, key).items():
        if header.get(name) != wanted:
            raise CKeptError(f"made for another {name}")
    body = data[end:]
    if hashlib.sha256(body).hexdigest() != header.get("sha256"):
        raise CKeptError("the body is not the one that was written (truncated or damaged)")
    return _decode(str(header.get("body")), body, kind)


def _mark(path: Path) -> tuple[int, int] | None:
    try:
        st = path.stat()
    except OSError:
        return None
    return st.st_size, st.st_mtime_ns


def _read_bytes(path: Path) -> bytes | None:
    """The file's bytes, None when there is none. A file that is there but denied (a virus scanner or a replace in
    flight holds it for a moment on Windows) is waited for, not taken for a missing entry."""
    for attempt in range(BUSY_TRIES):
        try:
            return path.read_bytes()
        except PermissionError:
            if attempt == BUSY_TRIES - 1 or not path.exists():
                return None
            time.sleep(BUSY_PAUSE_S * (attempt + 1))
        except OSError:
            return None
    return None


def read(path: Path, kind: SKind, key: SKey) -> object | None:
    """The stored value, or None when there is none, it is damaged or made for something else (the file is then
    deleted), or caching is off."""
    if not buildcache.enabled():
        return None
    seen = _mark(path)
    data = _read_bytes(path)
    if data is None:
        return None
    try:
        return parse(data, kind, key)
    except CKeptError:
        if _mark(path) == seen:  # not one another process has just written over it
            with contextlib.suppress(OSError):
                path.unlink()
        return None


def write(path: Path, kind: SKind, key: SKey, value: object) -> None:
    """Keep ``value`` (plain data, not None) for ``read``, whole or not at all; a failure to write is no failure."""
    if not buildcache.enabled():
        return
    try:
        coding, body = _encode(kind, value)
        header = {**_header(kind, key), "body": coding, "sha256": hashlib.sha256(body).hexdigest()}
        line = json.dumps(header).encode("utf-8") + b"\n"
        buildcache.write_atomic(path, line + body, is_synchronous=False)
    except (OSError, TypeError, ValueError, pickle.PicklingError):
        pass


def _take_claim(claim: str, stale_s: float) -> bool:
    """``buildcache.claim``, tried again while the claim file is denied for a moment (the holder's file is being
    scanned or deleted): that is a claim held by someone else, not a folder that cannot be written."""
    for attempt in range(BUSY_TRIES):
        try:
            return buildcache.claim(CLAIMS, claim, stale_s)
        except PermissionError:
            if attempt == BUSY_TRIES - 1:
                raise
            time.sleep(BUSY_PAUSE_S * (attempt + 1))
    return False


def _claim_or_wait(
    path: Path, kind: SKind, key: SKey, claim: str, wait: SWait, on_wait: Callable[[], None] | None
) -> tuple[object | None, bool]:
    """(the entry another process made, False), or (None, whether this process holds the claim and is to build it)."""
    deadline = time.monotonic() + wait.timeout_s
    has_said = False
    while True:
        try:
            is_mine = _take_claim(claim, wait.stale_s)
        except OSError:  # a cache folder that cannot be written: build without a claim
            return None, False
        found = read(path, kind, key)  # also right after a claim: its last holder may just have finished
        if found is not None:
            if is_mine:
                buildcache.release(CLAIMS, claim)
            return found, False
        if is_mine or time.monotonic() >= deadline:
            return None, is_mine
        if on_wait is not None and not has_said:
            on_wait()
            has_said = True
        time.sleep(wait.poll_s)


@contextlib.contextmanager
def _held(claim: str, stale_s: float) -> Iterator[None]:
    """The claim refreshed while the block runs, so a long build is not taken for a dead one; released after."""
    done = threading.Event()

    def beat() -> None:
        while not done.wait(stale_s / 4):
            buildcache.refresh_claim(CLAIMS, claim)

    thread = threading.Thread(target=beat, name="kept-claim", daemon=True)
    thread.start()
    try:
        yield
    finally:
        done.set()
        thread.join()
        buildcache.release(CLAIMS, claim)


def fetch[T](
    path: Path,
    kind: SKind,
    key: SKey,
    build: Callable[[], T],
    *,
    wait: SWait | None = None,
    on_wait: Callable[[], None] | None = None,
    is_current: Callable[[], bool] | None = None,
) -> T:
    """The stored value when it fits ``kind`` and ``key``, else ``build()``, stored. One process builds an entry at a
    time; another calls ``on_wait`` once, waits, and builds it itself when the builder died or ``wait`` ran out.
    ``is_current`` is asked after the build: False (the game was updated meanwhile) and the value is returned but
    not stored."""
    found = read(path, kind, key)
    if found is not None:
        return cast("T", found)  # what an entry of this kind and key was written from
    if not buildcache.enabled():
        return build()
    wait = wait or SWait()
    claim = buildcache.digest(os.path.abspath(path))
    found, is_mine = _claim_or_wait(path, kind, key, claim, wait, on_wait)
    if found is not None:
        return cast("T", found)
    with _held(claim, wait.stale_s) if is_mine else contextlib.nullcontext():
        made = build()
        if is_current is None or is_current():
            write(path, kind, key, made)
    return made


STALE_FIELDS = ("magic", "kind", "format", "game", "install", "settings", "pack")  # all but the build and the inputs


def read_stale(path: Path, kind: SKind, key: SKey) -> tuple[object, str] | None:
    """(the value, the build it was made for) of an entry of an earlier build, for a kind that may be shown stale
    (``SKind.can_show_stale``); None for another kind, a missing or damaged file. Nothing is deleted here."""
    if not kind.can_show_stale or not buildcache.enabled():
        return None
    data = _read_bytes(path)
    if data is None:
        return None
    try:
        end = data.find(b"\n", 0, HEADER_LIMIT_BYTES) + 1
        header = _read_header(data[:end])
        wanted = _header(kind, key)
        if any(header.get(name) != wanted[name] for name in STALE_FIELDS):
            return None
        body = data[end:]
        if hashlib.sha256(body).hexdigest() != header.get("sha256"):
            return None
        return _decode(str(header.get("body")), body, kind), str(header.get("build", ""))
    except CKeptError:
        return None


def superseded_builds(
    seen: Iterable[SBuildSeen], current: Mapping[tuple[str, str], str] | None = None
) -> list[SBuildSeen]:
    """The builds the cleanup rule lets go: per game and install all but the current one and the newest other one.
    ``current`` names a (game, install)'s build; without it the newest written is current. Nothing is deleted here."""
    groups: dict[tuple[str, str], dict[str, SBuildSeen]] = {}
    for entry in seen:
        builds = groups.setdefault((entry.game, entry.install), {})
        if entry.build not in builds or builds[entry.build].written_s < entry.written_s:
            builds[entry.build] = entry
    out: list[SBuildSeen] = []
    for group, builds in sorted(groups.items()):
        newest_first = sorted(builds.values(), key=lambda entry: entry.written_s, reverse=True)
        now = (current or {}).get(group, newest_first[0].build)
        out += [entry for entry in newest_first if entry.build != now][PREVIOUS_BUILDS_KEPT:]
    return out

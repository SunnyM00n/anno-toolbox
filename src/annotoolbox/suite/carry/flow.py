"""The one way the Toolbox reads and writes a file a person has on disk; see ``carry/__init__.py``.

``open(kind, path)`` gives an ``SDoc`` in the state ``CURRENT``, ``CARRIED`` (an older file's data brought on by its
kind's steps; the file is not touched until ``save``), ``NEWER`` (never replaced), ``DAMAGED`` (never taken for empty)
or ``MISSING``. ``save`` writes whole or not at all, keeps a carried file as ``<name>.v<old>.bak`` first and sets a
damaged one aside as ``<name>.unreadable-<time>``. The kinds and steps: ``formats``, ``steps/``.
"""

from __future__ import annotations

import copy
import itertools
import json
import os
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path

from ...infra.buildcache import write_atomic
from ...infra.i18n import tr
from .formats import KINDS, SKind

MISSING = "missing"  # no file: a new project's, start empty
CURRENT = "current"  # read, of the format this version writes (or of a kind with none)
CARRIED = "carried"  # an older file, its data brought to this version's format in memory
NEWER = "newer"  # a newer Toolbox's file: its data is there to read, but it is never replaced
DAMAGED = "damaged"  # exists but is no JSON object (or no text): never taken for empty


class CProjectFileError(ValueError):
    """A file that does not read, or is a newer Toolbox's, where the caller needs its content or a save."""


class CProjectFileChanged(CProjectFileError):
    """The file was changed (or made) by someone else since it was read: the caller reads it again and decides."""


@dataclass(frozen=True)
class SDoc:
    """What ``open`` found: the state, the data (an object; empty unless ``CURRENT``, ``CARRIED`` or ``NEWER``), why
    for the states a person must hear about, the format the file was in, and its ``(size, mtime_ns)`` when it was read
    (``save`` refuses a file that changed since)."""

    path: Path
    state: str
    data: dict = field(default_factory=dict)
    reason: str = ""
    format: int = 0  # the file's own, when its kind has one
    stamp: tuple[int, int] | None = None
    kind: SKind | None = None

    @property
    def is_trusted(self) -> bool:
        """Whether ``data`` is the file's content to work on and save (a newer file's is to read only)."""
        return self.state in (CURRENT, CARRIED)

    @property
    def is_read_only(self) -> bool:
        """Whether the file may be shown but never saved over (a newer Toolbox's)."""
        return self.state == NEWER

    def require(self) -> dict:
        """The data of a file that is there and readable to work on; ``{}`` for a missing one; the error for the others."""
        if self.state in (DAMAGED, NEWER):
            raise CProjectFileError(self.reason)
        return self.data


def stamp_of(path: Path) -> tuple[int, int] | None:
    try:
        info = path.stat()
    except OSError:
        return None
    return info.st_size, info.st_mtime_ns


def _format_found(data: dict, kind: SKind) -> tuple[int, bool]:
    """The format the data is in and whether its key is the kind's earlier one (a rename is due)."""
    for key, is_legacy in ((kind.key, False), (kind.legacy_key, True)):
        value = data.get(key) if key else None
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
            return value, is_legacy
    return 0, False


def carried(data: dict, kind: SKind, found: int) -> dict:
    """``data`` (a file of format ``found``) brought to the kind's current format: a new dict, the argument is kept.
    The earlier key is dropped, so a renamed key never rides along into the file written."""
    out = copy.deepcopy(data)
    for number in range(found, kind.current or 0):
        step = kind.steps.get(number)
        if step is not None:
            step(out)
    if kind.legacy_key:
        out.pop(kind.legacy_key, None)
    out[kind.key] = kind.current
    return out


def open(kind: str | SKind, path: Path) -> SDoc:
    """The JSON object at ``path`` of the kind ``kind`` (a name of ``formats.KINDS``). A kind with a format: lower (or
    none) is ``CARRIED`` (the steps run on a copy; the file is written by ``save``), higher is ``NEWER``."""
    path = Path(path)
    kind = KINDS[kind] if isinstance(kind, str) else kind
    if not path.is_file():
        return SDoc(path, MISSING, kind=kind)
    stamp = stamp_of(path)
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, ValueError) as exc:  # ValueError: not UTF-8
        return SDoc(
            path, DAMAGED, reason=tr("common.project_file_not_read", path=path, error=exc), stamp=stamp, kind=kind
        )
    return of_text(kind, text, path, stamp)


def of_text(kind: str | SKind, text: str, path: Path = Path(), stamp: tuple[int, int] | None = None) -> SDoc:
    """What ``text`` (the content of a file of ``kind``) holds, as ``open`` tells it: for a reader that has the text
    already (a file's content passed on, an ini's JSON part)."""
    path = Path(path)
    kind = KINDS[kind] if isinstance(kind, str) else kind
    try:
        data = json.loads(text)
    except ValueError as exc:  # not JSON
        reason = tr("common.project_file_not_read", path=path, error=exc)
        return SDoc(path, DAMAGED, reason=reason, stamp=stamp, kind=kind)
    if isinstance(data, list) and kind.list_key:
        data = {kind.list_key: data}  # the earlier shape: a bare list, no number: format 0
    if not isinstance(data, dict):
        reason = tr("common.project_file_not_read", path=path, error=type(data).__name__)
        return SDoc(path, DAMAGED, reason=reason, stamp=stamp, kind=kind)
    if kind.current is None:
        return SDoc(path, CURRENT, data, stamp=stamp, kind=kind)
    found, is_legacy = _format_found(data, kind)
    if found > kind.current:
        reason = tr("common.project_file_newer", path=path, found=found, known=kind.current)
        return SDoc(path, NEWER, data, reason, found, stamp, kind)
    if found == kind.current and not is_legacy:
        return SDoc(path, CURRENT, data, format=found, stamp=stamp, kind=kind)
    return SDoc(path, CARRIED, carried(data, kind, found), format=found, stamp=stamp, kind=kind)


def misshapen(doc: SDoc, error: object) -> SDoc:
    """``doc`` (JSON of the kind that reads) as ``DAMAGED`` when its content is not the shape the reader needs: a reader
    that cannot use the data must not leave the file a trusted, empty one that the next save replaces. A file that is
    missing, or already damaged or newer, is returned as it is."""
    if doc.state not in (CURRENT, CARRIED):
        return doc
    reason = tr("common.project_file_not_read", path=doc.path, error=f"{type(error).__name__}: {error}")
    return replace(doc, state=DAMAGED, data={}, reason=reason)


def _reserve(base: Path, names: Iterator[str]) -> Path:
    """Make an empty file under the first of ``names`` (beside ``base``) that no file has, by exclusive create: a
    name is never taken twice, even by two processes."""
    for name in names:
        candidate = base.with_name(name)
        try:
            os.close(os.open(candidate, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        except FileExistsError:
            continue
        return candidate
    raise CProjectFileError(str(base))  # unreachable: the names never end


def _aside_names(name: str) -> Iterator[str]:
    stamp = f"{datetime.now():%Y%m%d-%H%M%S%f}"
    return (f"{name}.unreadable-{stamp}" + ("" if n == 1 else f"-{n}") for n in itertools.count(1))


def _backup_names(name: str, old: int) -> Iterator[str]:
    return (f"{name}.v{old}.bak" + ("" if n == 1 else f"-{n}") for n in itertools.count(1))


def _refuse_if_changed(over: SDoc) -> None:
    now = stamp_of(over.path)
    if over.state == MISSING and now is not None or over.state != MISSING and now != over.stamp:
        raise CProjectFileChanged(tr("common.project_file_changed", path=over.path))


def set_aside(path: Path) -> Path:
    """Move a file that does not read to ``<name>.unreadable-<time>`` beside it (kept for the person to look at) and
    return the new place; no empty reserved name is left behind when the move fails."""
    path = Path(path)
    aside = _reserve(path, _aside_names(path.name))
    try:
        os.replace(path, aside)
    except OSError:
        aside.unlink(missing_ok=True)
        raise
    return aside


def back_up(over: SDoc) -> Path | None:
    """Copy a carried file's bytes to ``<name>.v<old>.bak`` (never over an earlier backup) before it is replaced;
    None for any other state."""
    if over.state != CARRIED:
        return None
    backup = _reserve(over.path, _backup_names(over.path.name, over.format))
    try:
        write_atomic(backup, over.path.read_bytes())
    except OSError:
        backup.unlink(missing_ok=True)
        raise
    return backup


def save(
    path: Path,
    data: dict,
    *,
    over: SDoc,
    should_set_aside: bool = False,
    should_keep_unknown: bool = False,
    indent: int | None = 1,
    is_sorted: bool = False,
    is_ascii: bool = True,
) -> None:
    """Write ``data`` as the file at ``path``, whole or not at all, with the kind's format key first. ``over`` is what
    ``open`` found there: a newer file is never replaced, a damaged one only when ``should_set_aside`` (it is kept
    beside first), a carried one is copied to ``<name>.v<old>.bak`` first, and a file that changed since it was read
    is refused. Top-level keys of the file that ``data`` lacks are dropped (a retired key must not ride along);
    ``should_keep_unknown`` keeps them. Raises ``CProjectFileError`` for a refusal."""
    path = Path(path)
    if over.state == NEWER or (over.state == DAMAGED and not should_set_aside):
        raise CProjectFileError(over.reason)
    _refuse_if_changed(over)
    if over.state in (CURRENT, CARRIED) and should_keep_unknown:
        data = {**{key: value for key, value in over.data.items() if key not in data}, **data}
    kind = over.kind
    if kind is not None and kind.current is not None:
        data = {kind.key: kind.current, **{key: value for key, value in data.items() if key != kind.key}}
    text = (json.dumps(data, indent=indent, sort_keys=is_sorted, ensure_ascii=is_ascii) + "\n").encode("utf-8")
    aside: Path | None = None
    if over.state == DAMAGED:
        aside = set_aside(path)
    else:
        back_up(over)
    try:
        write_atomic(path, text)
    except OSError as exc:
        if aside is None:
            raise
        raise CProjectFileError(tr("common.project_file_set_aside_failed", path=path, error=exc, aside=aside)) from exc

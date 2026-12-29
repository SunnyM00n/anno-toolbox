"""A test leaves nothing in the checkout's top folder: a workspace or cache path left empty resolves to the current
folder, so the code under test writes there (``asset-edits/``, ``asset-cache/``). Every test runs with its own
``tmp_path`` as the current folder (``conftest.py``), so a relative path lands there; this guard is the backstop for
an absolute path into the checkout. ``snapshot`` lists the folder before a test, ``left`` names what the test added;
``conftest.py`` fails the test that left something. The guard never deletes (it cannot tell a test's file from one made
by hand or by another process), and it cannot say whose file a new name is: a name that appears while several
processes run is a lead to look at, not proof."""

from __future__ import annotations

import hashlib
import os
import time
from pathlib import Path

TOOL_FOLDERS = frozenset({".pytest_cache", "__pycache__", ".ruff_cache", ".mypy_cache", ".hypothesis", "htmlcov"})
TOOL_PREFIXES = (".coverage", "pytest-of-", ".pytest")  # coverage's data files carry a host and process number


# A shell redirect that reached cmd.exe (`2>$null`) or a Windows device name makes a file of this name in the current
# folder; no test writes one (stability hunt a8).
SHELL_JUNK = frozenset({"$null", "nul"})
RECHECK_PAUSE_S = 0.3


def is_tool_file(name: str) -> bool:
    """Whether ``name`` belongs to a tool (coverage, pytest, ruff...) or is shell-redirect junk, not the test's."""
    return name in TOOL_FOLDERS or name.startswith(TOOL_PREFIXES) or name.lower() in SHELL_JUNK


def snapshot(root: Path) -> frozenset[str]:
    """The names in ``root`` now."""
    return frozenset(os.listdir(root))


def left(root: Path, before: frozenset[str], pause_s: float = RECHECK_PAUSE_S) -> list[str]:
    """What ``root`` holds beyond ``before`` and the tools' own files, sorted.

    A new name is looked at again after a short pause: another process's temporary file is gone by then."""
    added = [name for name in snapshot(root) - before if not is_tool_file(name)]
    if not added:
        return []
    time.sleep(pause_s)
    return sorted(name for name in added if os.path.lexists(root / name))


def data_snapshot(root: Path) -> dict[str, tuple[int, int]]:
    """Every file under ``root/data`` (the checked-in registries, branches, settings) as relative path -> (size,
    modification time): a test that writes one changes the entry, adds a file or removes one."""
    found = {}
    base = str(root)
    for folder, _, names in os.walk(
        os.path.join(base, "data")
    ):  # os only: a test may have patched Path or the platform
        for name in names:
            if name.endswith(".lock"):  # a registry's lock file is made and left by a read: not tracked, not content
                continue
            path = os.path.join(folder, name)
            stat = os.stat(path)
            found[os.path.relpath(path, base).replace(os.sep, "/")] = (stat.st_size, stat.st_mtime_ns)
    return found


def guid_digest(root: Path) -> dict[str, str]:
    """The content hash of every registry file in ``root/data/guids``: unlike ``data_snapshot`` it sees a file that was
    rewritten with the same size in the same clock tick, and a run's end compares it to the start's."""
    found = {}
    folder = os.path.join(str(root), "data", "guids")
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if name.endswith(".json"):
            with open(os.path.join(folder, name), "rb") as handle:
                found[name] = hashlib.sha256(handle.read()).hexdigest()
    return found


def guid_changes(root: Path, before: dict[str, str]) -> list[str]:
    """The registry files of ``root/data/guids`` whose content differs from ``before`` (written, added, removed)."""
    now = guid_digest(root)
    return sorted(name for name in before.keys() | now.keys() if before.get(name) != now.get(name))


def data_changed(root: Path, before: dict[str, tuple[int, int]]) -> list[str]:
    """The files under ``root/data`` that differ from ``before``, sorted: written, added or removed."""
    now = data_snapshot(root)
    return sorted(name for name in before.keys() | now.keys() if before.get(name) != now.get(name))

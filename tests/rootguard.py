"""A test leaves nothing in the checkout's top folder: a workspace or cache path left empty resolves to the current
folder, so the code under test writes there (``asset-edits/``, ``asset-cache/``). Every test runs with its own
``tmp_path`` as the current folder (``conftest.py``), so a relative path lands there; this guard is the backstop for
an absolute path into the checkout. ``snapshot`` lists the folder before a test, ``left`` names what the test added;
``conftest.py`` fails the test that left something. The guard never deletes (it cannot tell a test's file from one made
by hand or by another process), and it cannot say whose file a new name is: a name that appears while several
processes run is a lead to look at, not proof."""

from __future__ import annotations

import os
from pathlib import Path

TOOL_FOLDERS = frozenset({".pytest_cache", "__pycache__", ".ruff_cache", ".mypy_cache", ".hypothesis", "htmlcov"})
TOOL_PREFIXES = (".coverage", "pytest-of-", ".pytest")  # coverage's data files carry a host and process number


def is_tool_file(name: str) -> bool:
    """Whether ``name`` belongs to a tool (coverage, pytest, ruff...), not to the test that is running."""
    return name in TOOL_FOLDERS or name.startswith(TOOL_PREFIXES)


def snapshot(root: Path) -> frozenset[str]:
    """The names in ``root`` now."""
    return frozenset(os.listdir(root))


def left(root: Path, before: frozenset[str]) -> list[str]:
    """What ``root`` holds beyond ``before`` and the tools' own files, sorted."""
    return sorted(name for name in snapshot(root) - before if not is_tool_file(name))

"""The package's own source files for the tests that scan them: each file is read and parsed once a process, not once
a test (a parse of the whole package took 5 to 10 s, and a dozen scans paid it each).

The results are shared: a test only reads them.
"""

from __future__ import annotations

import ast
import functools
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "annotoolbox"


@functools.cache
def files(folder: Path = PACKAGE, is_recursive: bool = True) -> tuple[Path, ...]:
    """Every ``.py`` file of ``folder`` (its subfolders too), sorted."""
    return tuple(sorted(folder.rglob("*.py") if is_recursive else folder.glob("*.py")))


@functools.cache
def text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


@functools.cache
def tree(path: Path) -> ast.Module:
    return ast.parse(text(path))

"""The kinds of 1800's asset sheet: 2070's machinery over 1800's files.

A kind module lives in ``gamedata/patterns/game1800/kinds/`` and names ``KINDS`` (``patternkind117.SKind``, made with ``kind``).
``discover`` imports them; ``collect``, ``build`` and ``uncovered`` are ``gamedata.patterns.game2070.patternkind2070``'s (the records are
``pattern1800.load``'s, the stored files go to ``pattern1800.PATTERN_DIR``), so a 1800 pattern file reads like a 2070
one and like 117's. ``anno-toolbox patterns 1800`` is the command (docs/reference/asset-patterns.md, "Anno 1800").
"""

from __future__ import annotations

from pathlib import Path

from ..game117 import patternkind117
from ..game117.patternkind117 import SKind
from ..game2070 import pattern2070, patternkind2070
from ..game2070.patternkind2070 import build, collect, kind, uncovered
from . import kinds as assetkinds1800
from . import pattern1800

__all__ = ["SKind", "build", "check", "collect", "discover", "kind", "uncovered", "update"]


def discover() -> list[SKind]:
    """Every kind of every module of ``gamedata/patterns/game1800/kinds/``, sorted by name."""
    return patternkind117.discover(assetkinds1800)


def update(sheet: pattern2070.SSheet, kinds: list[SKind], pattern_dir: Path | None = None) -> list[str]:
    """Write the pattern file of every kind that holds assets (``patternkind2070.update`` into 1800's folder)."""
    return patternkind2070.update(sheet, kinds, pattern_dir or pattern1800.PATTERN_DIR)


def check(sheet: pattern2070.SSheet, kinds: list[SKind], pattern_dir: Path | None = None) -> list[str]:
    """What a fresh read says against the stored patterns (``patternkind2070.check`` over 1800's folder)."""
    return patternkind2070.check(sheet, kinds, pattern_dir or pattern1800.PATTERN_DIR, {one.name for one in discover()})

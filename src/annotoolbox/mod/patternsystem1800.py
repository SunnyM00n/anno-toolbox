"""The system level of 1800's reference sheet: one of 1800's systems as a whole (docs/reference/asset-patterns.md, "Anno 1800").

The file format is 117's (``mod.patternsystem117``) and the reading of the resolved assets is the one 2205's sheet uses
(``mod.patternsystem2205.collect``: the same dict records, the schema's links, tags at any depth); this module is the part
that is 1800's: the systems are in ``mod/patternsystems1800/`` (``SYSTEMS``, made with ``patternsystem117.SSystem``) and the
files in ``mod/data/patterns/1800/systems/``. 1800 has no Lua class list, so a system names no Lua classes.
``anno-toolbox patterns 1800`` is the command.
"""

from __future__ import annotations

from pathlib import Path

from . import patterndata, patternsystem117, patternsystem2205, patternsystems1800
from .pattern2070 import SSheet
from .patternsystem117 import SSystem

SYSTEM_DIR = patterndata.systems_dir("1800")

drift = patternsystem117.drift
render = patternsystem117.render


def read(name: str, system_dir: Path | None = None) -> dict | None:
    """The stored file of system ``name`` in 1800's folder, ``None`` when there is none."""
    return patternsystem117.read(name, system_dir or SYSTEM_DIR)


def discover() -> list[SSystem]:
    """Every system of every module of ``mod/patternsystems1800/``, sorted by name."""
    return patternsystem117.discover(patternsystems1800)


def update(sheet: SSheet, systems: list[SSystem], system_dir: Path | None = None) -> list[str]:
    """Write the file of every system into 1800's folder; the lines say what was written."""
    return patternsystem2205.update(sheet, systems, system_dir or SYSTEM_DIR)


def check(sheet: SSheet, systems: list[SSystem], system_dir: Path | None = None) -> list[str]:
    """What a fresh read says against the stored files; lines per system that drifted or has no file, and a stored file
    no system names (a system left out of ``systems`` by the caller is still named)."""
    return patternsystem2205.check(sheet, systems, system_dir or SYSTEM_DIR, {system.name for system in discover()})

"""``mod lint`` rule O01: what the loader said about this mod at its last start.

``lint_loader_log(mod, folders)`` reads ``mod-loader.log`` in each mods folder given (``loadlog``), finds the mod by its
``ModID`` and gives one finding per problem line the loader printed for it: a ModOp that matched nothing, a file it did
not find, a refused include. A log older than the mod's newest file is named in a note, as it says nothing of the
files since. The finding is a warning; without a log, or a mod the log does not name, there is nothing to say.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from ..modloader import loadlog
from ..modloader.mods import read_mod
from .modlintfinding import SFinding

CODE = "O01"
SHOWN = 20  # the lines of one mod a run names


def _newest(mod: Path) -> float:
    times = [path.stat().st_mtime for path in mod.rglob("*") if path.is_file()]
    return max(times, default=0.0)


def lint_loader_log(mod: Path, folders: Sequence[Path] | None) -> tuple[list[SFinding], list[str]]:
    """The findings and the notes of the loader's last log for ``mod`` over the mods ``folders``."""
    found: list[SFinding] = []
    notes: list[str] = []
    info, _ = read_mod(mod)
    if info is None or not folders:
        return found, notes
    for folder in folders:
        log = loadlog.read_log(Path(folder))
        run = log.run_of(info.m_mod_id) if log else None
        if log is None or run is None:
            continue
        if log.modified < _newest(mod):
            notes.append(f"the loader log in {folder} is older than the mod's files: start the game again")
        found += [SFinding(CODE, loadlog.LOG_FILE, f"{info.m_mod_id}: {line.strip()}") for line in run.problems[:SHOWN]]
    return found, notes

"""The files of the repository the lint checks look at: tracked ones and, unless asked not to, untracked ones that
git does not ignore, so a module written but not yet ``git add``-ed is checked like any other.

``own_src()`` / ``package_env()`` make a child process import this checkout's package (the venv's editable install
names the main checkout's). ``listed()`` is the list the checks share; ``git_files()`` runs one ``git ls-files`` query. ``ANNO_LINT_TRACKED_ONLY=1``
(the pre-commit hook sets it) turns the untracked files off: a commit is then checked on what is tracked or staged,
not on another agent's unfinished file in a shared tree. Needs git and nothing else.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from nowindow import NO_WINDOW

ROOT = Path(__file__).resolve().parent.parent
TRACKED_ONLY_ENV = "ANNO_LINT_TRACKED_ONLY"


def git_files(*args: str) -> list[str]:
    """The output of ``git ls-files -z <args>`` as paths (-z: git would quote a non-ASCII name and no rule would
    match it); exits with one line when git cannot be run."""
    try:
        out = subprocess.check_output(
            ["git", "ls-files", "-z", *args], cwd=ROOT, text=True, encoding="utf-8", **NO_WINDOW
        )
    except (OSError, subprocess.CalledProcessError) as e:
        sys.exit(f"{Path(sys.argv[0]).stem}: cannot list the files (git ls-files): {e}")
    return [path for path in out.split("\0") if path]


def own_src(root: Path = ROOT) -> str:
    """``<root>/src`` as the first entry of a ``PYTHONPATH`` value (the entries already there follow): the package a
    child process imports is this checkout's, not the one the venv's editable install names (the main checkout's)."""
    own = str(root / "src")
    rest = [entry for entry in os.environ.get("PYTHONPATH", "").split(os.pathsep) if entry and entry != own]
    return os.pathsep.join([own, *rest])


def package_env(root: Path = ROOT, environ: dict[str, str] | None = None) -> dict[str, str]:
    """``environ`` (default: the process's) with ``PYTHONPATH`` set by ``own_src``: for a subprocess of a script."""
    return {**(os.environ if environ is None else environ), "PYTHONPATH": own_src(root)}


def main_checkout(root: Path = ROOT) -> Path | None:
    """The main checkout's folder when ``root`` is a linked worktree (its ``.git`` file names the common git folder)."""
    git_file = root / ".git"
    if not git_file.is_file():
        return None
    try:
        gitdir = Path(git_file.read_text(encoding="utf-8").split("gitdir:", 1)[1].strip())
        common = (gitdir / (gitdir / "commondir").read_text(encoding="utf-8").strip()).resolve()
    except (OSError, IndexError):
        return None
    return common.parent if common.parent != root.resolve() else None


def write_atomic(path: Path, data: bytes | str) -> None:
    """``data`` written to ``path`` whole or not at all (text: UTF-8, LF): a temporary file of its own name beside it,
    then moved over, so a stopped run or a second one never meets half a file. The package's
    ``buildcache.write_atomic`` for the scripts that must run with the standard library alone."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, part = tempfile.mkstemp(dir=path.parent, suffix=".part")
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(data.encode("utf-8") if isinstance(data, str) else data)
        os.replace(part, path)
    except BaseException:
        Path(part).unlink(missing_ok=True)
        raise


def listed(untracked: bool | None = None, patterns: Sequence[str] = ()) -> list[str]:
    """The tracked paths, and with ``untracked`` the untracked, not ignored ones too; each once, none that is missing
    from the working tree (a pending deletion). ``untracked=None`` means yes unless ``ANNO_LINT_TRACKED_ONLY=1``.
    ``patterns`` are git path specs."""
    if untracked is None:
        untracked = os.environ.get(TRACKED_ONLY_ENV) != "1"
    spec = ["--", *patterns] if patterns else []
    found = git_files("--cached", *spec)
    if untracked:
        found += git_files("--others", "--exclude-standard", *spec)
    return [path for path in dict.fromkeys(found) if (ROOT / path).exists()]

"""Locate and run the external tools (texconv, ffmpeg and the Vorbis codebooks, all optional: tools/README.md),
and the number of parallel jobs of a run.

Search order for each tool: its environment variable, the checkout's ``tools/`` folder (recursively; a linked
worktree's own holds none of them, so the main checkout's is searched too), then PATH.
``candidates`` is that search for any program or library (the shader compilers and the Bink DLLs use it too).
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from ..paths import REPO_ROOT
from . import processes
from .buildcache import file_digest
from .processes import NO_WINDOW


def main_checkout(root: Path = REPO_ROOT) -> Path | None:
    """The main checkout's folder when ``root`` is a linked worktree (its ``.git`` is a file that names the common git
    folder), else None."""
    git_file = root / ".git"
    if not git_file.is_file():
        return None
    try:
        gitdir = Path(git_file.read_text(encoding="utf-8").split("gitdir:", 1)[1].strip())
        common = (gitdir / (gitdir / "commondir").read_text(encoding="utf-8").strip()).resolve()
    except (OSError, IndexError):
        return None
    return common.parent if common.parent != root.resolve() else None


REPO_TOOLS_DIR = REPO_ROOT / "tools"


def repo_tools_dirs() -> list[Path]:
    """Where the checkout's programs are looked for: its ``tools/`` and, in a linked worktree, the main checkout's too.
    The programs are untracked but ``tools/README.md`` is not, so a worktree's own folder exists and holds none of them."""
    main = main_checkout(REPO_TOOLS_DIR.parent)
    return [REPO_TOOLS_DIR, *([main / "tools"] if main and (main / "tools").is_dir() else [])]


# name -> (environment variable, file names to look for)
_TOOL_SPECS = {
    "texconv": ("ANNO_TEXCONV", ("texconv.exe", "texconv")),
    "ffmpeg": ("ANNO_FFMPEG", ("ffmpeg.exe", "ffmpeg")),  # optional: 2070's video screens (videos2070), sound effects
    "wwcodebooks": ("ANNO_WW_CODEBOOKS", ("packed_codebooks_aoTuV_603.bin",)),  # optional: Vorbis sound effects
}

WHERE_TO_GET = {
    "texconv": "texconv.exe from https://github.com/microsoft/DirectXTex/releases (tools/README.md; optional, the "
    "built-in texture path does without)",
    "ffmpeg": "an ffmpeg build with libvorbis, https://ffmpeg.org/download.html (tools/README.md)",
    "wwcodebooks": "packed_codebooks_aoTuV_603.bin, the codebook file of the ww2ogg tool (tools/README.md; the installed program ships it)",
    "rad": "RAD Video Tools, https://www.radgametools.com/bnkdown.htm (set RAD_VIDEO to radvideo64.exe if elsewhere)",
}
# [I] seconds one ffmpeg or texconv run on one file may take: a hung one fails its file instead of holding the batch
# (neither tool names a limit)
FFMPEG_TIMEOUT_S = 600.0
TEXCONV_TIMEOUT_S = 600.0
RAD_ENV = "RAD_VIDEO"
RAD_DEFAULT = r"C:\Program Files (x86)\RADVideo\radvideo64.exe"

JOBS_ENV = "ANNO2070_JOBS"
MAX_DEFAULT_JOBS = 12  # a worker holds an island's grids and runs tools of its own: more cores than this thrash
GB_PER_JOB = 5  # free memory one worker needs: 17 GB free ran 3 island workers, 4 ran out of memory (2026-11-04)


class CToolError(RuntimeError):
    pass


def jobs(gb_per_job: float = GB_PER_JOB) -> int:
    """How many jobs run at once: ``--jobs`` / ``ANNO2070_JOBS``, else the cores (at most 12) held back to what
    the free memory carries (``gb_per_job`` each, ``GB_PER_JOB`` unless a lighter worker says less; at least 1)."""
    try:
        job_count = int(os.environ.get(JOBS_ENV, ""))
    except ValueError:
        job_count = 0
    if job_count > 0:
        return job_count
    job_count = min(MAX_DEFAULT_JOBS, os.cpu_count() or 1)
    free = processes.free_memory_gb()
    return job_count if free is None else max(1, min(job_count, int(free // gb_per_job)))


def set_jobs(job_count: int) -> None:
    """For this process and the ones it starts."""
    os.environ[JOBS_ENV] = str(max(1, job_count))


def tool_id(name: str) -> str:
    """The content hash of a tool, which cached results are keyed by (``buildcache``)."""
    return file_digest(require_tool(name))


@dataclass
class SToolResult:
    returncode: int
    stdout: str
    stderr: str
    is_timed_out: bool = False

    @property
    def ok(self) -> bool:
        return self.returncode == 0


def candidates(
    names: Sequence[str],
    *,
    env: str = "",
    roots: Iterable[Path] = (),
    subdirs: Sequence[str | Path] = ("",),
    extra: Iterable[Path] = (),
    should_search_repo_tools: bool = False,
    should_search_path: bool = False,
    accept: Callable[[Path], bool] = Path.is_file,
    should_search_explicit_files: bool = False,
    environ: Mapping[str, str] | None = None,
) -> list[Path]:
    """The files that can be ``names`` (best first, once each, ``accept`` true): the places ``env`` (folders or files,
    separated like PATH), ``roots`` x ``subdirs`` and ``extra`` (a file counts by its name, or any name from ``env``
    with ``should_search_explicit_files``; a folder gives ``folder/name``), the first name's files before the second's; then
    ``tools/`` below the checkout (``should_search_repo_tools``), then PATH (``should_search_path``). ``environ`` replaces the process's."""
    values = os.environ if environ is None else environ
    listed = [Path(entry) for entry in values.get(env, "").split(os.pathsep) if entry] if env else []
    places = [(listed_path, should_search_explicit_files) for listed_path in listed]
    places += [(Path(root) / sub, False) for root in roots for sub in subdirs] + [
        (Path(extra_path), False) for extra_path in extra
    ]
    found: list[Path] = []

    def add(path: Path) -> None:
        if path not in found and accept(path):
            found.append(path)

    for name in names:
        for place, any_name in places:
            if place.is_file():
                if any_name or place.name.lower() == name.lower():
                    add(place)
            else:
                add(place / name)
    if should_search_repo_tools:
        for name in names:
            for folder in repo_tools_dirs():
                if folder.is_dir():
                    add(folder / name)
                    for hit in sorted(folder.rglob(name)):
                        add(hit)
    if should_search_path:
        for name in names:
            if hit := shutil.which(name):
                add(Path(hit))
    return found


_g_found: dict[tuple, Path] = {}  # a search's places -> the tool found there


def find_tool(name: str) -> Path | None:
    """The program ``name`` (``_TOOL_SPECS``), None when absent. A hit is remembered while the places searched stay
    and the file stands: a PATH search costs 40 ms, and every texture asks (build-cache "Where the time went")."""
    env_var, names = _TOOL_SPECS[name]
    if os.name != "nt":  # a Windows program in tools/ does not run here (the variable may still name any file)
        names = tuple(candidate for candidate in names if not candidate.lower().endswith(".exe"))
    key = (name, os.environ.get(env_var, ""), os.environ.get("PATH", ""), *map(str, repo_tools_dirs()))
    hit = _g_found.get(key)
    if hit is not None and hit.is_file():
        return hit
    found = next(
        iter(
            candidates(
                names,
                env=env_var,
                should_search_repo_tools=True,
                should_search_path=True,
                should_search_explicit_files=True,
            )
        ),
        None,
    )
    if found is not None:
        _g_found[key] = found
    return found


def require_tool(name: str) -> Path:
    path = find_tool(name)
    if path is None:
        env_var, names = _TOOL_SPECS[name]
        raise CToolError(
            f"{name} not found. Put {names[0]} into {REPO_TOOLS_DIR}, add it to PATH, or set {env_var}. "
            f"Where to get it: {WHERE_TO_GET[name]}"
        )
    return path


# where the installer of RAD Video Tools writes its folder (read on this machine, 2026-12-24): the machine-wide key of
# the 32-bit view, and the user's own key
RAD_KEYS = (
    ("HKLM", r"SOFTWARE\WOW6432Node\RAD Game Tools\RADVideo", "InstallDir"),
    ("HKCU", r"Software\RAD Game Tools\RAD Video Tools", "Path"),
)


HIVES = {"HKLM": lambda reg: reg.HKEY_LOCAL_MACHINE, "HKCU": lambda reg: reg.HKEY_CURRENT_USER}


def rad_registry_folders() -> list[Path]:
    """The install folders the registry names for RAD Video Tools (none off Windows or without the keys)."""
    try:
        import winreg
    except ImportError:
        return []
    found: list[Path] = []
    for hive, subkey, value in RAD_KEYS:
        try:
            with winreg.OpenKey(HIVES[hive](winreg), subkey) as key:
                text, _ = winreg.QueryValueEx(key, value)
        except OSError:
            continue
        if isinstance(text, str) and text.strip():
            found.append(Path(text.strip()))
    return found


def find_rad() -> Path | None:
    """RAD Video Tools' ``radvideo64.exe``: ``RAD_VIDEO``, else the folder the registry names, else its usual install
    folder; None when absent."""
    names = [Path(RAD_DEFAULT).name]
    extra = [folder / names[0] for folder in rad_registry_folders()] + [Path(RAD_DEFAULT)]
    return next(iter(candidates(names, env=RAD_ENV, extra=extra, should_search_explicit_files=True)), None)


def missing_tools(needs: dict[str, bool]) -> list[str]:
    """One line per tool in ``needs`` (name -> required) that is absent, with where to get it; required ones first."""
    lines = []
    for required in (True, False):
        for name, req in needs.items():
            if req != required:
                continue
            absent = find_rad() is None if name == "rad" else find_tool(name) is None
            if absent:
                lines.append(f"{'missing' if req else 'optional, missing'}: {name}: {WHERE_TO_GET[name]}")
    return lines


def run_tool(exe: Path, arguments: list[str], cwd: Path | None = None, timeout_s: float | None = None) -> SToolResult:
    """Run a tool; after ``timeout_s`` seconds it is killed and the result says so (``timed_out``)."""
    try:
        completed = subprocess.run(
            [str(exe), *arguments],
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
            **NO_WINDOW,
        )
    except subprocess.TimeoutExpired:
        return SToolResult(-1, "", f"{exe.name} timed out after {timeout_s} s", is_timed_out=True)
    return SToolResult(completed.returncode, completed.stdout, completed.stderr)


def _last_line(text: str) -> str:
    return (text.strip().splitlines() or ["no output"])[-1]


def ffmpeg_bytes(
    data: bytes,
    arguments: list[str],
    *,
    in_suffix: str = "",
    out_suffix: str = ".wav",
    timeout_s: float = FFMPEG_TIMEOUT_S,
) -> bytes:
    """``data`` through ffmpeg with the output options ``args``, as ``out_suffix`` data. With ``in_suffix`` the input
    is a temporary ``in<suffix>`` file (ffmpeg tells a format by its name), without it a pipe. ``CToolError`` with
    ffmpeg's last line when it fails or is missing."""
    ffmpeg = require_tool("ffmpeg")
    if in_suffix:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True, prefix="ffmpeg-") as temp_folder:
            source, target = Path(temp_folder) / f"in{in_suffix}", Path(temp_folder) / f"out{out_suffix}"
            source.write_bytes(data)
            result = run_tool(
                ffmpeg, ["-y", "-v", "error", "-i", str(source), *arguments, str(target)], timeout_s=timeout_s
            )
            if not result.ok or not target.is_file():
                raise CToolError(f"ffmpeg: {_last_line(result.stderr)}")
            return target.read_bytes()
    command = [str(ffmpeg), "-loglevel", "error", "-i", "pipe:0", *arguments, "-f", out_suffix.lstrip("."), "pipe:1"]
    try:
        done = subprocess.run(command, input=data, capture_output=True, check=False, timeout=timeout_s, **NO_WINDOW)
    except subprocess.TimeoutExpired:
        raise CToolError(f"ffmpeg: timed out after {timeout_s} s") from None
    if done.returncode or not done.stdout:
        raise CToolError(f"ffmpeg: {_last_line(done.stderr.decode('utf-8', 'replace'))}")
    return done.stdout


def require_converters() -> None:
    """Fail before a build writes anything when Pillow or numpy is missing. texconv is no longer required: the
    built-in path converts textures without it (``models.textures.texbackend``); meshes need no external tool."""
    if os.environ.get("ANNO_TEXTURE_BACKEND", "").strip().lower() == "texconv":  # texbackend.BACKEND_ENV: forced
        require_tool("texconv")
    for module, package in (("PIL", "pillow"), ("numpy", "numpy")):
        try:
            __import__(module)
        except ImportError:
            name = "Pillow" if module == "PIL" else module
            raise CToolError(f"{name} is not installed (pip install {package}, or pip install -e '.[dev]')") from None

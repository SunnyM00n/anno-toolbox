"""What goes into the Toolbox installer: the editions, the version, the files beside the program, the notices.

The pure parts of ``build_app.py`` (the PyInstaller folder and the installer's packing) and ``release_sums.py`` (a
release's checksum files); every rule is in ``docs/start/installer.md``. Nothing here starts a tool, so the tests run it on
small synthetic trees.
"""

from __future__ import annotations

import dataclasses
import hashlib
import importlib.metadata
import json
import re
import shutil
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import repofiles

ROOT = Path(__file__).resolve().parents[1]
PROGRAM = (
    "AnnoToolbox"  # the program's name: AnnoToolbox.exe (the window) and, on Windows, AnnoToolbox.com (the console)
)
CONSOLE_BUILD = PROGRAM + "-console"  # the console build's name inside PyInstaller, renamed to AnnoToolbox.com
MANUFACTURER = "Sunny_Moon and the Anno Toolbox contributors"  # the publisher in Windows' Apps list
RUNTIME_FILES = (  # read beside the program at run time (paths.REPO_ROOT / ...); the apps stop without the first
    "docs/formats/phoenix-schema.json",
    "docs/formats/phoenix-schema-1800.json",
    "docs/formats/enums-117.json",
)
LICENSE_FILES = ("LICENSE", "LICENSE-UBISOFT.md")
CODEBOOKS = (
    "packed_codebooks_aoTuV_603.bin"  # ww2ogg's Vorbis codebooks: Wwise Vorbis sounds need them (tools/README.md)
)
CODEBOOKS_NOTICE = "ww2ogg-COPYING.txt"  # their license, written beside them: a binary copy must carry the notice
CODEBOOKS_LICENSE = """The file packed_codebooks_aoTuV_603.bin comes from the ww2ogg project (https://github.com/hcs64/ww2ogg),
whose license is:

Copyright (c) 2002, Xiph.org Foundation
Copyright (c) 2009-2016, Adam Gashlin

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions
are met:

- Redistributions of source code must retain the above copyright
notice, this list of conditions and the following disclaimer.

- Redistributions in binary form must reproduce the above copyright
notice, this list of conditions and the following disclaimer in the
documentation and/or other materials provided with the distribution.

- Neither the name of the Xiph.org Foundation nor the names of its
contributors may be used to endorse or promote products derived from
this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
``AS IS'' AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
A PARTICULAR PURPOSE ARE DISCLAIMED.  IN NO EVENT SHALL THE FOUNDATION
OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT
LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE,
DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
(INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
"""
# What the bundle's libraries are, by distribution name; the version and license line are read from the build's
# environment (``third_party``). Python, Qt, the boot loader and texconv are not distributions.
THIRD_PARTY = (
    "PySide6",
    "shiboken6",
    "moderngl",
    "glcontext",
    "numpy",
    "scipy",
    "Pillow",
    "etcpak",
    "miniaudio",
    "velopack",
)
WINDOWS_ONLY = ("texconv", "NVRHI", "DirectX-Headers", "nanobind")  # of THIRD_PARTY_FIXED: not in the Linux folder
THIRD_PARTY_FIXED = (
    ("Python", "PSF-2.0", "the interpreter and its standard library"),
    ("Qt", "LGPL-3.0", "the Qt libraries are separate files in _internal/PySide6 and can be replaced"),
    ("PyInstaller", "GPL-2.0-with-exception", "the boot loader; the exception allows bundled programs of any license"),
    (
        "WinUI theme values",
        "MIT",
        "colours and measures of Microsoft's WinUI 3 in suite/data/winui3-values.json, with its notice "
        "winui3-values.LICENSE.txt",
    ),
    ("texconv", "MIT", "Microsoft DirectXTex, in tools/"),
    (
        "ww2ogg codebooks",
        "BSD-3-Clause",
        "packed_codebooks_aoTuV_603.bin in tools/, with its notice ww2ogg-COPYING.txt",
    ),
    # the game look's compiled module (native/d3d12/THIRD-PARTY.md: the commits and the license texts)
    ("NVRHI", "MIT", "NVIDIA's rendering layer, built into the render module _nativegpu.pyd"),
    ("DirectX-Headers", "MIT", "Microsoft's Direct3D 12 headers, built into _nativegpu.pyd"),
    ("nanobind", "BSD-3-Clause", "the module's Python binding, built into _nativegpu.pyd"),
)


@dataclass(frozen=True)
class Edition:
    key: str  # "full" (this repository: with its extension parts) or "public" (the exported tree)
    package: str  # the folder under src/
    product: str  # the product's name in Windows ("Apps and features", the Start menu)

    @property
    def pack_id(self) -> str:
        """The installer's id of the program: its folder under ``%LOCALAPPDATA%`` and its update feed's name."""
        return PROGRAM + ("Full" if self.key == "full" else "")


EDITIONS = {
    "full": Edition("full", "", "Anno Toolbox (source tree)"),
    "public": Edition("public", "annotoolbox", "Anno Toolbox"),
}


def edition_of(tree: Path, wanted: str | None = None) -> Edition:
    """The edition a source tree is: its one package under ``src/`` says it (``annotoolbox`` is the public one);
    ``wanted`` must agree when given. The result carries the package's name."""
    found = sorted(directory.name for directory in (tree / "src").glob("*") if (directory / "__init__.py").is_file())
    if len(found) != 1:
        raise SystemExit(f"{tree}: expected exactly one package under src/, found {found}")
    edition = EDITIONS["public" if found[0] == EDITIONS["public"].package else "full"]
    if wanted and wanted != edition.key:
        raise SystemExit(f"{tree} is the {edition.key} edition, not {wanted}")
    return dataclasses.replace(edition, package=found[0])


def package_version(package_dir: Path) -> str:
    """``__version__`` of the package's ``__init__.py``."""
    found = re.search(r'^__version__\s*=\s*"([^"]+)"', (package_dir / "__init__.py").read_text("utf-8"), re.M)
    if not found:
        raise SystemExit(f"{package_dir}: no __version__")
    return found.group(1)


def semver(version: str) -> str:
    """A version the installer's packer takes (SemVer 2): ``0.2.0rc1`` becomes ``0.2.0-rc1``, ``1.0`` becomes ``1.0.0``."""
    found = re.fullmatch(r"(\d+)\.(\d+)(?:\.(\d+))?[-.]?([0-9A-Za-z.]*)", version.strip())
    if not found:
        raise SystemExit(f"cannot make a SemVer version of {version!r}")
    major, minor, patch, tail = found.groups()
    return f"{major}.{minor}.{patch or 0}" + (f"-{tail}" if tail else "")


# What sits beside the program


def runtime_files(tree: Path) -> list[tuple[Path, str]]:
    """``(source, path inside the program folder)`` of the files read beside the program, those the tree has."""
    return [(tree / rel, rel) for rel in RUNTIME_FILES if (tree / rel).is_file()]


def package_data_missing(package_dir: Path, bundled: Path) -> list[str]:
    """The package's non-Python files (language files, schemas, tables) that the bundled copy lacks."""
    out = []
    for file in sorted(package_dir.rglob("*")):
        rel = file.relative_to(package_dir)
        if file.is_file() and file.suffix not in (".py", ".pyc") and "__pycache__" not in rel.parts:
            if not (bundled / rel).is_file():
                out.append(rel.as_posix())
    return out


def checkout_tools() -> list[Path]:
    """The checkout's ``tools/`` and, in a linked worktree, the main checkout's (the programs are untracked)."""
    main = repofiles.main_checkout(ROOT)
    return [ROOT / "tools", *([main / "tools"] if main else [])]


def find_texconv(tree: Path, environ: dict[str, str]) -> Path | None:
    """texconv: ``ANNO_TEXCONV``, the tree's ``tools/``, the checkout's, then PATH."""
    explicit = environ.get("ANNO_TEXCONV")
    options = [Path(explicit)] if explicit else []
    options += [tree / "tools" / "texconv.exe", *(folder / "texconv.exe" for folder in checkout_tools())]
    if on_path := shutil.which("texconv"):
        options.append(Path(on_path))
    return next((option for option in options if option.is_file()), None)


def find_codebooks(tree: Path, environ: dict[str, str]) -> Path | None:
    """The Vorbis codebook file: ``ANNO_WW_CODEBOOKS``, the tree's ``tools/``, then the checkout's."""
    explicit = environ.get("ANNO_WW_CODEBOOKS")
    options = [Path(explicit)] if explicit else []
    options += [tree / "tools" / CODEBOOKS, *(folder / CODEBOOKS for folder in checkout_tools())]
    return next((option for option in options if option.is_file()), None)


def third_party(names=THIRD_PARTY) -> list[tuple[str, str, str]]:
    """``(name, version, license)`` of the libraries found in this Python environment."""
    out = []
    for name in names:
        try:
            metadata = importlib.metadata.metadata(name)
        except importlib.metadata.PackageNotFoundError:
            continue
        license_text = (
            metadata.get("License-Expression")
            or (metadata.get("License") or "").splitlines()[:1]
            or ["see its package"]
        )
        out.append((name, metadata["Version"], license_text if isinstance(license_text, str) else license_text[0]))
    return out


def third_party_text(found: list[tuple[str, str, str]], windows: bool = True) -> str:
    """THIRD-PARTY.txt: what the program folder carries besides this project's code (the Linux folder has no texconv
    and no Direct3D 12 module)."""
    lines = ["Third-party software in this folder", ""]
    lines += [f"{name} {version} - {license_text}" for name, version, license_text in found]
    lines += [
        f"{fixed_name} - {fixed_license} ({note})"
        for fixed_name, fixed_license, note in THIRD_PARTY_FIXED
        if windows or fixed_name not in WINDOWS_ONLY
    ]
    lines += ["", "Each project's license text is in its folder under _internal/ where it ships one."]
    return "\n".join(lines) + "\n"


def folder_files(folder: Path) -> list[str]:
    """Every file of the program folder, relative with "/", sorted (the installer's file list)."""
    return sorted(path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file())


# Release verification


def sha256_file(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def sums_text(root: Path, rel_paths: list[str]) -> str:
    """SHA256SUMS in the format of ``sha256sum``: ``<hash> *<path>``, one line per file, paths relative to ``root``."""
    return "".join(f"{sha256_file(root / rel)} *{rel}\n" for rel in sorted(rel_paths))


def verify_sums(root: Path, text: str, carried: frozenset[str] = frozenset()) -> list[str]:
    """What is wrong with ``root`` against a SHA256SUMS text: a line that is malformed, a file missing or changed.
    A file in ``carried`` (an earlier release's package) may be absent from ``root``; when it is there, it is checked."""
    problems = []
    for line in text.splitlines():
        found = re.fullmatch(r"([0-9a-f]{64}) [ *](.+)", line)
        if not found:
            problems.append(f"malformed line: {line!r}")
        elif not (root / found.group(2)).is_file():
            if found.group(2) not in carried:
                problems.append(f"{found.group(2)}: missing")
        elif sha256_file(root / found.group(2)) != found.group(1):
            problems.append(f"{found.group(2)}: hash differs")
    return problems or ([] if text.strip() else ["empty SHA256SUMS"])


# The earlier releases' packages (docs/start/installer.md "What SHA256SUMS lists")

API = "https://api.github.com"
_NUPKG_LINE = re.compile(r"([0-9a-f]{64}) [ *]([^/\\\s]+\.nupkg)")


def http_get(url: str, token: str = "") -> bytes:
    """One GET, ``SystemExit`` when it fails: a release that cannot list its delta chain must not ship."""
    headers = {"User-Agent": "anno-toolbox-build", "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as answer:
            return answer.read()
    except OSError as exc:
        raise SystemExit(f"cannot read the earlier releases' checksums ({url}): {exc}") from exc


def repo_name(repo_url: str) -> str:
    """``https://github.com/owner/name`` -> ``owner/name``."""
    return "/".join(urllib.parse.urlparse(repo_url).path.strip("/").split("/")[:2])


def earlier_sums(repo_url: str, sums_name: str, token: str = "", get=http_get) -> list[str]:
    """The text of ``sums_name`` of every published earlier release (newest first); a release without that file (the
    ones from before it existed, or a release of the other system) is skipped. ``get(url, token)`` is the network."""
    texts = []
    for release in published_releases(repo_url, token, get):
        for asset in release.get("assets", []):
            if asset.get("name") == sums_name:
                texts.append(get(asset["browser_download_url"], "").decode("utf-8", "replace"))
    return texts


def published_releases(repo_url: str, token: str = "", get=http_get):
    """Every release of the repository that is not a draft, newest first, page after page of the API's listing."""
    repo, page = repo_name(repo_url), 1
    while True:
        url = f"{API}/repos/{repo}/releases?per_page=100&page={page}"
        releases = read_releases(get(url, token), url)
        yield from (release for release in releases if not release.get("draft"))
        if len(releases) < 100:
            return
        page += 1


def release_assets(repo_url: str, token: str = "", get=http_get) -> frozenset[str]:
    """The file names of every asset of the published releases: what an earlier package's line can still point at."""
    return frozenset(
        asset["name"]
        for release in published_releases(repo_url, token, get)
        for asset in release.get("assets", [])
        if isinstance(asset.get("name"), str)
    )


def keep_existing(text: str, existing: frozenset[str]) -> str:
    """``text`` without the ``.nupkg`` lines of files that no release carries any more (a package taken down from its
    release must not stay in the newest checksum list); every other line is kept."""
    kept = [
        line
        for line in text.splitlines(keepends=True)
        if not ((found := _NUPKG_LINE.fullmatch(line.strip())) and found.group(2) not in existing)
    ]
    return "".join(kept)


def read_releases(raw: bytes, url: str) -> list[dict]:
    """A page of the releases listing; ``SystemExit`` when it is not a list of releases with their assets' links."""
    try:
        releases = json.loads(raw)
    except ValueError as exc:
        raise SystemExit(f"the releases listing {url} is not JSON: {exc}") from exc
    if not (isinstance(releases, list) and all(_is_release(release) for release in releases)):
        raise SystemExit(f"the releases listing {url} is not a list of releases")
    return releases


def _is_release(release) -> bool:
    """Whether a listing's entry is a release whose assets each carry their download link."""
    assets = release.get("assets", []) if isinstance(release, dict) else None
    return isinstance(assets, list) and all(
        isinstance(asset, dict) and isinstance(asset.get("browser_download_url"), str) for asset in assets
    )


def carry_packages(text: str, earlier: list[str]) -> tuple[str, frozenset[str]]:
    """``text`` plus every ``.nupkg`` line of the ``earlier`` checksum files whose file name it does not list yet, and
    the carried names. An update across several releases takes each release's delta, and an installed program checks
    them all against the newest release's checksum file (``suite/updates.verify_feed``)."""
    have = {line.split(None, 1)[1].lstrip("*") for line in text.splitlines() if len(line.split(None, 1)) == 2}
    carried: dict[str, str] = {}
    for old in earlier:
        for line in old.splitlines():
            if (found := _NUPKG_LINE.fullmatch(line.strip())) and found.group(2) not in have | carried.keys():
                carried[found.group(2)] = f"{found.group(1)} *{found.group(2)}\n"
    return text + "".join(carried[name] for name in sorted(carried)), frozenset(carried)


def write_sums_file(out: Path, name: str, rel_paths: list[str], earlier: list[str] | None = None) -> Path:
    """``out/name``: the lines of ``rel_paths``, read back and checked at once, then the earlier releases' packages
    (``carry_packages``) and a second check that tolerates exactly those missing. ``SystemExit`` on a mismatch."""
    own = sums_text(out, rel_paths)
    if bad := verify_sums(out, own):
        raise SystemExit(f"{name} does not verify:\n  " + "\n  ".join(bad))
    text, carried = carry_packages(own, earlier or [])
    path = out / name
    path.write_text(text, encoding="utf-8", newline="\n")
    if bad := verify_sums(out, path.read_text(encoding="utf-8"), carried):
        raise SystemExit(f"{name} does not verify:\n  " + "\n  ".join(bad))
    return path

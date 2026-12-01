"""The community mod "Anno 2170 A.R.R.C." for Anno 2070, read from its Setup Factory installer without running it.

``read(installer)`` lists what the setup installs, by path in the game folder (``SArrcPackage``); ``extract`` writes
chosen files into a folder laid out like the game's; ``skin_variants`` finds the mod's colour variants of 2070's own
models (a ``<model>_<colour>.cfg`` beside a vanilla ``<model>.cfg``). The plan for its skins and the permission note:
docs/skins-arrc.md. Everything in the installer is untrusted: a path that leaves the game folder is refused.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from ..formats import setupfactory
from ..formats.setupfactory import CSetupFactoryError, SInstallFile
from ..infra.buildcache import write_atomic

APP_FOLDER = "%AppFolder%/"
# The setup's choice between the mod's archives and the same archives with its maps (docs/skins-arrc.md
# "The installer"); the skins need only the first [I]: the installer states no default the reader could take.
DEFAULT_PACKAGES = ("mod",)
FINGERPRINT = "data/graphics/ui/icons/arrc/"  # the mod's own icon folder, which no other installer carries
# The colour words of the mod's variant configs, read from v2.11 on 2026-11-29 (docs/skins-arrc.md "Inventory")
COLOURS = frozenset(
    (
        "black red beige blue coffee green grey lightgreen lilac olivegreen orange pink purple rose skyblue "
        "turquoise umber violet yellow"
    ).split()
)


class CArrcError(ValueError):
    """The installer is no A.R.R.C. setup, is damaged, or names a file outside the game folder."""


@dataclass(frozen=True)
class SArrcPackage:
    """What the setup installs for the chosen packages: each file by its game path (lower case, ``/``)."""

    installer: Path
    version: tuple[int, int]  # the Setup Factory version
    files: dict[str, SInstallFile]

    @property
    def archives(self) -> list[str]:
        """The archives it puts into ``maindata`` (they replace the game's files of the same name)."""
        return sorted(path for path in self.files if path.startswith("maindata/") and path.endswith(".rda"))

    @property
    def loose(self) -> list[str]:
        """The files it installs loose into the game folder (outside ``maindata``)."""
        return sorted(path for path in self.files if not path.startswith("maindata/"))


@dataclass(frozen=True)
class SSkinVariant:
    """A colour variant of one of 2070's model configs: the vanilla config, the colour word and the mod's config."""

    base_cfg: str
    colour: str
    cfg: str


def game_path(entry: SInstallFile) -> str | None:
    """The path a file is installed to inside the game folder, lower case; ``None`` for a file outside it."""
    path = entry.install_path.replace("\\", "/")  # a file name may carry backslashes, which Windows reads as folders
    if not path.startswith(APP_FOLDER):
        return None
    relative = PurePosixPath(path[len(APP_FOLDER) :].lower())
    if relative.is_absolute() or any(part in ("", ".", "..") or _is_unsafe(part) for part in relative.parts):
        return None
    return relative.as_posix()


def _is_unsafe(part: str) -> bool:
    """A path part that names a drive or stream (``:``), a setup variable (``%``) or has a character Windows refuses."""
    return any(char in part for char in ':%<>"|?*') or any(ord(char) < 32 for char in part)


def read(installer: Path, packages: Iterable[str] = DEFAULT_PACKAGES) -> SArrcPackage:
    """The files the setup installs when ``packages`` are chosen (files of no package always)."""
    try:
        listing = setupfactory.read(installer)
    except (OSError, CSetupFactoryError) as error:
        raise CArrcError(f"{installer}: {error}") from error
    chosen, files = set(packages), {}
    for entry in listing.files:
        if entry.packages and not chosen.intersection(entry.packages):
            continue
        path = game_path(entry)
        if path is None:
            raise CArrcError(f"{installer}: {entry.install_path} lies outside the game folder")
        if path in files:
            raise CArrcError(f"{installer}: two chosen files install to {path}")
        files[path] = entry
    if not any(path.startswith(FINGERPRINT) for path in files):
        raise CArrcError(f"{installer}: not the A.R.R.C. setup (no {FINGERPRINT})")
    return SArrcPackage(installer=installer, version=listing.version, files=files)


def extract(package: SArrcPackage, out_dir: Path, wanted: Callable[[str], bool] | None = None) -> list[Path]:
    """Writes the package's files (those ``wanted`` keeps) under ``out_dir`` at their game paths, each whole."""
    written = []
    with package.installer.open("rb") as handle:
        for path, entry in sorted(package.files.items()):
            if wanted is not None and not wanted(path):
                continue
            try:
                data = setupfactory.extract(handle, entry)
            except CSetupFactoryError as error:
                raise CArrcError(f"{path}: {error}") from error
            target = out_dir.joinpath(*PurePosixPath(path).parts)
            write_atomic(target, data, is_synchronous=False)
            written.append(target)
    return written


def skin_variants(cfgs: Iterable[str], is_vanilla: Callable[[str], bool]) -> Iterator[SSkinVariant]:
    """The colour variants among the mod's ``cfgs``: ``<stem>_<colour>.cfg`` whose ``<stem>.cfg`` is the game's,
    in ``data/`` or, for the add-on's models the mod recolours under ``data/``, in ``addondata/``."""
    for path in sorted({cfg.replace("\\", "/").lower() for cfg in cfgs}):
        folder, _, name = path.rpartition("/")
        stem, _, colour = name.removesuffix(".cfg").rpartition("_")
        if not name.endswith(".cfg") or colour not in COLOURS or not stem or is_vanilla(path):
            continue
        base_cfg = f"{folder}/{stem}.cfg" if folder else f"{stem}.cfg"
        for candidate in (base_cfg, f"addon{base_cfg}" if base_cfg.startswith("data/") else ""):
            if candidate and is_vanilla(candidate):
                yield SSkinVariant(base_cfg=candidate, colour=colour, cfg=path)
                break

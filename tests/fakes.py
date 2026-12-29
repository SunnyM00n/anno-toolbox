"""Stand-ins for the game's file tree and the asset database: the tree over a dict, the files and the 117 database the
island build reads."""

from __future__ import annotations

import fnmatch
import functools
import importlib.util
import os
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path

import pytest

from annotoolbox.infra import fxc
from annotoolbox.othergames import installs
from annotoolbox.paths import REPO_ROOT
from annotoolbox.sources.anno117 import CAnno117Assets, CAnno117Files
from annotoolbox.sources.assetdb import SAsset
from annotoolbox.sources.overlay import CSourceTree


def _norm(path: str) -> str:
    return path.replace("\\", "/").lower()


class FakeTree:
    """``CSourceTree`` over a dict of game paths to text or bytes: the reads, lookups and listings the island build
    makes. A path is found as written or case- and slash-insensitively, as the real tree finds it. ``broken``
    names files whose read fails; ``archive`` is what every file is said to come from."""

    def __init__(
        self, files: dict[str, str | bytes] | None = None, *, archive: str = "Data3", broken: Iterable[str] = ()
    ) -> None:
        self.files: dict[str, str | bytes] = dict(files or {})
        self.archive = archive
        self.broken = tuple(broken)
        self.m_language = "eng"  # the language its texts are read in (``loca2070.load_texts``), as the real tree's

    def _key(self, rel: str) -> str:
        if rel in self.files:
            return rel
        want = _norm(rel)
        for key in self.files:
            if _norm(key) == want:
                return key
        raise FileNotFoundError(rel)

    def exists(self, rel: str) -> bool:
        try:
            self._key(rel)
        except FileNotFoundError:
            return False
        return True

    def read_bytes(self, rel: str) -> bytes:
        key = self._key(rel)
        if key in self.broken:
            raise OSError("access denied")
        data = self.files[key]
        return data if isinstance(data, bytes) else data.encode("utf-8")

    def read_text(self, rel: str, encoding: str = "utf-8") -> str:
        key = self._key(rel)
        if key in self.broken:
            raise OSError("access denied")
        data = self.files[key]
        return data if isinstance(data, str) else data.decode(encoding)

    def texture_key(self, rel: str) -> str | None:
        """The file a texture name loads, by the real tree's rule: as written, else ``<stem>_0`` or ``<stem>``
        with a texture extension."""
        stem = _norm(rel).rpartition(".")[0]
        found = [rel] + [f"{stem}{n}{ext}" for ext in (".dds", ".png", ".jpg") for n in ("_0", "")]
        return next((self._key(p) for p in found if self.exists(p)), None)

    def iter_paths(self, prefix: str = "", suffix: str | None = None) -> Iterator[str]:
        return (p for p in self.files if p.startswith(prefix) and (suffix is None or p.endswith(suffix)))

    def glob(self, pattern: str) -> list[str]:
        return sorted(p for p in self.files if fnmatch.fnmatchcase(p, pattern))

    def archive_of(self, rel: str) -> str:
        return self.archive


class FakeFiles:
    """``CAnno117Files`` over a dict of game paths to bytes; ``default`` is what a path not in it reads as
    (None: not found)."""

    def __init__(self, files: dict[str, bytes] | None = None, *, default: bytes | None = None) -> None:
        self.files = dict(files or {})
        self.default = default

    def read(self, path: str) -> bytes:
        if path in self.files:
            return self.files[path]
        if self.default is not None:
            return self.default
        raise FileNotFoundError(path)

    def exists(self, path: str) -> bool:
        return path in self.files

    def iter_paths(self, prefix: str = "") -> list[str]:
        return sorted(p for p in self.files if p.startswith(prefix))

    def list(self, prefix: str) -> list[str]:
        """The editor's ``islandview.CFiles.list`` (a mod's files and the game's)."""
        return self.iter_paths(prefix)


class FakeDb:
    """The asset database as far as a reader asks it by GUID."""

    def __init__(self, *assets: SAsset) -> None:
        self.assets = {a.guid: a for a in assets}

    def by_guid(self, guid: int) -> SAsset | None:
        return self.assets.get(guid)

    def by_template(self, template: str):
        return (a for a in self.assets.values() if a.template == template)


OWN_TEMPLATE_BASES = (
    "<Templates><Group>"
    "<Template><Name>Warehouse</Name><Properties><Standard /><Upgradable /><IncidentInfectable /></Properties></Template>"
    "<Template><Name>Guildhouse</Name><Properties><Standard /><ItemContainer><SocketCount>3</SocketCount>"
    "</ItemContainer></Properties></Template>"
    "<Template><Name>OrnamentalBuilding</Name><Properties><Standard /><Ornament /></Properties></Template>"
    "<Template><Name>PublicServiceBuilding</Name><Properties><Maintenance /></Properties></Template>"
    "</Group></Templates>"
)  # the vanilla templates our own ones (mod/owntemplates) are made of


def assets117(text: str, templates: str | None = None) -> CAnno117Assets:
    """117's asset list given as text, no install needed; ``templates``: its ``templates.xml`` where a test needs it."""
    source = CAnno117Assets.__new__(CAnno117Assets)
    source.m_text = text
    source._m_templates = templates
    return source


def asset_xml(template: str, guid: int, name: str, body: str = "", *, standard: str = "", tail: str = "") -> str:
    """One ``<Asset>`` as 117's asset list writes it: ``standard`` adds to the Standard block, ``tail`` follows
    the body inside Values."""
    return (
        f"<Asset><Template>{template}</Template><Values><Standard><GUID>{guid}</GUID><Name>{name}</Name>{standard}"
        f"</Standard>{body}{tail}</Values></Asset>"
    )


def write(base: Path, rel: str, content: str | bytes = "") -> Path:
    """The file ``base/rel`` with ``content`` (text as UTF-8 with LF line ends), its folders made; the path comes back."""
    path = base / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        path.write_bytes(content)
    else:
        path.write_text(content, encoding="utf-8", newline="\n")
    return path


INSTALL_VARS = {game: installs.env_var(game) for game in installs.GAMES}  # the one rule, ``installs.env_var``


def installed(game: str):
    """An installed game's files for a real-data test, read by the game's archive rules: the folder its variable in
    ``INSTALL_VARS`` names, or None without one (the test then skips). 117 gives ``CAnno117Files``, the rest a tree."""
    folder = os.environ.get(INSTALL_VARS[game])
    if not folder or not Path(folder).is_dir():
        return None
    return _installed_tree(game, folder)


@functools.cache
def _installed_tree(game: str, folder: str):
    """One tree per game and folder for the whole run: its readers only read, and an index is built once."""
    if game == "anno2070":
        return CSourceTree(folder)
    if game == "anno117":
        return CAnno117Files(folder)
    return installs.GAMES[game].tree(Path(folder))


def value_definition(name: str, kind: str, extra: str = "", items: str = "") -> str:
    inner = f"<Items>{items}</Items>" if items else ""
    return f"<ValueDefinition><DataType>{kind}</DataType><Name>{name}</Name>{extra}{inner}</ValueDefinition>"


class FakeIconTable:
    """``CIconTable.export`` for a context's ``m_icons``: an icon for the GUIDs it has, every call recorded."""

    def __init__(self, guids: Iterable[int], pictures: dict[int, bytes] | None = None) -> None:
        self.guids, self.calls, self.pictures = set(guids), [], pictures or {}

    def export(self, guid: int, destination: Path) -> Path | None:
        self.calls.append(guid)
        return destination if guid in self.guids else None

    def tile(self, guid: int):
        """The icon as an image of its own bytes (``pictures``, else one per GUID); None where there is none."""
        if guid not in self.guids:
            return None
        picture = self.pictures.get(guid, str(guid).encode())
        return type("Tile", (), {"tobytes": lambda tile: picture})()


def icon_install(folder: Path, guids: Iterable[int]) -> CSourceTree:
    """A 2070 install under ``folder`` whose icon table gives each of ``guids`` a 4 x 4 tile of one atlas (tile i
    for the i-th GUID, all opaque red); Pillow is needed to write the atlas."""
    from PIL import Image

    root = folder / "Data1"
    entries = "".join(
        f"<i><GUID>{guid}</GUID><Icons><i><IconFileID>30</IconFileID><IconIndex>{i}</IconIndex></i></Icons></i>"
        for i, guid in enumerate(guids)
    )
    atlas_map = (
        "<IconFileMap><IconFile><IsGameIcon>1</IsGameIcon><IconFilename>data/graphics/ui/icons/atlas.png"
        "</IconFilename><IconWidth>4</IconWidth><IconHeight>4</IconHeight><IconFileID>30</IconFileID></IconFile>"
        "</IconFileMap>"
    )
    for rel, text in {"data/config/game/icons.xml": f"<Icons>{entries}</Icons>", ICON_MAP: atlas_map}.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8", newline="\n")
    (root / "data/graphics/ui/icons").mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", (64, 64), (255, 0, 0, 255)).save(root / "data/graphics/ui/icons/atlas.png")
    return CSourceTree(folder)


ICON_MAP = "data/config/gui/iconfilemap.xml"


class FakeListedTree(FakeTree):
    """What 117's ``Files`` adds to a tree: ``list`` by prefix."""

    def list(self, prefix: str) -> list[str]:
        return sorted(p for p in self.files if p.startswith(prefix))


def load_script(name: str):
    """``scripts/<name>.py`` loaded as a module of that name, for the tests of a script; the scripts it imports
    by bare name (``uipatternkit``) are found beside it, as when it runs."""
    folder = str(REPO_ROOT / "scripts")
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault(name, module)
    sys.path.insert(0, folder)
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(folder)
    return module


def require_fxc(library: str | None = None) -> fxc.CFxc:
    """The FXC compiler (``library`` names which one); the test skips where there is none."""
    if sys.platform != "win32":
        pytest.skip("FXC is part of Windows")
    try:
        return fxc.CFxc.find(library=library) if library else fxc.CFxc.find()
    except fxc.CFxcMissing as error:
        pytest.skip(str(error))


class FakeIslandFiles(FakeFiles):
    """``islandview.CFiles`` as the island build reads it: ``list`` is ``iter_paths``."""

    def list(self, prefix: str) -> list[str]:
        return self.iter_paths(prefix)

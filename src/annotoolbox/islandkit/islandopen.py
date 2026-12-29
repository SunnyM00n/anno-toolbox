"""Opening an island: the settings and a game's files in, the island's editor class out. ``CIslandOpener`` is the part of
``editorapp.CApp`` that makes ``m_editor`` and ``m_island`` (a built island, a vanilla 117 one, a 2070 one, another
game's, a mod folder's, a blank one), over the games' files it reads once per folder. It holds no window, job or
install: ``CApp`` adds those, and ``islandfiles`` opens an island read-only through ``viewer_class`` without it.
The host supplies ``m_settings`` and ``m_games`` (``CApp``). The opener also holds the folders and the 2070 island
list the opening reads (``workspace``, ``mod_dir``, ``edits_dir``, ``cache_dir``, ``islands2070``).
"""

from __future__ import annotations

import importlib
import re
from pathlib import Path
from typing import Any

import numpy as np

from ..infra.i18n import tr
from ..islands import islandedits
from ..islands.islandgrid import HEIGHT_UNITS
from ..islands.islandview import CFiles
from ..othergames import installs, isd1701
from ..suite.apps import features
from ..suite.project import project
from ..suite.settings import CSettings, is_2070, usable_workspace
from . import blankisland, islandeditor
from .formats.a7m import edit117 as a7m_edit117
from .formats.isd import blank as isd_blank
from .formats.isd import islandlist as isd_islandlist
from .othergames import archivedelivery, oldenginebuild

MOD_ID = "anno2070-islands"  # the folder of the mod the island build writes (``mod_dir``)
BUILDABLE = (
    "anno117",
    "anno2070",
    "anno1800",
    "anno2205",
    "anno1404",
    "anno1701",
)  # the games whose edits a build reads
NATIVE = ("anno117", "anno2070")  # the editor's own games (the rest are "other games": ``gameviewers``)
ISLANDS_2070 = "data/levels/islands/normal/"  # the islands the list names by their stem (the others by path)
POOLS = ("data/anno2070/islands/pool", "data/anno2070/addon/islands/pool")  # where a built island lies in the mod


PLAIN_GROUND = ("anno1404", "anno1701")  # their blank islands are painted one material (``blankisland.plain_ground``)
BLANKABLE = ("anno1800", "anno1404", "anno1701")  # a blank island is one of the game's own, cleared (``open_blank``)
OLD_ENGINE = installs.keys(
    lambda game: game.granny
)  # 1404, 1701: built into one of the game's archives (oldenginebuild)
VIEWER_CLASSES = {  # ``installs.SGame.editor`` -> (module, class) of the editor that opens its islands
    "a7m": ("othergames.a7mviewer", "CA7mViewer"),
    "a6m": ("othergames.a7mviewer", "CA6mViewer"),
    "isd": ("othergames.gameviewers", "CIsdViewer"),
    "isd1701": ("othergames.gameviewers", "CIsd1701Viewer"),
}


def viewer_class(kind: str):
    """The editor class of another game's islands (``installs.SGame.editor``), imported when asked for: the 2070-format
    viewers draw models and are not needed by an application restricted to 1800."""
    module, name = VIEWER_CLASSES[kind]
    return getattr(importlib.import_module(f"{__package__}.{module}"), name)


def edit_file2070(source: str) -> str:
    """The edit file of a 2070 island: by its stem under ``ISLANDS_2070``, else by its folders too,
    so two islands of one name (a campaign's ``n_s01`` and the pool's) never share one."""
    from .formats.isd import edit as isd_edit

    if source.startswith(ISLANDS_2070):
        return isd_edit.edit_name(source)
    slug = re.sub(r"[^a-z0-9_]+", "-", source.lower().removesuffix(".isd").replace("/levels/", "/")).strip("-")
    return f"{isd_edit.EDIT_PREFIX}{slug}.json"


def builder_for(source_game: str, target_game: str) -> Any:
    """The island build registered for that route (``features.BUILDERS``), or None: this edition has none."""
    found = (
        builder
        for builder in features.extensions(features.BUILDERS).values()
        if (source_game, target_game) in builder.routes
    )
    return next(found, None)


class CIslandOpener:
    """Opens islands for a host that holds the settings (see the module's docstring). What is open is
    ``m_editor`` (its editor) and ``m_island`` (kind, name, path, editable, buildable)."""

    m_games: tuple[str, ...] | None
    m_settings: CSettings
    m_editor: Any  # the open island's editor class (islandeditor, a7m/isd viewers: one interface)
    m_island: dict | None
    _m_game117: tuple[str, Any] | None  # (install folder, its Anno117Files)
    _m_trees: dict[str, tuple[str, Any]]  # game key -> (folder, its archives' tree)
    _m_list2070: tuple[str, dict, dict] | None = None  # (install folder, name -> path, name -> group)

    def wants(self, key: str) -> bool:
        """Whether the game (``anno117``, ``anno1800``, ...) is part of this application."""
        return self.m_games is None or key in self.m_games

    # paths
    @property
    def workspace(self) -> Path:
        return usable_workspace(self.m_settings.workspace)

    @property
    def mod_dir(self) -> Path:
        return self.workspace / MOD_ID

    @property
    def edits_dir(self) -> Path:
        """The open project's island edits (the workspace's when no project is open)."""
        return project.folder_of(self.m_settings) / project.ISLAND_EDITS

    @property
    def cache_dir(self) -> Path:
        return self.workspace / "editor-cache"

    def islands2070(self) -> tuple[dict[str, str], dict[str, str]]:
        """Every 2070 island, read once per install: ``{list name: path}`` and ``{list name: group}``. The list names
        an island under ``ISLANDS_2070`` (the normal pool and its variants) by its stem, any other by its path."""
        folder = self.m_settings.anno2070
        if self._m_list2070 is None or self._m_list2070[0] != folder:
            tree = self.tree2070()
            paths = isd_islandlist.island_paths(tree)
            names = {(Path(path).stem if path.startswith(ISLANDS_2070) else path): path for path in paths}
            by_path = isd_islandlist.island_groups(tree, paths)
            self._m_list2070 = (folder, names, {name: by_path[path] for name, path in names.items()})
        return self._m_list2070[1], self._m_list2070[2]

    # the games' files
    def tree2070(self):
        """2070's files; the patch9.rda the editor wrote is left out, so the editor and a build start from the game's."""
        return archivedelivery.tree2070(Path(self.m_settings.anno2070))

    def game117(self):
        """The 117 install's files (``CAnno117Files``), read once per folder."""
        from ..sources.anno117 import CAnno117Files

        if self._m_game117 is None or self._m_game117[0] != self.m_settings.anno117:
            self._m_game117 = (self.m_settings.anno117, CAnno117Files(Path(self.m_settings.anno117)))
        return self._m_game117[1]

    def files(self, mod: Path | None = None) -> CFiles:
        """117's files with a mod folder in front (the workspace's built islands unless ``mod`` says otherwise; a mod
        asked for by folder is read with its archives too)."""
        return CFiles(self.game117(), self.mod_dir if mod is None else mod, should_include_archives=mod is not None)

    def game_tree(self, key: str):
        """The archives of another game's install (``installs``), read once per folder."""
        folder = getattr(self.m_settings, key)
        if key not in self._m_trees or self._m_trees[key][0] != folder:
            replace = None
            if key in OLD_ENGINE:  # an archive the editor wrote is read as the game's own
                replace = oldenginebuild.replacement(
                    key, Path(folder), archivedelivery.old_engine_backups(self.m_settings, key)
                )
            self._m_trees[key] = (folder, installs.GAMES[key].tree(Path(folder), replace))
        return self._m_trees[key][1]

    def island_tree(self, game: str):
        """The files a game's island list is read from: 117's behind ``Files`` (a mod's islands count), else its tree."""
        return self.files() if game == "anno117" else self.game_tree(game)

    def open_project_island(self, path: str) -> dict:
        """An island of the imported mod as the project holds it: that file is the base, the edit file
        (``island-edits/117_<island>.json``) holds what is changed, and nothing is changed by opening it."""
        files = CFiles(self.game117(), self.edits_dir / "anno117")
        path = path.replace("\\", "/")
        edits = self.edits_dir / a7m_edit117.edit_name(path)
        return self._open117(files, path, edits, "anno117", Path(path).stem, is_buildable=True, meta={"source": path})

    # opening an island
    def open(self, kind: str, name: str) -> dict:
        """Open an island in the editor: a built one (``built``), a vanilla 117 one (``anno117``, 117
        mode) or a 2070 one for 2070 itself (``anno2070``: its name in ``ISLANDS_2070``, or its path), or
        another game's (its key). A 2070 island to build, or a new one, is built first (``build``).
        Returns what is open (``island``)."""
        if not self.wants(kind) and kind in (*installs.GAMES, "anno117", "anno2070", "built"):
            raise ValueError(tr("islands.application_only_opens_islands", games=", ".join(self.m_games or ())))
        if kind == "anno2070":
            return self._open2070(name)
        if kind in installs.GAMES and kind not in NATIVE:
            return self._open_other(kind, name)
        if kind == "built":
            stem = f"a2070_{name}"
            files = self.files()
            candidates = [f"{pool}/{folder}/{folder}.a7m" for pool in POOLS for folder in (f"{stem}_base", stem)]
            path = next((candidate for candidate in candidates if files.where(candidate)), candidates[1])
            return self._open117(files, path, self.edits_dir / f"{stem}.json", kind, name, is_buildable=True)
        if kind == "anno117" and (grid := blankisland.grid_of(name)):
            return self.open_blank117(grid)
        if kind == "anno117":  # Anno 117 editing: edited in place, saved by build117
            edits = self.edits_dir / a7m_edit117.edit_name(name)
            return self._open117(self.files(), name, edits, kind, name, is_buildable=True, meta={"source": name})
        raise ValueError(tr("islands.cannot_open_island_build_first", kind=repr(kind)))

    def open_path(self, island: str, mod: Path | None = None, edits: Path | None = None) -> dict:
        """An island file by its game path, in a mod folder (one ``anno-toolbox island build`` built, say) or the
        game: the island build's ``_base`` copy when the mod has one (the edits draw on top), the edit file
        ``edits`` (default: the checkout's island-edits/<island>.json, as ``island build`` reads it). Such an
        island is built by ``island build``, not by the app."""
        files = self.files(mod)
        island = island.replace("\\", "/")
        stem = Path(island).stem
        base = f"{island.rsplit('/', 2)[0]}/{stem}_base/{stem}_base.a7m"
        if files.where(base):
            island = base
        if edits is None:
            build = builder_for("anno2070", "anno117")
            edits = Path(build.default_edits_dir() if build else self.edits_dir) / f"{stem}.json"
        return self._open117(files, island, edits, "file", stem, is_buildable=False)

    def _open117(
        self, files: CFiles, path: str, edits: Path, kind: str, name: str, is_buildable: bool, meta: dict | None = None
    ) -> dict:
        """A 117 island (built or vanilla) with its edit file; the mod's assets.xml names the models of slots
        and trees, the 2070 install (when found) fills the library."""
        assets = files.m_mod_root / "data/base/config/export/assets.xml" if files.m_mod_root else None
        mod_assets = assets.read_text(encoding="utf-8") if assets and assets.is_file() else ""
        tree = self.tree2070() if is_2070(Path(self.m_settings.anno2070)) else None
        editor = a7m_edit117.CVanillaEditor if kind == "anno117" else islandeditor.CIslandEditor
        self.m_editor = editor(files, path, self.cache_dir, mod_assets, edits, tree)
        self.m_editor.m_edit_meta = dict(meta or {})
        if kind == "anno117":
            self.m_editor.m_other_games = self.material_games("anno117")
        self.m_island = {"kind": kind, "name": name, "path": path, "editable": True, "buildable": is_buildable}
        return self.m_island

    def _open2070(self, name: str) -> dict:
        from .formats.isd import edit as isd_edit

        tree = isd_blank.with_new_islands(self.tree2070(), self.edits_dir, isd_edit.EDIT_PREFIX)
        source = name if name.endswith(".isd") else self.islands2070()[0].get(name, f"{ISLANDS_2070}{name}.isd")
        if not tree.exists(source):
            raise FileNotFoundError(tr("islands.no_2070_island", source=source))
        edits = self.edits_dir / edit_file2070(source)
        self.m_editor = isd_edit.CIsland2070Editor(tree, source, self.cache_dir, edits)
        self.m_island = {
            "kind": "anno2070",
            "name": Path(source).stem,
            "path": source,
            "editable": True,
            "buildable": True,
        }
        return self.m_island

    def open_blank2070(self, size_tiles: int) -> dict:
        """A new 2070 island from scratch (``formats.isd.blank``) for Anno 2070 editing: its edit file names it on the
        first open and is kept after, the island being the mapper's own from then on."""
        edits = self.edits_dir / edit_file2070(isd_blank.source(size_tiles))
        if not edits.is_file():
            islandedits.save(edits, isd_blank.new_edits(size_tiles))
        return self._open2070(isd_blank.name(size_tiles))

    def _open_other(self, key: str, path: str) -> dict:
        """Another game's island (``installs``, ``gameviewers``): edited into an edit file of its own (the
        native file stays untouched; ``BUILDABLE`` says whose edits a build reads)."""
        game = installs.GAMES[key]
        if game.editor is None:
            raise ValueError(tr("islands.no_editor_reads_islands_yet", game=game.name))
        tree = self.game_tree(key)
        if not tree.exists(path):
            raise FileNotFoundError(tr("islands.no_game_island_path", game=game.name, path=path))
        edits = self.edits_dir / f"{installs.GAMES[key].edit_prefix}{Path(path).stem}.json"
        self.m_editor = viewer_class(game.editor)(game, tree, path, self.cache_dir / key, edits)
        if key == "anno1800":
            self.m_editor.m_other_games = self.material_games(key)
        self.m_island = {
            "kind": key, "name": Path(path).stem, "path": path, "editable": True, "buildable": key in BUILDABLE
        }  # fmt: skip
        return self.m_island

    def open_blank117(self, grid_tiles: int) -> dict:
        """A new 117 island from scratch (``blankisland``): the vanilla island of ``grid`` tiles, cleared and
        reshaped by the edit file made on the first open (kept after: the island is the mapper's from then on)."""
        source, name = blankisland.donor(grid_tiles), blankisland.name(grid_tiles)
        edits = self.edits_dir / f"{a7m_edit117.EDIT_PREFIX}{name}.json"
        meta = {"source": source, "target": "new", "name": name, "clear": True}
        opened_island = self._open117(self.files(), source, edits, "anno117", name, is_buildable=True, meta=meta)
        if not edits.is_file():
            corners = self.m_editor.m_view.height_map[::2, ::2] / HEIGHT_UNITS  # the game's map has 2 samples a tile
            islandedits.save(edits, blankisland.blank_edits(corners, grid_tiles, self.m_editor.forest()["tiles"]))
        return opened_island

    def open_blank(self, key: str, path: str, is_shaped: bool = False) -> dict:
        """A new blank island of 1800, 1404 or 1701: the game's island ``path`` with its objects (and props, rivers)
        taken off at the build (``"clear"`` in its edit file), its terrain and coast kept. ``is_shaped``: its ground is
        also reshaped into a plateau island (``blankisland``) when the edit file holds no heights yet - after that the
        ground is the mapper's own. 2205 has no such island: its sessions are whole maps (island-editor "New islands")."""
        if key not in BLANKABLE:
            raise ValueError(tr("islands.no_blank_islands", game=installs.GAMES[key].name))
        edits = self.edits_dir / f"{installs.GAMES[key].edit_prefix}{Path(path).stem}.json"
        islandedits.save(edits, {**islandedits.load(edits), "source": path, "game": key, "clear": True})
        opened_island = self._open_other(key, path)
        if key in PLAIN_GROUND and not islandedits.load(edits).get("paint"):
            self._plain_ground(key, edits)
        if is_shaped and not islandedits.load(edits).get("heights"):
            corners, size_tiles = self._corner_heights(key)
            shape = blankisland.blank_edits(corners, size_tiles, source=path)
            islandedits.save(edits, {**islandedits.load(edits), "heights": shape["heights"]})
        return opened_island

    def _plain_ground(self, key: str, edits: Path) -> None:
        """A blank island's ground made one material, the donor's most common (``blankisland.plain_ground``), so the
        donor island's own painting does not show; the island is left as it is when its ground cannot be read."""
        try:
            ground = self.m_editor.ground()
            material = blankisland.dominant_material(ground, self.m_editor.ground_weights())
            size_tiles = self._corner_heights(key)[1]
        except (OSError, KeyError, ValueError, AttributeError, NotImplementedError):
            return
        if material is not None:
            islandedits.save(
                edits, {**islandedits.load(edits), "paint": blankisland.plain_ground(size_tiles, material)}
            )

    def _corner_heights(self, key: str) -> tuple[np.ndarray, int]:
        """The open island's corner heights in the view's units (one a tile corner) and its size in tiles."""
        view = getattr(self.m_editor, "m_view", None)
        if view is not None:  # a new-engine island: two samples a tile
            heights = view.heights()
            step = (heights.shape[0] - 1) // view.size
            return heights[::step, ::step], view.size
        island_data = self.m_editor.m_isl
        scale = 1 / isd1701.TILE if key == "anno1701" else 1.0
        return np.asarray(island_data.heightmap(), np.float64) * scale, island_data.m_width

    def material_games(self, key: str) -> dict:
        """The other games of ``key``'s engine generation whose installs are set, as their files (``othermaterials``
        reads their ground materials for a palette)."""
        from ..islands.ports.regions import generation
        from .formats.a7m.reader import CGameFiles

        out = {}
        for other in (game for game in generation() if game != key):
            if not installs.GAMES[other].is_install(Path(getattr(self.m_settings, other, "") or ".")):
                continue
            out[other] = CFiles(self.game117()) if other == "anno117" else CFiles(CGameFiles(self.game_tree(other)))
        return out


class CIslandReader(CIslandOpener):
    """An opener with no window, jobs or install of its own: for a program that only shows islands (the UI editor's
    world preview). ``games``: the keys of the only games it deals with, None for all."""

    def __init__(self, settings: CSettings, games: tuple[str, ...] | None = None) -> None:
        unknown = [game for game in games or () if game not in installs.GAMES]
        if unknown:
            raise ValueError(f"unknown games {unknown}: {', '.join(installs.GAMES)}")
        self.m_games = tuple(games) if games else None
        self.m_settings = settings
        self.m_editor = None
        self.m_island = None
        self._m_game117 = None
        self._m_trees = {}

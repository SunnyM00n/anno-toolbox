"""The island editor's application state, behind the workbench window (``desktop``): the settings (the Toolbox's,
``suite.settings``), the island lists per game (``islandcatalogue``), opening an island (a built one, a vanilla 117 one, a 2070 one,
another game's, or an island file of any mod folder), and the build / install jobs that write the mods, in the
background with their log.
Everything the app writes lives in its workspace folder: the mods it builds, the edit files, the cached
meshes and textures. Plan and use: ``docs/apps/island-editor.md``.
"""

from __future__ import annotations

import re
import shutil
import threading
import traceback
from pathlib import Path

from ..infra.i18n import tr, trn
from ..islandkit import islandeditor
from ..islandkit.formats.a7m import edit117 as a7m_edit117
from ..islandkit.formats.a7m import edit1800 as a7m_edit1800
from ..islandkit.formats.isd import islandlist as isd_islandlist
from ..islandkit.islandopen import MOD_ID, builder_for
from ..islandkit.othergames import archivedelivery
from ..islands.islandview import CFiles
from ..modloader import modswap
from ..othergames import installs
from ..render import nativegpu
from ..render.nativelook import apply_hardware
from ..suite.apps import extspecs, features
from ..suite.link import linkannounce
from ..suite.settings import CSettings, settings_file
from .islandcatalogue import CIslandCatalogue

MOD_NAME = "Anno 2070 islands (island editor)"
MOD_ID_117 = "anno117-islands"  # Anno 117 editing: vanilla islands edited (formats.a7m.edit117)
MOD_NAME_117 = "Anno 117 islands (island editor)"
MOD_ID_1800 = "anno1800-islands"  # Anno 1800 editing: islands edited in place (formats.a7m.edit1800)
MOD_NAME_1800 = "Anno 1800 islands (island editor)"
PORT_MODS = {"anno117": "anno117-ported-islands", "anno1800": "anno1800-ported-islands"}  # islandconvert
NEW_SIZES = (128, 160, 192, 224, 256)


class CJobStopped(Exception):
    """The person stopped the job: ``CJob.log`` raises it on the job's thread."""


class CJob:
    """One background task (a build, an install) with its log. ``stop()`` ends it at its next ``log`` line, as a
    failure of that step would (what a step wrote is swapped in whole or not at all); a step that must run whole
    (an install, a restore) reports through ``note``. Kept beside ``background.CJobTalk``: this one has no Qt and is
    polled (``status``), the other talks to a window by signal."""

    def __init__(self, name: str, work) -> None:
        self.m_name = name
        self.m_lines: list[str] = []
        self.m_state = "running"
        self.m_result = None
        self._m_stop = threading.Event()
        self._m_thread = threading.Thread(target=self._run, args=(work,), daemon=True)
        self._m_thread.start()

    def log(self, line: str) -> None:
        """A line of the log, and the place where a stopped job ends."""
        if self._m_stop.is_set():
            raise CJobStopped
        self.m_lines.append(str(line))

    def note(self, line: str) -> None:
        """A line of the log from a step a stop must not cut short."""
        self.m_lines.append(str(line))

    def stop(self) -> None:
        """Ask the job to end at its next log line (state ``stopped``); nothing happens to one that has ended."""
        self._m_stop.set()

    def _run(self, work) -> None:
        try:
            self.m_result = work(self)
            self.m_state = "done"
        except CJobStopped:
            self.note(tr("islands.job_stopped", name=self.m_name))
            self.m_state = "stopped"
        except (Exception, SystemExit) as error:  # the window shows what went wrong; the app stays up
            self.m_lines += traceback.format_exc().splitlines()
            self.note(tr("islands.failed_error", error=error))
            self.m_state = "failed"

    def status(self, since: int = 0) -> dict:
        """The job's state and its log from line ``since``; ``next`` is the line to ask from the next time."""
        state, lines = self.m_state, self.m_lines[since:]  # the state first: a job that ended has logged its last line
        return {"name": self.m_name, "state": state, "lines": lines, "next": since + len(lines)}

    def wait(self, timeout_s: float | None = None) -> bool:
        """Wait up to ``timeout_s`` seconds (None: until it ends) for the job's thread; whether it has ended."""
        self._m_thread.join(timeout_s)
        return not self._m_thread.is_alive()


class CApp(CIslandCatalogue):
    """What the window acts on: the settings, the open island's editor and what it is (``island``: kind, name,
    path, editable, buildable), the running job."""

    def __init__(
        self,
        settings_path: Path | None = None,
        games: tuple[str, ...] | None = None,
        settings: CSettings | None = None,
    ) -> None:
        """``games``: the keys of the only games the application deals with, None for all;
        ``settings``: the record the Toolbox's other apps share (read from ``settings_path`` when not given)."""
        unknown = [game for game in games or () if game not in installs.GAMES]
        if unknown:
            raise ValueError(f"unknown games {unknown}: {', '.join(installs.GAMES)}")
        self.m_games = tuple(games) if games else None
        self.m_settings_path = settings_path or settings_file()
        self.m_settings = settings or CSettings.load(self.m_settings_path)
        apply_hardware(self.m_settings.hardware)  # "Hardware acceleration": read when a window makes its 3D device
        nativegpu.want(self.m_settings.native_shaders)  # View > Rendering > The game's shipped shaders
        self.m_editor: islandeditor.CIslandEditor | None = None
        self.m_island: dict | None = None
        self.m_job: CJob | None = None
        self._m_game117: tuple[str, object] | None = None  # (install folder, its Anno117Files)
        self._m_trees: dict[str, tuple[str, object]] = {}  # game key -> (folder, its archives' tree)
        self.m_trash: modswap.Trash = modswap.recycle  # where a replaced build or install goes

    def problems(self) -> list[str]:
        """What keeps every tab from working (the workspace); a missing game shows on its own tab (``need``)."""
        return self.m_settings.problems(())

    def need(self, *keys: str, needs_mods_folder: bool = False) -> None:
        """A ``RuntimeError`` naming what an action lacks: the workspace, the games ``keys``, with ``mods`` 117's mods
        folder (an install into it)."""
        missing = [*self.problems(), *(message for key in keys if (message := self.m_settings.missing(key)))]
        missing += self.m_settings.mods_problems() if needs_mods_folder else []
        if missing:
            raise RuntimeError("; ".join(missing))

    def mod_islands(self, mod: Path) -> list[str]:
        """The islands (game paths of ``.a7m`` files) a mod folder holds, loose or packed in one of its archives; the
        build's ``_base`` copies, which only carry what the editor draws edits on, are left out."""
        return [
            game_path
            for game_path in self.files(Path(mod)).mod_paths(".a7m")
            if not Path(game_path).stem.endswith("_base")
        ]

    def project_islands(self) -> list[str]:
        """The islands (game paths of ``.a7m`` files) of the mod the open project imported: the base its edit files are
        made against (``projectpart.base_folder``); the build's ``_base`` copies are left out."""
        root = self.edits_dir / "anno117"
        if not root.is_dir():
            return []
        found = CFiles(self.game117(), root).mod_paths(".a7m")
        return [game_path for game_path in found if not Path(game_path).stem.endswith("_base")]

    # settings
    def set_settings(self, data: dict) -> None:
        known = {name: value for name, value in data.items() if self.m_settings.knows(name)}
        for name, value in known.items():  # all checked before any is set
            if not self.m_settings.accepts(name, value):
                raise ValueError(
                    f"setting {name}: expected {type(self.m_settings.value(name)).__name__}, got {value!r}"
                )
        for name, value in known.items():
            self.m_settings.set_value(name, value)
        self.m_settings.save(self.m_settings_path)
        self._m_game117 = None

    def save_layout(self, layout: dict) -> None:
        """Keep the window's layout (``{}`` forgets it) next to the settings, for the next run."""
        self.m_settings.set_value("layout", layout)
        self.m_settings.save(self.m_settings_path)

    def release_island(self) -> None:
        """Let go of the open island's editor (its file, ground and parsed data: hundreds of MB of an island of Egypt's
        size) once its window closed it; the next open makes its own (performance.md 6.14)."""
        self.m_editor = None
        self.m_island = None

    # jobs
    def _start(self, name: str, work) -> CJob:
        if self.m_job and self.m_job.m_state == "running":
            raise RuntimeError(tr("islands.name_still_running", name=self.m_job.m_name))
        self.m_job = CJob(name, work)
        return self.m_job

    def convert(self, source_game: str, island: str, target_game: str) -> CJob:
        """Build an island of one game for another, as a background job (only 2070 for 117 exists)."""
        if builder_for(source_game, target_game) is None:
            note = (
                ""
                if features.extensions(features.BUILDERS)
                else tr("islands.building_islands_state", state=tr(features.NOT_IN_EDITION))
            )
            raise ValueError(
                tr(
                    "islands.no_island_build_yet",
                    source=source_game,
                    target=target_game,
                    note=note,
                )
            )
        if source_game == "anno2070" and (reason := self.unconvertible(island)):
            raise ValueError(tr("islands.island_cannot_built_reason", island=island, reason=reason))
        return self.build(Path(island).stem.lower() if island.endswith(".isd") else island, install_enabled=False)

    def unconvertible(self, island: str) -> str | None:
        """Why a 2070 island (its list name, or path) has no island build; None when it has one or is a new island."""
        names = self.islands2070()[0] if not self.m_settings.missing("anno2070") else {}
        path = names.get(island) or (island if island.endswith(".isd") else None)
        if path is None:
            return None  # a bare name the pool holds, or a blank island: the build looks it up itself
        build = builder_for("anno2070", "anno117")
        if build is None:
            return tr(features.NOT_IN_EDITION)
        return isd_islandlist.convertible([*names.values(), path], build.island_dirs()).get(path)

    def build(self, island: str, install_enabled: bool = False) -> CJob:
        """Build the mod for ``island`` (a 2070 name, or ``new<SIZE>``) with its edit file, in the
        background; then install it into the mods folder if asked."""
        if not re.fullmatch(r"new\d+|[a-z0-9_]+", island):
            raise ValueError(f"not an island name: {island!r}")
        self.need("anno2070", "anno117", needs_mods_folder=install_enabled)

        builder = builder_for("anno2070", "anno117")
        if builder is None:
            raise RuntimeError(tr("islands.building_2070_islands", state=tr(features.NOT_IN_EDITION)))

        def work(job: CJob):
            builder.run(
                extspecs.SBuildRequest(
                    source_folder=Path(self.m_settings.anno2070),
                    anno117=Path(self.m_settings.anno117),
                    out=self.mod_dir,
                    island=island,
                    edits_dir=self.edits_dir,
                    mod_id=MOD_ID,
                    mod_name=MOD_NAME,
                    log=job.log,
                )
            )
            job.log(tr("islands.built_island_into_folder", island=island, folder=self.mod_dir))
            if install_enabled:
                self._install(job)
            return island

        return self._start(tr("islands.build_island", island=island), work)

    def build117(self, install_enabled: bool = False) -> CJob:
        """Anno 117 editing: write every edited 117 island into its mod (``formats.a7m.edit117``), then install it."""
        self.need("anno117", needs_mods_folder=install_enabled)
        out = self.workspace / MOD_ID_117

        def work(job: CJob):
            files = CFiles(self.game117())  # the vanilla islands, nothing of the 2070 mod
            others = self.material_games("anno117")
            written = a7m_edit117.build(
                files, self.edits_dir, out, MOD_ID_117, MOD_NAME_117, job.log, others=others, trash=self.m_trash
            )
            job.log(trn("islands.n_islands_into_folder", len(written), folder=out))
            if install_enabled:
                self._copy_mod(job, out, MOD_ID_117)
            return written

        return self._start(tr("islands.build_117_islands"), work)

    def port_side(self, key: str):
        """A game as ``islandconvert`` reads it (117's files, the others' archives), with its folder."""
        from ..islandkit.ports.islandconvert import CGameSide

        root = Path(getattr(self.m_settings, key, "") or ".")
        if key == "anno117":
            return CGameSide(key, CFiles(self.game117()), self.cache_dir, root)
        if not installs.GAMES[key].is_install(root):
            raise RuntimeError(tr("islands.not_found_set_folder_games", game=installs.GAMES[key].name))
        return CGameSide(key, self.game_tree(key), self.cache_dir, root)

    def convert_region(
        self,
        key: str,
        path: str,
        target: str,
        install_enabled: bool = False,
        fit: str = "",
        reskin_enabled: bool = False,
    ) -> CJob:
        """An island of ``key`` made into an island of the region ``target`` (``islandconvert``), written as a new island
        into the workspace's port mod of the target game; with ``install``, copied into that game's mods folder.
        ``fit``: how the game places it (``islandconvert.SRequest.fit``); ``reskin``: keep the models only the source
        has, drawn with the target's ground (``portreskin``)."""
        from ..islandkit import slotlinks
        from ..islandkit.ports import islandconvert

        game = target.split(":", 1)[0]
        mods = Path(self.m_settings.mods if game == "anno117" else self.m_settings.mods1800 or ".")
        if install_enabled and not mods.is_absolute():
            raise RuntimeError(tr("islands.set_target_games_mods_folder"))
        out = self.workspace / PORT_MODS[game]

        def work(job: CJob):
            # the games' indexes are opened here, in the job: reading an install is seconds of work
            job.log(tr("islands.opening_game", game=key))
            source_side = self.port_side(key)
            target_side = source_side if game == key else self.port_side(game)
            links = slotlinks.load(slotlinks.path_for(self.workspace, key, game))
            request = islandconvert.SRequest(
                key, path, target, fit=fit, should_reskin=reskin_enabled, slot_links=tuple(links.items())
            )
            done = islandconvert.convert(source_side, target_side, request, log=job.log)
            job.log(islandconvert.summary(done))
            written = islandconvert.write_mod(out, PORT_MODS[game], PORT_MODS[game], game, [done], self.m_trash)
            job.log(trn("islands.n_islands_into_folder", len(written), folder=out))
            if install_enabled:
                self._copy_mod(job, out, PORT_MODS[game], mods)
            return written

        return self._start(tr("islands.port_island", island=Path(path).stem), work)

    def build1800(self, install_enabled: bool = False) -> CJob:
        """Anno 1800 editing: write every edited 1800 island into a mod that replaces it (``formats.a7m.edit1800``) in the
        workspace; with ``install``, copy the mod into 1800's mods folder (the setting ``mods1800``)."""
        mods = Path(self.m_settings.mods1800) if self.m_settings.mods1800.strip() else None
        if install_enabled and (mods is None or not mods.is_absolute()):
            raise RuntimeError(tr("islands.set_anno_1800s_mods_folder"))
        if not installs.GAMES["anno1800"].is_install(Path(self.m_settings.anno1800)):
            raise RuntimeError(tr("islands.anno_1800_not_found_set"))
        out = self.workspace / MOD_ID_1800

        def work(job: CJob):
            from ..islandkit.formats.a7m.reader import CGameFiles

            written = a7m_edit1800.build(
                CGameFiles(self.game_tree("anno1800")),
                self.edits_dir,
                out,
                MOD_ID_1800,
                MOD_NAME_1800,
                job.log,
                self.material_games("anno1800"),
                trash=self.m_trash,
            )
            job.log(trn("islands.n_islands_into_folder", len(written), folder=out))
            if install_enabled:
                self._copy_mod(job, out, MOD_ID_1800, mods)
            return written

        return self._start(tr("islands.build_1800_islands"), work)

    def build_archives(self, key: str, install_enabled: bool = False) -> CJob:
        """Every edited island (2205: session) of a game that loads archives into the archives it loads
        (``archivedelivery.ISLAND_DELIVERIES``), in the workspace; with ``install``, into the game (its own files are
        kept first)."""
        delivery = archivedelivery.ISLAND_DELIVERIES[key]
        if install_enabled:
            delivery.install_ready(self.m_settings)
        delivery.ready(self.m_settings)
        out = self.workspace / delivery.out_name

        def work(job: CJob):
            tree = delivery.tree(self.m_settings)
            files, written = delivery.edited(tree, self.edits_dir, job.log)
            archives = delivery.package(files, written, self.m_settings, job.log, tree)
            if out.exists():
                shutil.rmtree(out)  # the build's own folder: its name is the record's
            if not (written and archives):
                job.log(tr("islands.no_edit_changes_nothing_written", what=delivery.what_one))
                return []
            for relative_path, data in archives.items():
                (out / relative_path).parent.mkdir(parents=True, exist_ok=True)
                (out / relative_path).write_bytes(data)
            job.log(tr("islands.n_what_into_folder", n=len(written), what=tr(delivery.what), folder=out))
            if install_enabled:
                job.log("")  # the last place to stop: the install into the game runs whole
                job.note(delivery.install(out, self.m_settings, job.note))
            return written

        return self._start(tr("islands.build_game_what", game=key.removeprefix("anno"), what=tr(delivery.what)), work)

    def installed(self, key: str) -> bool:
        """Whether an archive of the editor's lies in the game (a restore is then offered)."""
        delivery = archivedelivery.ISLAND_DELIVERIES.get(key)
        return delivery is not None and self.wants(key) and delivery.is_ours(self.m_settings)

    def restore(self, key: str) -> CJob:
        """Give a game its own files back and remove the editor's archives (``SIslandDelivery.restore``)."""
        delivery = archivedelivery.ISLAND_DELIVERIES[key]
        return self._start(
            tr("islands.restore_game", game=key.removeprefix("anno")),
            lambda job: delivery.restore(self.m_settings, job.note),
        )

    def install(self) -> CJob:
        self.need(needs_mods_folder=True)
        return self._start(tr("islands.install"), self._install)

    def _install(self, job: CJob) -> str:
        return self._copy_mod(job, self.mod_dir, MOD_ID)

    def _copy_mod(self, job: CJob, source: Path, mod_id: str, mods: Path | None = None) -> str:
        """Copy a built mod into the mods folder (117's by default) through a staging folder beside it
        (``modswap.place_folder``): a copy that fails leaves the installed mod as it was, the old copy goes to
        ``trash``, and a folder that holds anything but this mod is never replaced."""
        if not (source / "modinfo.json").is_file():
            raise RuntimeError(tr("islands.nothing_built_yet"))
        target = (mods or Path(self.m_settings.mods)) / modswap.check_folder_name(mod_id)
        if not target.is_absolute() or target.name != mod_id:
            raise RuntimeError(tr("islands.refusing_replace_set_mods_folder", target=target))
        modswap.check_holds(target, mod_id)
        before = linkannounce.snapshot(target)
        ignore = shutil.ignore_patterns("*_base", "*.water.json", "tmp.a7m")
        for note in modswap.place_folder(source, target, self.m_trash, ignore=ignore):
            job.note(note)  # the mod is in: the game is told of it whatever the person asks now
        job.note(tr("islands.installed_start_new_game_see", target=target))
        job.note(linkannounce.announce_install(mod_id, target, before).text)
        return str(target)

"""A project: one folder per mod with every app's change sets, the mod's identity and GUID range, and the one build
and install of the mod with every app's output (docs/tool-suite.md, C4).

``CProject.open(folder)`` reads ``project.json`` (a folder without one is a project with a default identity). An app
adds its output as a ``SPart``; ``build`` merges the parts into ``<project>/build/<mod id>`` and checks it, ``install``
copies it into a mods folder. The older games load archives: a ``SDelivery`` packs the files and installs. Stdlib.
The stored fields are pinned (docs/tool-suite.md, "Stored fields"): derive a new fact, or raise ``FORMAT``.
"""

from __future__ import annotations

import copy
import hashlib
import os
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from ...infra.buildcache import write_atomic
from ...infra.i18n import english, tr
from ...mod import modlint
from ...mod.modxml import modinfo
from ...modloader.mods import GAME_NUMBER, MODINFO_NAMES, read_mod
from ...modloader.modswap import CInstallError, Trash, check_folder_name, place_folder, recycle
from ...othergames import installs
from ...sources import gametree
from .. import carry
from ..link import linkannounce
from ..settings import usable_workspace
from . import buildout, guidranges, importmeta, islandguids, modcheck, projectdeps
from .buildout import CFileRef

FILE = "project.json"
FORMAT = carry.current_of("project")
# What a workspace from before projects uses (kept so its islands keep their numbers). The community registry gives
# part of it to another modder: a new project chooses its range instead (``suite.project.guidranges``).
DEFAULT_RANGE = (2_100_000_000, 2_100_999_999)
GAMES = installs.keys(lambda g: g.is_mod_loader)  # the games whose mod loader takes one mod folder
# The games a project delivers an archive to (the Toolbox's delivery table, ``islandkit.othergames.archivedelivery``).
ARCHIVE_GAMES = ("anno2070", "anno1404", "anno2205", "anno1701")
ALL_GAMES = (*GAMES, *ARCHIVE_GAMES)
MODS_GAME = {"anno117": "mods", "anno1800": "mods1800"}  # the settings field of each game's mods folder
ISLAND_EDITS, ASSET_EDITS, UI_EDITS = "island-edits", "asset-edits", "ui-edits"  # each app's work in a project
PART_SUFFIX = ".part"  # a file being written (``buildcache.write_atomic``): never part of a mod
MODEL_EDITS = "model-edits"  # the viewer's: models imported from glTF, by game and game path
_NOT_STORED = ("folder", "defined", "source")  # the record's fields that are no keys of project.json
_MODOPS = re.compile(r"^\s*(?:<\?xml[^>]*\?>\s*)?<ModOps(?:\s[^>]*)?>(.*)</ModOps>\s*$", re.S)


@dataclass
class CProject:
    """The mod a project makes and where its apps keep their work."""

    folder: Path
    mod_id: str = ""
    name: str = ""
    version: str = "0.1.0"
    game: str = "anno117"
    category: str = "Modding"
    description: str = ""
    guid_range: tuple[int, int] = DEFAULT_RANGE
    guid_choice: str = (
        guidranges.CUSTOM
    )  # how the range was chosen: own, public or custom (``suite.project.guidranges``)
    guid_source: str = ""  # a public choice's key (``guidranges.SPublicChoice.key``)
    dependencies: dict = field(default_factory=dict)  # kind -> ModIDs, written into modinfo (``mods.DEPENDENCY_KINDS``)
    bundle: list = field(default_factory=list)  # mod folders built in as nested mods (``projectdeps``)
    defined: bool = False  # whether the folder holds a project.json (else the defaults of an older workspace)
    source: carry.SDoc | None = field(default=None, repr=False, compare=False)  # the file as ``open`` read it

    @property
    def read_only_reason(self) -> str:
        """Why the project is shown but never saved ("" when it can be): its file is a newer Toolbox's."""
        return self.source.reason if self.source is not None and self.source.is_read_only else ""

    @classmethod
    def open(cls, folder: Path) -> CProject:
        folder = Path(folder)
        path = folder / FILE
        if not path.is_file():
            slug = _slug(folder.name) or "my-mod"
            return cls(folder, mod_id=slug, name=folder.name or slug)
        try:
            doc = carry.open("project", path)
            if doc.state == carry.DAMAGED:
                raise ValueError(doc.reason)
            data = doc.data  # a newer file's too: shown, never saved (``save`` refuses it)
            fields = {key: data[key] for key in cls.__dataclass_fields__ if key in data and key not in _NOT_STORED}
            fields["guid_range"] = tuple(int(guid) for guid in data.get("guid_range", DEFAULT_RANGE))
            project = cls(folder, **fields, defined=True, source=doc)
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            raise ValueError(tr("common.project_file_not_read", path=path, error=exc)) from exc
        try:
            project.validate()
        except (TypeError, AttributeError) as exc:  # a value of the wrong kind (a file edited by hand: "mod_id": null)
            raise ValueError(tr("common.project_file_not_read", path=path, error=exc)) from exc
        return project

    def validate(self) -> None:
        first_guid, last_guid = self.guid_range
        if not 0 < first_guid <= last_guid <= 2**31 - 1:
            raise ValueError(tr("common.guid_range_not_positive_32", lo=first_guid, hi=last_guid))
        if self.guid_choice not in guidranges.CHOICES:
            raise ValueError(
                tr(
                    "common.guid_range_choice_none",
                    choice=repr(self.guid_choice),
                    choices=", ".join(guidranges.CHOICES),
                )
            )
        if not re.fullmatch(r"[a-z0-9-]+", self.mod_id):
            raise ValueError(tr("common.mod_id_hold_only_z", mod_id=repr(self.mod_id)))
        projectdeps.validate(self.mod_id, self.dependencies, self.bundle)
        if self.game not in ALL_GAMES:
            raise ValueError(tr("common.project_makes_mod_not", games=", ".join(ALL_GAMES), game=repr(self.game)))

    def save(self) -> Path:
        self.validate()
        held = [
            guid for guid in islandguids.held(self.island_guids) if not self.guid_range[0] <= guid <= self.guid_range[1]
        ]
        if held:
            raise ValueError(
                tr(
                    "common.islands_project_numbered_already_lies",
                    guid=held[0],
                    lo=self.guid_range[0],
                    hi=self.guid_range[1],
                )
            )
        data = {key: copy.deepcopy(getattr(self, key)) for key in self.__dataclass_fields__ if key not in _NOT_STORED}
        data["guid_range"] = list(self.guid_range)
        path = self.folder / FILE
        over = self.source if self.source is not None and self.source.path == path else carry.open("project", path)
        if over.state in (carry.NEWER, carry.DAMAGED):  # a file that must not be replaced: refused before any write
            raise carry.CProjectFileError(over.reason)
        self.folder.mkdir(parents=True, exist_ok=True)
        if not self.defined and not any(self.island_edits.glob("*.json")):  # a new project, not an older workspace
            islandguids.create(self.island_guids, self.guid_range)
        carry.save(path, data, over=over)
        self.source = carry.open("project", path)
        self.defined = True
        return path

    def choose_range(self, choice: str, source: str, custom: tuple[int, int], settings, others=None) -> None:
        """Take the range the choice stands for (``guidranges.resolve``; ``others``: the user's other projects'
        ranges, by default read from the settings' known projects)."""
        taken = others if others is not None else other_ranges(settings, self.folder, self.game)
        self.guid_range = tuple(guidranges.resolve(choice, source, custom, settings, self.game, taken))
        self.guid_choice, self.guid_source = choice, source if choice == guidranges.PUBLIC else ""

    # where each app keeps its work (the island editor's workspace had these already)
    @property
    def island_edits(self) -> Path:
        return self.folder / ISLAND_EDITS

    @property
    def asset_edits(self) -> Path:
        return self.folder / ASSET_EDITS

    @property
    def ui_edits(self) -> Path:
        return self.folder / UI_EDITS

    @property
    def island_guids(self) -> Path:
        return self.folder / islandguids.FILE

    @property
    def build_dir(self) -> Path:
        return self.folder / "build" / self.mod_id


def folder_of(settings) -> Path:
    """The folder of the project the Toolbox has open: the setting ``project``, else the workspace."""
    return Path(settings.project) if settings.project else usable_workspace(settings.workspace)


def current(settings) -> CProject:
    return CProject.open(folder_of(settings))


def remember(settings, folder: Path) -> None:
    """Note a project folder in the settings (the caller saves them), so other projects can keep clear of its range.
    The last one noted stands last: Home lists the recent ones from the end."""
    folder = str(Path(folder).resolve())
    if folder in settings.known_projects:
        settings.known_projects.remove(folder)
    settings.known_projects.append(folder)


def other_ranges(settings, folder: Path, game: str) -> dict[str, tuple[int, int]]:
    """The GUID ranges of the user's other mods for ``game``: the settings' known projects but ``folder``, and the
    change sets in the workspace when ``folder`` is not the workspace (they hold a range without a ``project.json``).
    Keyed by the folder's name, or by its whole path where two share a name."""
    found: list[tuple[Path, tuple[int, int]]] = []
    here = Path(folder).resolve()
    for known in settings.known_projects:
        path = Path(known)
        if path.resolve() == here or not (path / FILE).is_file():
            continue
        try:
            other = CProject.open(path)
        except ValueError:
            continue
        if other.game == game:
            found.append((path, tuple(other.guid_range)))
    workspace = Path(getattr(settings, "workspace", "") or "")
    if str(workspace) not in ("", ".") and workspace.resolve() != here:
        found += [(path, span) for path, span in _workspace_ranges(workspace, game)]
    names = [project_path.name for project_path, _ in found]
    return {
        (project_path.name if names.count(project_path.name) == 1 else str(project_path)): span
        for project_path, span in found
    }


def _workspace_ranges(workspace: Path, game: str) -> list[tuple[Path, tuple[int, int]]]:
    """The ranges of the asset editor's change sets (``asset-edits/*.json``) of ``game`` in a workspace."""
    out = []
    for file in sorted((workspace / ASSET_EDITS).glob("*.json")):
        doc = carry.open("changeset", file)
        if file.stem == game:
            data = doc.require()  # this game's change set that does not read raises: its range is unknown
        elif doc.is_trusted:
            data = doc.data
        else:
            continue  # another game's: not the range in question
        if data.get("game") == game:
            try:
                first_guid, last_guid = data["guid_range"]
                out.append((file, (int(first_guid), int(last_guid))))
            except (ValueError, KeyError, TypeError):  # a change set of the game without a range of its own
                continue
    return out


def _slug(text: str) -> str:
    return re.sub(r"-{2,}", "-", re.sub(r"[^a-z0-9-]", "-", text.lower())).strip("-")


@dataclass(frozen=True)
class SPart:
    """One app's share of the mod. ``has_work(project)`` says whether the app holds anything for the project's game;
    ``render(project, settings, log)`` returns the mod's files by path (the ``modinfo.json`` is the project's): the
    bytes, or a ``CFileRef`` for a file to take from where it is (a large mod is never held in memory)."""

    key: str
    title: str
    has_work: Callable[[CProject], bool]
    render: Callable[[CProject, object, Callable[[str], None]], dict[str, bytes | CFileRef]]
    handover: object | None = (
        None  # a ``suite.project.handovers.SHandover``: how the app takes an imported mod's carried files
    )
    deliveries: Mapping[str, SDelivery] = field(default_factory=dict)  # how the games that load archives take the work


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass
class SOpened:
    """What an app's window knows of one project's files of one game across its saves (``SEditsFolder.replace``):
    ``before``: game path -> the project's bytes before the session's first write (None: it had none); ``written``:
    game path -> the digest of what the session last wrote; ``notes``: sentences for the status line."""

    before: dict[str, bytes | None] = field(default_factory=dict)
    written: dict[str, str] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    def take_notes(self) -> str:
        """The notes as one text for the status line, and forgotten."""
        text, self.notes = " ".join(self.notes), []
        return text


@dataclass(frozen=True)
class SEditsFolder:
    """The folder an app keeps its work in, ``<project>/<edits>/<game>/<game path>``: the files' listing, the atomic
    save and the ``SPart`` every app of the Toolbox needs the same way."""

    edits: str
    games: tuple[str, ...] = ALL_GAMES

    def folder(self, project: CProject, game: str | None = None) -> Path:
        return project.folder / self.edits / (game or project.game)

    def saved_files(self, project: CProject, game: str | None = None) -> dict[str, Path]:
        """Game path -> the project's copy, for every file the app holds for a game (a half-written ``.part`` file
        is not one)."""
        root = self.folder(project, game)
        if not root.is_dir():
            return {}
        found = (path for path in sorted(root.rglob("*")) if path.is_file() and path.suffix != PART_SUFFIX)
        return {path.relative_to(root).as_posix(): path for path in found}

    def _target(self, root: Path, path: str) -> Path:
        parts = path.replace("\\", "/").strip("/").split("/")
        if not parts[0] or any(segment in ("", ".", "..") or ":" in segment for segment in parts):
            raise ValueError(tr("common.not_path_inside_games_folder", path=repr(path)))
        return root.joinpath(*parts)

    def save_files(self, project: CProject, game: str, files: dict[str, bytes]) -> list[Path]:
        """Keep files (game path -> bytes) in the project, each whole or not at all; a path that leaves the game's
        folder (``..``, a drive) is refused before anything is written."""
        root = self.folder(project, game)
        targets = [self._target(root, path) for path in files]
        for dest, data in zip(targets, files.values(), strict=True):
            write_atomic(dest, data)
        return targets

    def replace(
        self, project: CProject, game: str, files: dict[str, bytes], earlier: set[str], opened: SOpened
    ) -> list[Path]:
        """``save_files``, then take out what an ``earlier`` save of this session made and ``files`` lacks, but never a
        file the project held before the session: its copy from then is written back. A file that changed since this
        session wrote it (an outside edit) is left as it is and noted in ``opened.notes``. ``opened`` is the window's
        record for one project and game, kept across saves and filled here, before a path is first written."""
        root = self.folder(project, game)
        for path in set(files) | set(earlier):
            target = self._target(root, path)
            if path not in opened.before:
                opened.before[path] = target.read_bytes() if target.is_file() else None
        saved = self.save_files(project, game, files)
        opened.written.update({path: _digest(data) for path, data in files.items()})
        for path in sorted(set(earlier) - set(files)):
            target = self._target(root, path)
            mark = opened.written.pop(path, None)
            if mark is not None and target.is_file() and _digest(target.read_bytes()) != mark:
                opened.notes.append(tr("common.outside_edit_kept", path=path))
            elif (before := opened.before.get(path)) is not None:
                write_atomic(target, before)
            else:
                target.unlink(missing_ok=True)
        return saved

    def save_announced(
        self, project: CProject, game: str, files: dict[str, bytes], remove: Sequence[str] = ()
    ) -> linkannounce.SNotice:
        """``save_files``, then take ``remove`` (the game paths an earlier save wrote in another form) out of the
        project; the notice says what the running game needs to show the files (``linkannounce``)."""
        self.save_files(project, game, files)
        root = self.folder(project, game)
        for path in remove:
            if path not in files:
                (root / path).unlink(missing_ok=True)
        return linkannounce.announce_files(project.mod_id, sorted(files), game=game)

    def has_work(self, project: CProject) -> bool:
        return project.game in self.games and bool(self.saved_files(project))

    def part(self, key: str, title: str, label: str) -> SPart:
        """The app's ``SPart``: every saved file goes into the mod as it is (``label`` heads the log line)."""

        def render(project: CProject, _settings, log: Callable[[str], None]) -> dict[str, bytes | CFileRef]:
            files = {
                path: CFileRef(saved_path) for path, saved_path in self.saved_files(project).items()
            }  # taken from where they are
            log(f"{label}: {len(files)} files")
            return files

        return SPart(key, title, self.has_work, render)


@dataclass(frozen=True)
class SDelivery:
    """How an older game takes the project: ``package(files, project, settings, log)`` turns the parts' merged files
    (game path -> bytes) into the archives to write (path in the install -> bytes), ``install(project, settings,
    log)`` puts the built archives into the game (its own files kept first) and returns a line to show. ``lazy``: the
    files reach ``package`` as the parts gave them (bytes or ``CFileRef``), not read."""

    package: Callable[[dict[str, bytes], CProject, object, Callable[[str], None]], dict[str, bytes]]
    install: Callable[[CProject, object, Callable[[str], None]], str]
    lazy: bool = False


@dataclass
class SBuildResult:
    folder: Path
    parts: list[str] = field(default_factory=list)  # the parts that gave files
    files: int = 0
    problems: list[str] = field(default_factory=list)  # the mod check's sentences and the lint's findings

    def lines(self) -> list[str]:
        head = tr(
            "common.files_parts_folder",
            files=self.files,
            parts=", ".join(self.parts) or tr("common.no_part"),
            folder=self.folder,
        )
        return [head, *(f"  {problem}" for problem in self.problems)]


class CClash(ValueError):
    """Two parts write one path in ways that cannot be merged."""


def merge_files(outputs: list[tuple[str, dict[str, bytes | CFileRef]]]) -> dict[str, bytes | CFileRef]:
    """The parts' files as one mod: a ModOps file two parts write becomes one, the operations in the parts' order;
    any other path two parts write must have the same content (files named by ``CFileRef`` are read only here)."""
    merged: dict[str, tuple[str, bytes | CFileRef]] = {}
    clashes = []
    for part, files in outputs:
        for path, data in files.items():
            key = path.replace("\\", "/").lower()
            if key not in merged:
                merged[key] = (path, data)
                continue
            first, old = merged[key]
            if buildout.same(old, data):
                continue
            joined = _join_modops(buildout.read(old), buildout.read(data), part)
            if joined is None:
                clashes.append(tr("common.written_two_parts_not_both", path=path))
            else:
                merged[key] = (first, joined)
    if clashes:
        raise CClash("; ".join(clashes))
    return dict(merged.values())


def _join_modops(first: bytes, second: bytes, part: str) -> bytes | None:
    first_match, second_match = (
        _MODOPS.match(first.decode("utf-8", "replace")),
        _MODOPS.match(second.decode("utf-8", "replace")),
    )
    if not (first_match and second_match):
        return None
    body = f"{first_match.group(1).rstrip()}\n<!-- {part} -->\n{second_match.group(1).strip()}\n"
    return f'<?xml version="1.0" encoding="utf-8"?>\n<ModOps>{body}</ModOps>\n'.encode()


def build(
    project: CProject,
    parts: list[SPart],
    settings,
    log: Callable[[str], None] = print,
    deliveries: dict[str, SDelivery] | None = None,
    notes: list[str] | None = None,
) -> SBuildResult:
    """Every part with work into ``project.build_dir`` (made to hold exactly the build: ``buildout.sync``), the
    ``modinfo`` and the checks; for an older game the archives its ``SDelivery`` makes of the parts' files. ``notes``
    (parts left out, from ``buildparts.build_parts``) come first among the result's problems."""
    project.validate()
    delivery = None
    if project.game in ARCHIVE_GAMES:
        delivery = (deliveries or {}).get(project.game)
        if delivery is None:
            raise ValueError(tr("common.building_not_available_edition", game=project.game))
    out = project.build_dir
    if out.name != project.mod_id or project.folder not in out.parents:
        raise ValueError(tr("common.refusing_rebuild_not_projects_own", folder=out))
    outputs = []
    for part in parts:
        if not part.has_work(project):
            continue
        log(f"{english(part.title)}: writing")
        files = part.render(project, settings, log)
        for name in MODINFO_NAMES:  # the project's modinfo is the mod's (below), never a part's
            files.pop(name, None)
        if files:
            outputs.append((english(part.title), files))
    merged = merge_files(outputs)
    if delivery is not None:
        files = merged if delivery.lazy else {path: buildout.read(content) for path, content in merged.items()}
        merged = delivery.package(files, project, settings, log)
    else:
        name, data = _modinfo_file(project, [title for title, _ in outputs])
        merged[name] = data
    counts = buildout.sync(out, merged, lambda text: text and log(text))
    if delivery is not None:  # archives in the install's layout; no mod folder to describe or lint
        return SBuildResult(out, [title for title, _ in outputs], len(merged), list(notes or []))
    log(", ".join(f"{count} {kind}" for kind, count in sorted(counts.items())))
    mods_folder = mods_folder_of(project.game, settings)
    problems = [*(notes or []), *projectdeps.copy_bundle(project.folder, project.bundle, out)]
    problems += projectdeps.bundle_problems(project.mod_id, out, mods_folder, project.game)
    lint = modlint.lint_mod(out, folders=[mods_folder] if mods_folder else None)
    problems += modcheck.check(out) + [finding.line() for finding in lint.findings]
    return SBuildResult(out, [title for title, _ in outputs], len(merged) - 1, problems)


def _modinfo_file(project: CProject, parts: list[str]) -> tuple[str, bytes]:
    """The mod's ``modinfo``: an imported mod's own (``importmeta.kept_modinfo``), else one made from the project."""
    kept = importmeta.kept_modinfo(project)
    if kept is not None:
        return kept
    description = project.description or f"Made with {', '.join(parts) or 'the Toolbox'}."
    dependencies, load_after = projectdeps.modinfo_fields(project.dependencies)
    modinfo_json = modinfo(project.mod_id, project.category, project.name or project.mod_id, description,
                   version=project.version, dependencies=dependencies, load_after=load_after)  # fmt: skip
    return "modinfo.json", modinfo_json.encode("utf-8")


def install_built(
    project: CProject, settings, deliveries: dict[str, SDelivery] | None, log: Callable[[str], None] = print
) -> str:
    """Put the built project into its game: the mod folder into the mods folder of the settings, or the archives."""
    if project.game in ARCHIVE_GAMES:
        delivery = (deliveries or {}).get(project.game)
        if delivery is None:
            raise ValueError(tr("common.installing_not_available_edition", game=project.game))
        return delivery.install(project, settings, log)
    return str(install(project, Path(getattr(settings, MODS_GAME[project.game], "")), log))


def mods_folder_of(game: str, settings) -> Path | None:
    """The mods folder of ``game`` that exists: the setting's, or the Documents folder's standard place when it is
    empty (as the mod manager does); None when there is none, so a check says it could not look."""
    given = str(getattr(settings, MODS_GAME.get(game, ""), "") or "").strip()
    if not given and game not in gametree.DOCUMENTS:
        return None  # no setting and no standard place: the caller asks the person
    folder = Path(given) if given else gametree.user_dir(game) / "mods"
    return folder if folder.is_dir() else None


def install(project: CProject, mods: Path, log: Callable[[str], None] = print, trash: Trash = recycle) -> Path:
    """Copy the built mod into the mods folder ``mods`` (an older copy of it replaced); returns where it went. The
    folder it would replace must hold this project's mod (or nothing), the copy is made beside it first and swapped in,
    and the old one goes to the recycle bin (``modloader.modswap``)."""
    source = project.build_dir
    if not any((source / name).is_file() for name in MODINFO_NAMES):
        raise RuntimeError(tr("common.nothing_built_yet_build_project"))
    mods = Path(mods)
    if not str(mods).strip() or not mods.is_absolute():
        raise RuntimeError(tr("common.set_games_mods_folder_absolute"))
    check_folder_name(project.mod_id)
    target = mods / project.mod_id
    if os.path.lexists(target):
        old, _ = read_mod(target, GAME_NUMBER.get(project.game))
        if old is None or old.m_mod_id != project.mod_id:
            raise CInstallError(
                tr(
                    "common.folder_mods_holds_another_mod",
                    folder=target.name,
                    mod=old.m_mod_id if old else tr("common.no_mod"),
                )
            )
    before = linkannounce.snapshot(target)
    for note in place_folder(source, target, trash):
        log(note)
    log(
        tr(
            "common.installed_asset_values_follow_reload",
            folder=target,
        )
    )
    log(linkannounce.announce_install(project.mod_id, target, before, game=project.game).text)
    return target

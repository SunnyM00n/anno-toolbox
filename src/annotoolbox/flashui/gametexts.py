"""What a UI movie takes from the game, read on demand: the text ids its instances name, the data fields its screens
read, and the texts of those ids in a language (no Qt).

``read_lines(movie)`` finds the text ids, ``read_screens(release)`` the screens' data fields (from the menu
controller's movie). ``CGameTexts`` is an install's store: ``load(path, language)`` gives an ``SMovieTexts`` with
only that movie's entries read, ``users(key)`` the movies that name a text; what a movie names is kept for the
installed build. ``filled`` and ``stage_lines`` make what the stage shows.
docs/apps/flash-ui-editor.md, "Game texts and game data".
"""

from __future__ import annotations

import re
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from ..formats import feuabcread, feuedit, feuread, feuscreens
from ..gamedata.texts import texttokens
from ..infra import buildcache
from ..othergames import texts2205, ui2205
from ..othergames.installs import GAMES
from .textpick import SStageLine, SStageLines

GAME = "anno2205"
FOLDER = "flash-texts"  # what is kept of an installed build, in the Toolbox's folder for it
RELEASE = ui2205.UI + "ui_release.feu"  # the menu controller's movie: every screen class and the screen table
LINE, DEFAULT_LINE, TOOLTIP = "text", "default", "tooltip"
PARAMETERS = {"localizationId": LINE, "defaultLocalizationID": DEFAULT_LINE, "tooltipGUID": TOOLTIP}
DATA, SCREEN, FIXED = "data", "screen", "fixed"  # how a field gets its value: see ``SDataField.kind``
INSERT = "GUIDNAME"  # the tag that inserts another entry's text
FORMAT = 1
BASE_DEPTH = 16  # a screen's class chain is followed this far up
INSERT_DEPTH = 3  # an inserted text's own insertions are followed this deep
KEEP_EVERY = 16  # the kept index is written after this many movies while all are looked through
_BREAK = re.compile(r"<br\s*/?>", re.I)
_MARKUP = re.compile(r"</?[A-Za-z][^<>]*>")


@dataclass(frozen=True)
class SLineUse:
    """A text id a movie names: by which parameter (``kind``) of which instance of which class's timeline."""

    key: str
    kind: str  # LINE, DEFAULT_LINE or TOOLTIP
    owner: str  # the class whose timeline places the instance
    instance: str
    sprite: int  # the character id of that timeline (0: the stage)


@dataclass(frozen=True)
class SDataField:
    """A field a screen reads. ``kind``: DATA (the generated frame converts it from the game's data), SCREEN (the
    screen's own code reads it off the data: the files give no type) or FIXED (the frame sets it once, the game
    sends none)."""

    name: str
    kind: str
    type_name: str = ""
    default: str = ""  # as the code writes it (``false``, ``'100115'``); empty where the frame sets none
    owner: str = ""

    @property
    def default_id(self) -> str:
        """The default as a text id where it is a positive number, else empty."""
        plain = self.default.strip("'\"")
        return str(int(plain)) if plain.isdigit() and int(plain) else ""


@dataclass(frozen=True)
class SMovieNeeds:
    """The text ids a movie names, in the order its code sets them."""

    lines: tuple[SLineUse, ...] = ()

    def keys(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(use.key for use in self.lines))

    def instances(self) -> dict[tuple[int, str], str]:
        """(timeline, instance name) -> the id of the text the instance shows."""
        return {(use.sprite, use.instance): use.key for use in self.lines if use.kind == LINE}


@dataclass(frozen=True)
class SScreens:
    """The menu controller's screen table and what each screen class reads."""

    files: dict[str, tuple[str, ...]] = field(default_factory=dict)  # movie file name -> its screen classes
    fields: dict[str, tuple[SDataField, ...]] = field(default_factory=dict)  # class -> its own fields
    supers: dict[str, str] = field(default_factory=dict)

    def fields_of(self, path: str) -> tuple[SDataField, ...]:
        """The fields the screens of the movie ``path`` read, each class's base classes after it."""
        found: dict[str, SDataField] = {}
        for name in self.files.get(path.rsplit("/", 1)[-1].lower(), ()):
            depth = 0
            while name in self.fields and depth < BASE_DEPTH:
                for one in self.fields[name]:
                    found.setdefault(one.name, one)
                name, depth = self.supers.get(name, ""), depth + 1
        return tuple(found.values())


@dataclass(frozen=True)
class SMovieTexts:
    """What one movie takes from the game, in one language."""

    path: str
    language: str
    needs: SMovieNeeds = SMovieNeeds()
    fields: tuple[SDataField, ...] = ()
    texts: dict[str, str] = field(default_factory=dict)  # text id -> the game's text
    source: dict[str, str] = field(default_factory=dict)  # the same ids in English, where ``language`` is another
    missing: tuple[str, ...] = ()  # ids the movie names that the language's file has no entry for


def _reports(movie: feuread.SMovie) -> dict[str, feuscreens.SClassReport]:
    """Every class of the movie's code blocks; a block that does not read is left out."""
    found: dict[str, feuscreens.SClassReport] = {}
    for tag in feuedit.abc_tags(movie):
        try:
            found |= feuscreens.analyse(feuabcread.read(feuread.read_abc(tag).abc))
        except feuread.CFeuError:
            continue
    return found


def _symbols(movie: feuread.SMovie) -> dict[str, int]:
    """Class name (as ``SymbolClass`` writes it) -> the character id of its timeline."""
    found: dict[str, int] = {}
    for tag in movie.tags:
        if tag.code in (feuread.SYMBOL_CLASS, feuread.EXPORT_ASSETS):
            found |= {name: cid for cid, name in feuread.read_symbols(tag)}
    return found


def read_lines(movie: feuread.SMovie) -> SMovieNeeds:
    """The text ids the instances of the movie's own timelines name (the classes ``SymbolClass`` binds to a
    sprite; the library classes without one place nothing in this movie)."""
    symbols, found = _symbols(movie), []
    for name, report in _reports(movie).items():
        sprite = symbols.get(name.replace("::", "."))
        if sprite is None:
            continue
        for parameters in report.parameters:
            for parameter, value in parameters.values:
                plain = value.strip("'\"")
                if parameter in PARAMETERS and plain.isdigit() and int(plain):
                    found.append(SLineUse(str(int(plain)), PARAMETERS[parameter], name, parameters.instance, sprite))
    return SMovieNeeds(tuple(dict.fromkeys(found)))


def _fields(name: str, report: feuscreens.SClassReport) -> tuple[SDataField, ...]:
    defaults = dict(report.defaults)
    found = {one.name: SDataField(one.name, DATA, one.type_name, defaults.pop(one.setter, ""), name)
             for one in report.data_fields}  # fmt: skip
    for read in report.data_reads:
        found.setdefault(read, SDataField(read, SCREEN, owner=name))
    for setter, value in defaults.items():
        found.setdefault(setter.removeprefix("Set_"), SDataField(setter.removeprefix("Set_"), FIXED, "", value, name))
    return tuple(found.values())


def read_screens(release: feuread.SMovie, controller: str = feuscreens.MENU_CONTROLLER) -> SScreens:
    """The screen table and the screens' fields of the menu controller's movie; a movie without a controller gives
    its classes' fields and an empty table."""
    files: dict[str, list[str]] = {}
    for tag in feuedit.abc_tags(release):
        try:
            rows = feuscreens.registry(feuabcread.read(feuread.read_abc(tag).abc), controller)
        except feuread.CFeuError:
            continue
        for row in rows:
            for file in row.files:
                files.setdefault(file.lower(), []).extend(row.classes)
    reports = _reports(release)
    fields = {name: found for name, report in reports.items() if (found := _fields(name, report))}
    return SScreens({file: tuple(dict.fromkeys(names)) for file, names in files.items()}, fields,
                    {name: report.super_name for name, report in reports.items()})  # fmt: skip


def plain(text: str) -> str:
    """A game text without its markup, as the preview draws it: a ``<br />`` breaks the line, other tags go."""
    return _MARKUP.sub("", _BREAK.sub("\n", text))


def filled(text: str, lookup: Callable[[str], str | None], depth: int = 0) -> str:
    """``text`` with its placeholders filled as far as the files go: ``[GUIDNAME <id>]`` by the text of that id
    (``lookup``), every other one by a sample (``texttokens.sample``); then without its markup."""

    def resolve(token: texttokens.SToken) -> str | None:
        if token.name != INSERT or not token.argument.isdigit() or depth >= INSERT_DEPTH:
            return None
        found = lookup(token.argument)
        return filled(found, lookup, depth + 1) if found is not None else None

    return plain(texttokens.fill(text, resolve))


def stage_lines(texts: SMovieTexts, shown: Callable[[str], str | None], is_raw: bool = False) -> SStageLines:
    """What the stage draws in the text fields of the instances that name a text: ``shown(id)`` is the text now
    (the project's line, else the game's; None: the field keeps its own). ``is_raw``: as written, with its
    placeholders marked, instead of filled."""
    found = {}
    for place, key in texts.needs.instances().items():
        text = shown(key)
        if text is None:
            continue
        found[place] = SStageLine(key, text, texttokens.spans(text)) if is_raw else SStageLine(key, filled(text, shown))
    return SStageLines(found)


def store_for(ui_files: ui2205.CUiFiles, folder: Path) -> CGameTexts:
    """The texts of the install in ``folder``, kept in the Toolbox's folder for its installed build (nothing on disk
    where the build is not known)."""
    place = GAMES[GAME].place(folder)
    cache = place.build_folder / FOLDER if place is not None else None
    return CGameTexts(ui_files, cache, place.build if place is not None else "")


def is_changed(project, path: str) -> bool:
    """Whether the project replaces or edits the movie ``path``: it is then read as the editor has it, and what it
    names is not kept."""
    return path in project.m_files or bool(project.m_edits.get(path))


def instance_of(doc, node) -> tuple[int, str] | None:
    """(timeline, instance name) of a placement's tree row, None for another row or a placement without a name."""
    if node is None or doc is None or node.kind != "place":
        return None
    owner, index = node.key
    tags = doc.m_movie.tags if owner == 0 else doc.m_defs[owner].children
    name = feuread.read_placement(tags[index]).name
    return (owner, name) if name else None


@dataclass
class CGameTexts:
    """An install's game texts and screens for the editor, read on demand and kept for the installed build
    (``m_cache``: its folder, None keeps nothing on disk). ``m_analysed`` counts the movies whose code was read."""

    m_ui: ui2205.CUiFiles
    m_cache: Path | None = None
    m_stamp: str = ""
    m_analysed: int = 0
    m_controller: str = feuscreens.MENU_CONTROLLER  # the class that holds the screen table
    _m_needs: dict[str, SMovieNeeds] = field(default_factory=dict)
    _m_screens: SScreens | None = None
    _m_lock: threading.RLock = field(default_factory=threading.RLock)

    def __post_init__(self) -> None:
        self.m_table = texts2205.CTextTable2205(self.m_ui, self.m_cache, self.m_stamp)
        self._read_kept()

    # the kept index
    @property
    def _kept_path(self) -> Path | None:
        return self.m_cache / "movie-texts.json" if self.m_cache is not None else None

    def _read_kept(self) -> None:
        if self._kept_path is None:
            return
        data = buildcache.read_kept(self._kept_path, {"format": FORMAT, "stamp": self.m_stamp})
        movies, screens = (data or {}).get("movies"), (data or {}).get("screens")
        try:
            if isinstance(movies, dict):
                self._m_needs = {str(path): SMovieNeeds(tuple(SLineUse(*use) for use in uses))
                                 for path, uses in movies.items()}  # fmt: skip
            if isinstance(screens, dict):
                self._m_screens = SScreens(
                    {file: tuple(names) for file, names in screens["files"].items()},
                    {name: tuple(SDataField(*one) for one in found) for name, found in screens["fields"].items()},
                    dict(screens["supers"]),
                )
        except (TypeError, KeyError, AttributeError):  # an index of another shape: read the movies again
            self._m_needs, self._m_screens = {}, None

    def _keep(self) -> None:
        if self._kept_path is None:
            return
        screens = self._m_screens
        data = {
            "format": FORMAT, "stamp": self.m_stamp,
            "movies": {path: [[use.key, use.kind, use.owner, use.instance, use.sprite] for use in needs.lines]
                       for path, needs in self._m_needs.items()},
            "screens": None if screens is None else {
                "files": {file: list(names) for file, names in screens.files.items()},
                "fields": {name: [[one.name, one.kind, one.type_name, one.default, one.owner] for one in found]
                           for name, found in screens.fields.items()},
                "supers": screens.supers,
            },
        }  # fmt: skip
        buildcache.write_kept(self._kept_path, data)

    # what a movie names
    def needs(self, path: str, movie: feuread.SMovie | None = None, should_keep: bool = True) -> SMovieNeeds:
        """The text ids the movie ``path`` names: kept ones as they are, else read from its code (``movie``: the
        movie as the editor has it, which is read and not kept: an edit file may have replaced the game's)."""
        with self._m_lock:
            if movie is None and path in self._m_needs:
                return self._m_needs[path]
        found = read_lines(movie if movie is not None else self.m_ui.movie(path))
        with self._m_lock:
            self.m_analysed += 1
            if movie is None:
                self._m_needs[path] = found
                if should_keep:
                    self._keep()
        return found

    def screens(self) -> SScreens:
        """The screen table and the screens' fields (kept); empty for an install without the controller's movie."""
        with self._m_lock:
            if self._m_screens is None:
                data = self.m_ui.read(RELEASE)
                try:
                    self._m_screens = read_screens(feuread.read(data), self.m_controller) if data else SScreens()
                except (feuread.CFeuError, ValueError):
                    self._m_screens = SScreens()
                self.m_analysed += bool(data)
                self._keep()
            return self._m_screens

    def load(self, path: str, language: str, movie: feuread.SMovie | None = None) -> SMovieTexts:
        """Everything the movie ``path`` takes from the game, in ``language``: only its entries are read.
        ``texts2205.CTexts2205Error`` where the language's file cannot be read; ``CFeuError`` for a movie that
        cannot."""
        needs, fields = self.needs(path, movie), self.screens().fields_of(path)
        wanted = [*needs.keys(), *(one.default_id for one in fields if one.default_id)]
        texts = self._with_inserted(language, wanted)
        source = self._with_inserted(texts2205.SOURCE, wanted) if language != texts2205.SOURCE else {}
        return SMovieTexts(path, language, needs, fields, texts, source,
                           tuple(key for key in needs.keys() if key not in texts))  # fmt: skip

    def _with_inserted(self, language: str, ids) -> dict[str, str]:
        """The texts of ``ids`` and of the ids they insert, to ``INSERT_DEPTH``."""
        found: dict[str, str] = {}
        wanted = list(dict.fromkeys(ids))
        for _level in range(INSERT_DEPTH + 1):
            if not wanted:
                break
            new = self.m_table.texts(language, wanted)
            found |= new
            wanted = [
                token.argument
                for text in new.values()
                for token in texttokens.tokens(text)
                if token.name == INSERT and token.argument.isdigit() and token.argument not in found
            ]
        return found

    # who else names a text
    def is_indexed(self) -> bool:
        """Whether every movie of the install has been looked through (``users`` is then complete)."""
        with self._m_lock:
            return all(path in self._m_needs for path in self.m_ui.movies())

    def index_users(self, say: Callable[[int, int], None] | None = None) -> int:
        """Look through every movie not looked through yet (the slow step: off the window's thread); ``say(done,
        all)`` after each. A movie that does not read names nothing. The number read now."""
        paths = [path for path in self.m_ui.movies() if path not in self._m_needs]
        for number, path in enumerate(paths, 1):
            try:
                self.needs(path, should_keep=number % KEEP_EVERY == 0)
            except (feuread.CFeuError, ValueError, OSError):
                with self._m_lock:
                    self._m_needs[path] = SMovieNeeds()
            if say is not None:
                say(number, len(paths))
        if paths:
            with self._m_lock:
                self._keep()
        return len(paths)

    def users(self, key: str) -> list[str] | None:
        """The movies that name the text ``key``, sorted; None while not every movie has been looked through."""
        if not self.is_indexed():
            return None
        with self._m_lock:
            return sorted(path for path, needs in self._m_needs.items() if key in needs.keys())

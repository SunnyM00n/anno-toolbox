"""The screens of 2205's movies as words, the input of ``SSystem.movies`` (docs/system-patterns-2205.md, "The screens of each system").

``read_screens(ui)`` takes the menu controller's screen table of ``ui_release.feu`` (movie file -> screen classes) and, per
movie, lists the screen classes' own names and the data fields their code asks the game for (``feuscreens``). A system's
``movies`` are regular expressions that must match a whole word; ``movies_of`` names the movies one of them matches.
Movies the controller does not register (libraries, the release movie) have no screens and so no system.
"""

from __future__ import annotations

import re

from ....formats import feuabcread, feuedit, feuread, feuscreens
from .. import patterndata

RELEASE = "data/ui/ui_release.feu"
READ_ERRORS = (OSError, KeyError, ValueError, IndexError)


def _tables(movie: feuread.SMovie, controller: str) -> list[feuscreens.SRegistryEntry]:
    rows: list[feuscreens.SRegistryEntry] = []
    for tag in feuedit.abc_tags(movie):
        try:
            rows += feuscreens.registry(feuabcread.read(feuread.read_abc(tag).abc), controller)
        except feuread.CFeuError:
            continue  # the movie's other code blocks have no controller
    return rows


def screen_table(ui, controller: str = feuscreens.MENU_CONTROLLER) -> dict[str, list[str]]:
    """Movie file name (lower case) -> the screen classes of the menu controller's table, as the code names them."""
    try:
        release = ui.movie(RELEASE)
    except (feuread.CFeuError, *READ_ERRORS) as error:
        raise patterndata.CPatternError(f"{RELEASE} is not readable: {error}") from error
    table: dict[str, list[str]] = {}
    for row in _tables(release, controller):
        for file in row.files:
            table.setdefault(file.lower(), []).extend(row.classes)
    return table


def _fields(report: feuscreens.SClassReport) -> set[str]:
    return {one.name for one in report.data_fields} | set(report.data_reads)


def _words(movie: feuread.SMovie, classes: list[str]) -> frozenset[str]:
    """The local names of the screen classes and the data fields of the screens that the movie's code holds."""
    wanted = set(classes)
    words = {name.rsplit("::", 1)[-1] for name in wanted}
    for tag in feuedit.abc_tags(movie):
        try:
            reports = feuscreens.analyse(feuabcread.read(feuread.read_abc(tag).abc))
        except feuread.CFeuError:
            continue
        for name, report in reports.items():
            if name in wanted:
                words |= _fields(report)
    return frozenset(words)


def read_screens(ui, on_error=None, controller: str = feuscreens.MENU_CONTROLLER) -> dict[str, frozenset[str]]:
    """Movie stem -> the words of its screens, for every movie of ``ui`` (``movies()``, ``movie(path)``) the controller
    lists; a movie that does not read goes to ``on_error(path, error)`` and is left out."""
    table = screen_table(ui, controller)
    out: dict[str, frozenset[str]] = {}
    for path in ui.movies():
        name = path.rsplit("/", 1)[-1]
        classes = table.get(name.lower())
        if not classes:
            continue
        try:
            out[name.rsplit(".", 1)[0]] = _words(ui.movie(path), classes)
        except (feuread.CFeuError, *READ_ERRORS) as error:
            if on_error is not None:
                on_error(path, error)
    return out


def movies_of(patterns: tuple[str, ...], screens: dict[str, frozenset[str]]) -> list[str]:
    """The movies (sorted) with a word that one of ``patterns`` matches whole; a pattern that is no regular expression
    raises ``CPatternError``."""
    try:
        found = [re.compile(pattern) for pattern in patterns]
    except re.error as error:
        raise patterndata.CPatternError(f"movie pattern is not a regular expression: {error}") from error
    return sorted(
        movie for movie, words in screens.items() if any(rule.fullmatch(word) for rule in found for word in words)
    )

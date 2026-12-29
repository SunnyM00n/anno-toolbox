"""Synthetic Flash movies for the 2205 system sheet's movie tests: a release movie whose menu controller names one movie
file, that movie's code and a library movie the controller does not name (``FakeUi`` stands in for ``CUiFiles``)."""

from __future__ import annotations

import struct

from tests.flashui.abcfakes import abc_file
from tests.flashui.flashuifakes import timeline_movie

from annotoolbox.formats import feuread, feuwrite
from annotoolbox.formats.feuread import STag

UI = "data/ui/"


def code_movie(abc: bytes) -> feuread.SMovie:
    """A movie that holds one code block."""
    return timeline_movie(STag(feuread.DO_ABC, struct.pack("<I", 1) + b"\0" + abc), STag(feuread.SHOW_FRAME, b""))


class FakeUi:
    """The calls the movie sheet makes of ``CUiFiles``: ``movies()`` and ``movie(path)``; a value that is an exception
    is raised when its movie is read."""

    def __init__(self, movies: dict[str, feuread.SMovie | Exception]) -> None:
        self.m_movies = {f"{UI}{name}.feu": one for name, one in movies.items()}

    def movies(self) -> list[str]:
        return sorted(self.m_movies)

    def movie(self, path: str) -> feuread.SMovie:
        found = self.m_movies[path]
        if isinstance(found, Exception):
            raise found
        return found


def screens_ui_files() -> dict[str, bytes]:
    """The release movie of ``screens_ui`` as an install's file, for a tree."""
    return {f"{UI}ui_release.feu": feuwrite.write(code_movie(abc_file(has_lines=True)))}


def screens_ui(**more: feuread.SMovie | Exception) -> FakeUi:
    """The release movie (its controller names ``screen.feu`` and the class ``Screen``), the screen's movie and a
    library movie; ``more`` adds or replaces movies by name."""
    movies = {
        "ui_release": code_movie(abc_file(has_lines=True)),
        "screen": code_movie(abc_file(has_lines=True)),
        "library": code_movie(abc_file()),
    }
    movies.update(more)
    return FakeUi(movies)

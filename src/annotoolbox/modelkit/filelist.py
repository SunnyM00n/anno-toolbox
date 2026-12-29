"""The file lists of the viewers without a window: which suffixes each kind of file holds, a game's folder index and
the search over its paths.

``folder_index(paths)`` is what the file browser shows, ``matches(paths, text, suffixes)`` its search and ``KINDS`` the
kinds it filters by.
"""

from __future__ import annotations

from ..exporting.kinds import suffixes as kind_suffixes

KINDS = {
    "All files": (),
    "Models": kind_suffixes("model"),
    "Textures": kind_suffixes("texture", "picture"),
    "Effects": kind_suffixes("effect"),
    "Sounds": (
        *kind_suffixes("sound", "bank"),
        ".sp",
        ".snd",
    ),  # and the older games' speech envelopes and timelines
    "Data": kind_suffixes("data", "island", "text"),
}


def folder_index(paths: list[str]) -> dict[str, tuple[set[str], list[str]]]:
    """Folder (``a/b/``, "" for the top) -> (its subfolders' names, its files' names), from sorted paths."""
    index: dict[str, tuple[set[str], list[str]]] = {"": (set(), [])}
    for path in paths:
        parts = path.split("/")
        folder = ""
        for name in parts[:-1]:
            index.setdefault(folder, (set(), []))[0].add(name)
            folder += name + "/"
        index.setdefault(folder, (set(), []))[1].append(parts[-1])
    return index


def matches(paths: list[str], text: str, suffixes: tuple[str, ...]) -> list[str]:
    """The paths holding every word of ``text`` (case blind) and ending in one of ``suffixes`` (any when empty)."""
    words = text.lower().split()
    return [path for path in paths if (not suffixes or path.endswith(suffixes)) and all(word in path for word in words)]

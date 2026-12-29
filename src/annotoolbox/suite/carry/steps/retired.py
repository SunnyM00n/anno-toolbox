"""The step of a key that is no more: a switch whose feature is proven and always on, a value nothing reads. A user's
file may still hold it; ``dropping`` makes the step that takes it out, once, when the file is carried.

``dropping(("view_switches", "own_window"), ("snap_places",))`` is a step for ``formats.KINDS`` (key paths into the
object). A path that is not there, or runs through something that is no object, is left as it is. An object a
drop empties stays (``{}``): it is the file's own place for the next key.
"""

from __future__ import annotations

from collections.abc import Callable

Step = Callable[[dict], None]


def drop(record: dict, path: tuple[str, ...]) -> None:
    """The value at ``path`` out of ``record``, where it is."""
    here = record
    for name in path[:-1]:
        here = here.get(name)
        if not isinstance(here, dict):
            return
    here.pop(path[-1], None)


def dropping(*paths: tuple[str, ...]) -> Step:
    """The step that takes the keys at ``paths`` out of a file."""
    for path in paths:
        if not path or not all(isinstance(name, str) and name for name in path):
            raise ValueError(f"not a key path: {path!r}")

    def step(record: dict) -> None:
        for path in paths:
            drop(record, path)

    return step

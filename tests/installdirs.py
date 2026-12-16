"""``pytest --installs``: the unset ``ANNO*_DIR`` variables filled from the installed games found on the machine.

``fill`` is the entry; ``tests/conftest.py`` calls it before collection, because test files read the variables while
they are imported (CONTRIBUTING "Tests on the installed games").
"""

from __future__ import annotations

from collections.abc import Callable, MutableMapping

from tests.fakes import INSTALL_VARS


def is_install_test(item) -> bool:
    """True for a test with a ``skipif`` whose reason names an install: it runs on a game's files and skips without
    them (``tests/conftest.py`` marks it ``installs``)."""
    return any("install" in str(mark.kwargs.get("reason", "")).lower() for mark in item.iter_markers("skipif"))


def fill(environ: MutableMapping[str, str], detect: Callable[[], dict[str, str]]) -> list[str]:
    """Set each game's unset variable in ``environ`` to the folder ``detect`` found for it (a variable that is set
    wins), and return one line per game for the run's header, saying where its folder came from."""
    found = detect()
    lines = []
    for game, variable in INSTALL_VARS.items():
        if environ.get(variable):
            lines.append(f"{game}: {environ[variable]} (from {variable} in the environment)")
        elif found.get(game):
            environ[variable] = found[game]
            lines.append(f"{game}: {found[game]} (found on this machine, set as {variable})")
        else:
            lines.append(f"{game}: not found, its tests skip ({variable} names a folder)")
    return lines

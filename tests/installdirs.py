"""``pytest --installs``: the unset ``ANNO*_DIR`` variables filled from the installed games found on the machine.

``fill`` is the entry; ``tests/conftest.py`` calls it before collection, because test files read the variables while
they are imported (CONTRIBUTING "Tests on the installed games"). ``is_install_test`` decides which tests carry the
``installs`` marker; ``skip_names_an_install`` is the backstop for a skip the detection missed.
"""

from __future__ import annotations

import functools
import inspect
import re
from collections.abc import Callable, MutableMapping

from tests.fakes import INSTALL_VARS

_VARIABLES = "|".join(re.escape(name) for name in INSTALL_VARS.values())  # only the games' own, not ANNO_GUID_...
# a game's install, not a package ("an optional install", "is not installed") or a tool ("no FXC in the install")
_SKIP_REASON = (
    rf"\b(?:{_VARIABLES})\b|(?<!optional )(?<!in the )(?<!in this )\binstall\b|(?<!not )\binstalled\b|game tree"
)
NEEDS_INSTALL = re.compile(
    rf"pytest\.skip\([^)]*(?:{_SKIP_REASON})|\b(?:{_VARIABLES})\b|\bINSTALL_VARS\b|\binstalled\(", re.I
)
SKIP_NAMES_INSTALL = re.compile(_SKIP_REASON, re.I)


ROOT_CONFTEST = ("tests.conftest", "conftest")  # its autouse fixtures are on every test; a folder's conftest is not


@functools.cache
def _source(function) -> str:
    try:
        return inspect.getsource(function)
    except (AttributeError, OSError, TypeError):
        return ""


@functools.cache
def _needs(function, depth: int = 3) -> bool:
    """The function's source asks for an install, or a helper of the tests it calls does (``depth`` levels)."""
    if NEEDS_INSTALL.search(_source(function)) is not None:
        return True
    code, scope = getattr(function, "__code__", None), getattr(function, "__globals__", {})
    if code is None or depth <= 1:
        return False
    called = (getattr(scope.get(name), "__wrapped__", scope.get(name)) for name in code.co_names)  # a cached helper
    return any(
        inspect.isfunction(helper)
        and getattr(helper, "__module__", "").startswith("tests.")
        and not helper.__name__.startswith("test_")
        and _needs(helper, depth - 1)
        for helper in called
    )


def _fixture_functions(item):
    """The functions of the fixtures the test asks for, except the root conftest's (autouse ones are everywhere)."""
    definitions = getattr(getattr(item, "_fixtureinfo", None), "name2fixturedefs", None) or {}
    for found in definitions.values():
        for definition in found:
            function = getattr(definition, "func", None)
            if function is not None and getattr(function, "__module__", "") not in ROOT_CONFTEST:
                yield function


def is_install_test(item) -> bool:
    """True for a test that runs on a game's files and skips without them (``tests/conftest.py`` marks it
    ``installs``): a ``skipif`` whose reason names an install, a body or a fixture that reads one of the games'
    variables (``INSTALL_VARS``), asks ``installed(game)`` or skips for want of an install."""
    if any("install" in str(mark.kwargs.get("reason", "")).lower() for mark in item.iter_markers("skipif")):
        return True
    function = getattr(item, "function", None)
    return (function is not None and _needs(function)) or any(_needs(f) for f in _fixture_functions(item))


def skip_names_an_install(reason: str) -> bool:
    """Whether a skip's reason says the test waits for an installed game: on a test without the ``installs`` marker
    that is a failure (the marker detection missed it, so ``-m 'not installs'`` would list it as a skip)."""
    return SKIP_NAMES_INSTALL.search(reason) is not None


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

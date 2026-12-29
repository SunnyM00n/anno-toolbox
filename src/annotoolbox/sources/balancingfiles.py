"""2070's balancing files and one way to read them: a missing or broken file is said, never skipped silently.

``read_text_or_empty`` reads any other single 2070 file a reader can do without, the same way.
"""

from __future__ import annotations

import warnings
from collections.abc import Callable, Iterator
from xml.etree.ElementTree import ParseError

from . import toolone

BASE = toolone.PROPERTY_FILE  # the base game's balancing
ADDON = "addondata/config/balancing/addon_01_assets.xml"  # the add-on's, over it
FILES = (BASE, ADDON)
OPTIONAL = "addondata/"  # an install without the add-on has none of these: not worth a warning


def say(warn: Callable[[str], None] | None, message: str) -> None:
    """Report ``message`` through ``warn``, else as a Python warning: never nothing."""
    if warn is not None:
        warn(message)
    else:
        warnings.warn(message, stacklevel=4)


def read_texts(
    tree, files: tuple[str, ...] = FILES, warn: Callable[[str], None] | None = None
) -> Iterator[tuple[str, str]]:
    """(path, text) of each of ``files`` in the install. An add-on file the install lacks is skipped; any other
    file that is missing or unreadable is reported through ``warn`` (default: a Python warning) and skipped."""
    for path in files:
        try:
            yield path, tree.read_text(path)
        except (FileNotFoundError, KeyError):
            if not path.startswith(OPTIONAL):
                say(warn, f"balancing file {path} is not in the install: its values are not read")
        except (OSError, ValueError) as error:
            say(warn, f"balancing file {path} could not be read ({error}): its values are not read")


def read_text_or_empty(tree, path: str, warn: Callable[[str], None] | None = None, left_out: str = "") -> str:
    """The text of one 2070 file, "" where the install lacks it or it does not read; with ``left_out`` (what the
    reader leaves out then) that is said through ``warn``."""
    try:
        return tree.read_text(path)
    except (OSError, KeyError, ValueError):
        if left_out:
            say(warn, f"{path} is not in the install: {left_out}")
        return ""


def read_files(tree, files: dict[str, str], warn: Callable[[str], None] | None, left_out: str) -> dict[str, str]:
    """The text of each file of ``files`` (key -> path), "" for one the install lacks; each such file is said through
    ``warn`` with what ``left_out`` names."""
    return {key: read_text_or_empty(tree, path, warn, left_out) for key, path in files.items()}


def load[T](
    tree, parse: Callable[[str], T], files: tuple[str, ...] = FILES, warn: Callable[[str], None] | None = None
) -> Iterator[tuple[str, T]]:
    """(path, ``parse(text)``) of each readable file; a file ``parse`` rejects is reported and skipped."""
    for path, text in read_texts(tree, files, warn):
        try:
            yield path, parse(text)
        except (ValueError, ParseError) as error:
            say(warn, f"balancing file {path} could not be parsed ({error}): its values are not read")

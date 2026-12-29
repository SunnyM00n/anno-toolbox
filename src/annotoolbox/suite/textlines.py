"""A project's text lines for every app: read the lines a project holds over a game's, write one, and hear of a write.

``lines(project, game)`` and ``write(project, game, language, key, text)`` are answered by whoever provides the links
``links.TEXT_LINES`` and ``links.WRITE_TEXT_LINE`` (the Texts app, which owns the project's text edits); ``listen``
tells an app that a line changed. Without a provider ``available()`` is False: nothing is read or written.
docs/apps/text-editor.md, "Lines other apps write".
"""

from __future__ import annotations

from collections.abc import Callable

from ..infra.i18n import tr
from .link import links

Listener = Callable[[str, str, str], None]  # (game, language, text id): that line of the open project changed

_g_listeners: list[Listener] = []


class CTextLineError(ValueError):
    """The project's text lines could not be read or written (the reason is the message)."""


def available() -> bool:
    """Whether an app answers for the project's text lines."""
    return links.available(links.TEXT_LINES) and links.available(links.WRITE_TEXT_LINE)


def lines(project, game: str) -> dict[str, dict[str, str]]:
    """The lines ``project`` holds over ``game``'s: language -> text id -> text; empty without a provider."""
    try:
        found = links.follow(links.TEXT_LINES, project, game)
    except (OSError, ValueError) as error:
        raise CTextLineError(str(error)) from error
    return found if isinstance(found, dict) else {}


def write(project, game: str, language: str, key: str, text: str | None) -> str | None:
    """Write one line of ``project`` (``text`` None: the project's line goes, the game's own shows again) and tell
    the listeners; the project's text of that line before, None where it had none."""
    if not available():
        raise CTextLineError(tr("common.no_app_for_text_lines"))
    try:
        before = links.follow(links.WRITE_TEXT_LINE, project, game, language, key, text)
    except (OSError, ValueError) as error:
        raise CTextLineError(str(error)) from error
    for listener in list(_g_listeners):
        listener(game, language, key)
    return before if isinstance(before, str) else None


def listen(listener: Listener) -> None:
    """``listener(game, language, key)`` is called after every ``write``."""
    if listener not in _g_listeners:
        _g_listeners.append(listener)


def unlisten(listener: Listener) -> None:
    if listener in _g_listeners:
        _g_listeners.remove(listener)


def reset() -> None:
    """Forget every listener (tests)."""
    _g_listeners.clear()

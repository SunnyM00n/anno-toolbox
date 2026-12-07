"""The main menu's page stack: which dialog shows after a push, a pop or a switch.

Start at ``CPageStack(first)``: ``apply(request, paths)`` takes what a dialog's script asked for
(``eventscripts2070.SPageRequest``) and returns the dialog to show. 2070's front end is one stack of full-screen pages
(``PushMainMenuPage``, ``SwitchMainMenuPage``, ``PopMainMenuPage``, ``ShowPopupPage``; docs/ui/2070/dialogs.md). A Back
button pops to the page below, and a push is the way forward. The page a name stands for (``MainMenu.OPTIONS``) is an
enumeration of the program that no dialog holds, so ``resolve`` matches by the files' names [I] and lists what it
cannot place; a page named by number is never guessed.
"""

from __future__ import annotations

import re

from .eventscripts2070 import SPageRequest

_STEM = re.compile(r"main_menu_(?:\d\d_)?(?P<name>\w+)$")


def stem_of(path: str) -> str:
    return path.replace("\\", "/").rsplit("/", 1)[-1].rsplit(".", 1)[0].lower()


def resolve(page: str, paths: list[str]) -> str | None:
    """The dialog file of a page's name: ``MainMenu.OPTIONS`` is ``main_menu_options``, ``MainMenu.HOME`` is
    ``main_menu_00_home`` (the number prefix is ignored) [I]; None for a number or a name no file answers to."""
    name = page.strip().rsplit(".", 1)[-1].lower()
    if not re.fullmatch(r"[a-z_]+", name):
        return None
    for path in paths:
        found = _STEM.match(stem_of(path))
        if found is not None and found["name"] == name:
            return path
    return None


class CPageStack:
    """The pages shown, the last on top; ``m_unresolved`` lists the names no file was found for."""

    def __init__(self, first: str) -> None:
        self.m_pages = [first]
        self.m_unresolved: list[str] = []

    @property
    def current(self) -> str:
        return self.m_pages[-1]

    def apply(self, request: SPageRequest, paths: list[str]) -> str | None:
        """Do a request; the dialog now on top when it changed, else None. A pop never takes the last page [I]; a
        popup is a push, as the stage shows one dialog [I]."""
        before = self.current
        if request.op == "pop":
            if len(self.m_pages) > 1:
                self.m_pages.pop()
        else:
            path = resolve(request.page, paths)
            if path is None:
                self.m_unresolved.append(request.page)
                return None
            if request.op == "switch":
                self.m_pages[-1] = path
            else:
                self.m_pages.append(path)
        return self.current if self.current != before else None

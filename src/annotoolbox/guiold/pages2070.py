"""The main menu's page stack: which dialog shows after a push, a pop or a switch.

Start at ``CPageStack(first)``: ``apply(request, paths)`` takes what a dialog's script asked for
(``eventscripts2070.SPageRequest``) and returns the dialog to show. 2070's front end is one stack of full-screen pages
(``PushMainMenuPage``, ``SwitchMainMenuPage``, ``PopMainMenuPage``, ``ShowPopupPage``; docs/ui/2070/dialogs.md). A Back
button pops to the page below, and a push is the way forward. The page a name stands for (``MainMenu.OPTIONS``) is an
enumeration of the program that no dialog holds, so ``resolve`` matches by the files' names [I] and lists what it
cannot place; a page named by number goes through the program's page table (``PAGE_NUMBERS``).
"""

from __future__ import annotations

import re

from .eventscripts2070 import SPageRequest

_STEM = re.compile(r"main_menu_(?:\d\d_)?(?P<name>\w+)$")
# [R] the page numbers the program's ``MainMenu`` enumeration gives, by their Lua names; 4, 6 to 8, 13 and 16 have no
# frame in the main menu, 25, 26 and 28 no name. [I] which dialog stands for a name (the files' names, ``resolve``)
PAGE_NUMBERS = {
    0: "LOGIN", 1: "KEY_ACTIVATION", 2: "HOME", 3: "LOAD", 5: "OPTIONS", 9: "MISSION_OVERVIEW", 10: "DAILY_QUEST",
    11: "SENATE", 12: "MAIL_SYSTEM", 14: "COMMUNITY", 15: "CHAPTER_OVERVIEW", 17: "LOBBY", 18: "PLAYER_PROFILE",
    19: "FACTION_SELECTION", 20: "JOIN_GAME", 21: "WORLD_STATISTICS", 22: "WORLD_PATRON", 23: "DATA_LOG",
    24: "BRIEFING", 27: "MISSING_REPUTATION",
}  # fmt: skip
PAGE_FADE_S = 0.3  # a page fades in on the square of the time
BLUR_FADE_S = 0.4  # the blur panel behind a sub page fades in
# the pages that hide the blur panel: the login, the home, the map pages (mission overview, chapter map), the briefing and
# the Conquest page; which pages count as maps is [I]
HIDES_BLUR = ("login", "home", "mission_overview", "chapter_overview", "briefing", "conquest")
LOCKED_KEYS = ("Escape", "Back", "Return")  # ignored while a page fades in
FILE_NAMES = {"load": "loadsave"}  # a page whose dialog's name differs from its Lua name [I]


def stem_of(path: str) -> str:
    return path.replace("\\", "/").rsplit("/", 1)[-1].rsplit(".", 1)[0].lower()


def resolve(page: str, paths: list[str]) -> str | None:
    """The dialog file of a page's name: ``MainMenu.OPTIONS`` is ``main_menu_options``, ``MainMenu.HOME`` is
    ``main_menu_00_home`` (the number prefix is ignored) [I]; a number goes through ``PAGE_NUMBERS`` first. None for
    a number without a page or a name no file answers to."""
    name = page.strip().rsplit(".", 1)[-1].lower()
    if name.isdigit():
        name = PAGE_NUMBERS.get(int(name), "").lower()
    name = FILE_NAMES.get(name, name)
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
        self.m_changed_ms = float("-inf")  # when the page on top came: its fade runs from here (the first page: none)

    def _since_s(self, now_ms: float) -> float:
        return (now_ms - self.m_changed_ms) / 1000.0

    def has_blur(self) -> bool:
        """Whether the page on top shows the blur panel behind it (sub pages do; ``HIDES_BLUR`` pages do not)."""
        match = _STEM.match(stem_of(self.current))
        return not (match is not None and match["name"] in HIDES_BLUR)

    def fade(self, now_ms: float) -> float:
        """The page's opacity: it fades in over ``PAGE_FADE_S`` on the square of the time."""
        return min(1.0, max(0.0, self._since_s(now_ms) / PAGE_FADE_S)) ** 2

    def blur(self, now_ms: float) -> float:
        """The blur panel's opacity: it fades in over ``BLUR_FADE_S`` behind a sub page, 0 behind the others."""
        return min(1.0, max(0.0, self._since_s(now_ms) / BLUR_FADE_S)) if self.has_blur() else 0.0

    def is_busy(self, now_ms: float) -> bool:
        """Whether the page is still fading in (the blur's fade included)."""
        return self._since_s(now_ms) < max(PAGE_FADE_S, BLUR_FADE_S if self.has_blur() else 0.0)

    def allows_key(self, name: str, now_ms: float) -> bool:
        """False for a key that leaves the page (``LOCKED_KEYS``) while the page is busy: the game ignores it."""
        return not (name in LOCKED_KEYS and self.is_busy(now_ms))

    @property
    def current(self) -> str:
        return self.m_pages[-1]

    def apply(self, request: SPageRequest, paths: list[str], now_ms: float = 0.0) -> str | None:
        """Do a request at ``now_ms``; the dialog now on top when it changed, else None. A pop never takes the last
        page [I]; a popup is a push, as the stage shows one dialog [I]."""
        shown = self._apply(request, paths)
        if shown is not None:
            self.m_changed_ms = now_ms
        return shown

    def _apply(self, request: SPageRequest, paths: list[str]) -> str | None:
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

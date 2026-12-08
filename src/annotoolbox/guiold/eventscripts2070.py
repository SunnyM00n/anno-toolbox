"""What a widget's event script of 2070's dialogs asks for, read from its text without running any Lua.

Start at ``read(script)``: the actions of the few statement shapes the dialogs share (a shared effect, a stop, a fade,
a turning ring, a card page) under their guards; every other statement is listed as unread and nothing of it is done
(docs/ui/old-gui-engine.md §1.7).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace

from . import effects2070, measured

SENDER = "arg.Sender"
_NUMBER = r"-?\d+(?:\.\d+)?"
_TARGET = rf'(?:{re.escape(SENDER)}(?::GetWindow\("(?P<path>[^"]*)"\))?|(?P<name>\w+))'
_SHARED = re.compile(rf"(?P<function>(?:MainMenuUtils|LobbyCharacter)\.\w+)\(\s*{_TARGET}\s*\)$")
_STOP = re.compile(rf"{_TARGET}:StopAllFx\(\)$")
_FADE = re.compile(
    rf"(?:{re.escape(SENDER)}:StartFx|GUI\.StartFx)\(\s*FxAlpha\(\s*(?P<value>{_NUMBER})\s*,\s*Fx\.(?P<curve>\w+)\s*,"
    rf"\s*(?P<seconds>{_NUMBER})\s*,\s*{re.escape(SENDER)}\s*\)(?:\s*,\s*{re.escape(SENDER)})?\s*\)$"
)
_TURN = re.compile(
    rf"GUI\.StartFx\(\s*FxLoop\(\s*-1\s*,\s*FxRotate\(\s*0\s*,\s*0\s*,\s*(?P<radians>{_NUMBER})\s*,\s*Fx\.Linear\s*,"
    rf"\s*(?P<seconds>{_NUMBER})\s*,\s*{re.escape(SENDER)}\s*\)\s*\)\s*,\s*{re.escape(SENDER)}\s*\)$"
)
_SET = re.compile(rf"{re.escape(SENDER)}\.(?P<name>Alpha|Rotation)\s*=\s*(?P<value>{_NUMBER})$")
_LOCAL = re.compile(rf'local\s+(?P<name>\w+)\s*=\s*{re.escape(SENDER)}:GetWindow\("(?P<path>[^"]*)"\)$')
_PAGE = re.compile(rf'{_TARGET}\.ActivatedChild\s*=\s*(?P<same>[\w.]+):GetWindow\("(?P<child>[^"]*)"\)$')
_MENU = re.compile(
    r"GetMainMenu\(\)\s*:\s*(?P<call>PushMainMenuPage|SwitchMainMenuPage|PopMainMenuPage|ShowPopupPage)"
    r"\(\s*(?P<page>[\w.]*)\s*\)$"
)
MENU_OPS = {
    "PushMainMenuPage": "push",
    "SwitchMainMenuPage": "switch",
    "PopMainMenuPage": "pop",
    "ShowPopupPage": "popup",
}
_GUARD = re.compile(r"if\s*\(?\s*(?P<not>not\s*\(?\s*)?(?P<what>arg\.Sender\.(?:Enabled|Toggled)|arg\.ID\s*==\s*1)"
                    r"\s*\)*\s*then\b")  # fmt: skip
GUARDS = {"arg.Sender.Enabled": "enabled", "arg.Sender.Toggled": "toggled"}


@dataclass(frozen=True)
class SPageRequest:
    """A call on the main menu's page stack: ``op`` is ``push``, ``switch``, ``pop`` or ``popup``; ``page`` the name
    it was given (``MainMenu.OPTIONS``, a number, "" for a pop)."""

    op: str
    page: str = ""


@dataclass(frozen=True)
class SAction:
    """One thing a script does: ``kind`` is ``effect``, ``stop``, ``page`` or ``menu``; ``path`` leads from the widget
    the event fired on to the one it acts on ("" for itself); ``guard`` is (``enabled`` / ``toggled`` / ``on``,
    wanted)."""

    kind: str
    path: str = ""
    effect: effects2070.Effect | None = None
    needs_enabled: bool = False
    does_stop: bool = False
    child: str = ""  # a page: the card to show
    guard: tuple[str, bool] | None = None
    request: SPageRequest | None = None  # a menu call


@dataclass
class SScript:
    actions: list[SAction] = field(default_factory=list)
    unread: list[str] = field(default_factory=list)


def _statements(script: str) -> list[str]:
    text = re.sub(r"--\[\[.*?\]\](?:--)?", " ", script, flags=re.S)
    text = re.sub(r"--[^\n]*", " ", text)
    text = re.sub(r"\b(then|else|end)\b", r"\1\n", re.sub(r"\b(else|end)\b", r"\n\1", text))
    return [part.strip() for line in text.split("\n") for part in line.split(";") if part.strip()]


def _simple(statement: str, paths: dict[str, str]) -> SAction | bool:
    """The action of one statement; True for one that only names a window, False for one that is not understood."""
    if found := _LOCAL.match(statement):
        paths[found["name"]] = found["path"]
        return True
    if found := _MENU.match(statement):
        return SAction("menu", request=SPageRequest(MENU_OPS[found["call"]], found["page"]))
    if found := _SHARED.match(statement):
        shared = effects2070.SHARED.get(found["function"])
        path = paths.get(found["name"]) if found["name"] else found["path"] or ""
        if shared is None or path is None:
            return False
        return SAction("effect", path, shared.effect, shared.needs_enabled, shared.does_stop)
    if found := _STOP.match(statement):
        path = paths.get(found["name"]) if found["name"] else found["path"] or ""
        return False if path is None else SAction("stop", path)
    if found := _FADE.match(statement):
        fade = effects2070.fading(float(found["value"]), found["curve"], float(found["seconds"]))
        return SAction("effect", effect=fade)
    if found := _TURN.match(statement):
        return SAction("effect", effect=effects2070.rotating(float(found["radians"]), float(found["seconds"])))
    if found := _SET.match(statement):
        return SAction("effect", effect=effects2070.SSet({found["name"].lower(): float(found["value"])}))
    if found := _PAGE.match(statement):
        path = paths.get(found["name"]) if found["name"] else found["path"] or ""
        if path is None or found["same"] != (found["name"] or SENDER):
            return False
        return SAction("page", path, child=found["child"])
    return False


def rest_scale(events: list) -> float | None:
    """The scale a widget rests at with the pointer away: what its ``MouseExit`` script scales it to [F] (the main menu's
    buttons ``ButtonScaleDown`` to 0.8 on leaving). That a widget *starts* there is [M] (``measured``
    ``start_at_exit_scale``). None without such a script; a branch for a toggled widget is not the rest."""
    if not measured.value("start_at_exit_scale"):
        return None
    for event in events:
        if event.type != "MouseExit":
            continue
        for action in read(event.script).actions:
            if action.kind != "effect" or action.guard == ("toggled", True):
                continue
            step = action.effect
            values = getattr(step, "to", {})
            if "scale_x" in values and "scale_y" in values:
                return float(values["scale_x"])
    return None


def read(script: str | None) -> SScript:
    """The actions of an event script, in order. One level of ``if``/``else`` with a guard it knows is followed; a
    block under any other condition is unread as a whole."""
    out, paths = SScript(), {}
    blocks: list[tuple[str, bool] | None] = []  # the guards open; None: a block that is not followed
    for statement in _statements(script or ""):
        if found := _GUARD.fullmatch(statement):
            what = GUARDS.get(found["what"], "on")
            blocks.append((what, found["not"] is None))
        elif re.match(r"(if|for|while|function|local function)\b", statement):
            out.unread.append(statement)
            blocks.append(None)
        elif statement == "else" and blocks:
            guard = blocks[-1]
            blocks[-1] = None if guard is None else (guard[0], not guard[1])
        elif statement == "end" and blocks:
            blocks.pop()
        elif None in blocks or len(blocks) > 1:
            out.unread.append(statement)
        else:
            action = _simple(statement, paths)
            if action is False:
                out.unread.append(statement)
            elif isinstance(action, SAction):
                guard = blocks[-1] if blocks else None
                out.actions.append(replace(action, guard=guard))
    return out

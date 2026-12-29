"""The command registry: every command of the Toolbox once, with its label, keys, scope and place in the menus.

A menu, a command bar, the command palette, the shortcut list and the clash test are all built from the commands
registered here (``SCommand``), so a key or a label is said in one place. ``STANDARD`` is the Toolbox's one key map;
an app's own commands join it with ``CRegistry.add`` (``centralmenu.adopt`` enters the menus an app builds today).
``clashes`` and ``typing_keys_outside_view`` are the rules the map keeps: no key twice where both are active, and a
key that types (a letter, a digit, Space) only with a view in focus. A person's own keys are data
(``apply_user_keys``, kept in the settings under ``apps["keys"]``). No Qt: the registry is logic, ``centralmenu`` the window.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace

from ...infra.i18n import N_, tr

GLOBAL = "global"
APP = "app"
DOCUMENT = "document"
VIEW = "view"
TEXT = "text"
SCOPES = (GLOBAL, APP, DOCUMENT, VIEW, TEXT)  # where a command is active: everywhere, in one app, in its document, ...
EXCLUSIVE = {frozenset({VIEW, TEXT})}  # never in focus together: they may share a key
MODIFIERS = ("Ctrl", "Alt", "Shift", "Meta")  # the order a key is written in
KEY_NAMES = {"Esc": "Esc", "Escape": "Esc", "Del": "Del", "Delete": "Del", "Return": "Enter", "Enter": "Enter"}
SETTINGS_KEYS = "keys"  # the person's own keys: ``settings.apps["keys"]``, {command id: [key, ...]}
APP_SWITCH = "Ctrl+{n}"  # the keys of the first nine apps
ID_PATTERN = re.compile(r"[a-z][a-z0-9_.\-]*")


def normalize_key(text: str) -> str:
    """A key as one written form: modifiers in the order ``MODIFIERS``, a single letter in upper case, the names of
    ``KEY_NAMES`` (``ctrl+shift+s`` and ``Shift+Ctrl+S`` are ``Ctrl+Shift+S``); "" for no key. A ``+`` or ``,`` key
    stands last (``Ctrl+,``)."""
    text = text.strip()
    if not text:
        return ""
    if text.endswith("++"):
        head, last = text[:-2], "+"
    elif "+" in text:
        head, _, last = text.rpartition("+")
    else:
        head, last = "", text
    held = {part.strip().capitalize() for part in head.split("+") if part.strip()}
    unknown = held - set(MODIFIERS)
    if unknown:
        raise ValueError(f"{text}: {', '.join(sorted(unknown))} is no modifier")
    last = KEY_NAMES.get(last.strip().capitalize(), last.strip().upper() if len(last.strip()) == 1 else last.strip())
    return "+".join([*(m for m in MODIFIERS if m in held), last])


def is_typing_key(key: str) -> bool:
    """Whether ``key`` types: a letter, digit or Space alone or with Shift only (``F``, ``Shift+W``, ``Space``); a key
    with Ctrl, Alt or Meta, a function key and a key such as Home or Del do not."""
    *held, last = normalize_key(key).split("+")
    return not set(held) - {"Shift"} and (len(last) == 1 and last.isalnum() or last == "Space")


@dataclass(frozen=True)
class SCommand:
    """One command. ``label``: the string id of its text (``literal`` is the text itself, for a command read from a
    menu that is built already); ``keys``: the first the one shown, the rest alternates; ``legacy``: the keys it had
    before the key map and keeps for one release; ``menu``: the path in the menu bar, ``("file", "export")`` for
    File > Export (its entry's place is ``order``); ``bar``: its place in the command bar (0: not there);
    ``enabled_when`` / ``run`` the action's own (None: always / by the menu's action)."""

    id: str
    label: str = ""
    keys: tuple[str, ...] = ()
    scope: str = APP
    app: str = ""  # the app (its switcher key) an APP, DOCUMENT, VIEW or TEXT command belongs to; "" for every app
    menu: tuple[str, ...] = ()
    order: int = 0
    bar: int = 0
    icon: str = ""
    palette: bool = True
    literal: str = ""
    legacy: tuple[str, ...] = ()
    is_checkable: bool = False
    enabled_when: Callable[[], bool] | None = field(default=None, compare=False)
    run: Callable[[], object] | None = field(default=None, compare=False)

    def __post_init__(self) -> None:
        if not ID_PATTERN.fullmatch(self.id):
            raise ValueError(f"command id {self.id!r}: lower case letters, digits, '.', '_' and '-'")
        if self.scope not in SCOPES:
            raise ValueError(f"{self.id}: scope {self.scope!r} is none of {', '.join(SCOPES)}")
        object.__setattr__(self, "keys", tuple(normalize_key(key) for key in self.keys if key.strip()))
        object.__setattr__(self, "legacy", tuple(normalize_key(key) for key in self.legacy if key.strip()))

    def text(self) -> str:
        """The command's name as the person reads it (the interface language's)."""
        return self.literal or (tr(self.label) if self.label else self.id)

    def is_enabled(self) -> bool:
        return self.enabled_when() if self.enabled_when is not None else True


class CRegistry:
    """The commands by id, in the order they were added."""

    def __init__(self, commands: Iterable[SCommand] = ()) -> None:
        self.m_commands: dict[str, SCommand] = {}
        for command in commands:
            self.add(command)

    def __len__(self) -> int:
        return len(self.m_commands)

    def __contains__(self, command_id: str) -> bool:
        return command_id in self.m_commands

    def __iter__(self):
        return iter(self.m_commands.values())

    def add(self, command: SCommand) -> SCommand:
        """Register ``command``; an id twice is a mistake (it would hide the first)."""
        if command.id in self.m_commands:
            raise ValueError(f"command {command.id}: registered twice")
        self.m_commands[command.id] = command
        return command

    def get(self, command_id: str) -> SCommand:
        return self.m_commands[command_id]

    def bind(self, command_id: str, run: Callable[[], object], enabled_when: Callable[[], bool] | None = None) -> None:
        """What a command does (and when it can): the window that owns the command says it, the registry holds it."""
        found = self.get(command_id)
        self.m_commands[command_id] = replace(found, run=run, enabled_when=enabled_when or found.enabled_when)

    def remove_app(self, app: str) -> None:
        """Take the commands of one app away (its menus are built again)."""
        self.m_commands = {key: found for key, found in self.m_commands.items() if found.app != app or not app}

    def in_menu(self, path: tuple[str, ...]) -> list[SCommand]:
        """The commands whose menu is exactly ``path``, in menu order."""
        return sorted((c for c in self if c.menu == path), key=lambda c: c.order)

    def for_palette(self, app: str = "") -> list[SCommand]:
        """What the palette lists while ``app`` is in front: the global commands and that app's, by name."""
        return sorted((c for c in self if c.palette and c.app in ("", app)), key=lambda c: c.text().lower())

    def key_map(self) -> dict[str, list[str]]:
        """Every key with the ids of the commands that carry it (the shortcut list; the keys that two share are the
        clashes ``clashes`` tells apart from the harmless ones)."""
        found: dict[str, list[str]] = {}
        for command in self:
            for key in command.keys:
                found.setdefault(key, []).append(command.id)
        return found

    def apply_user_keys(self, kept: object) -> list[str]:
        """The person's own keys (``{command id: [key, ...]}``) over the defaults; what is not usable is left out and
        said: a command that is not there, a key that does not read, a list that is no list."""
        said: list[str] = []
        if not isinstance(kept, dict):
            return said
        for command_id, keys in kept.items():
            if command_id not in self.m_commands:
                said.append(f"{command_id}: no such command")
                continue
            try:
                if not isinstance(keys, list):
                    raise ValueError("keys are a list")
                fixed = tuple(normalize_key(str(key)) for key in keys)
            except ValueError as error:
                said.append(f"{command_id}: {error}")
                continue
            self.m_commands[command_id] = replace(self.m_commands[command_id], keys=fixed)
        return said

    def clashes(self) -> list[tuple[str, tuple[str, ...]]]:
        """(key, ids) for each key that two commands carry where both are active at once: in the same app, or one of
        them for every app; the view and text scopes never meet (``EXCLUSIVE``)."""
        out = []
        for key, ids in sorted(self.key_map().items()):
            found = sorted(
                {
                    first.id + " " + second.id
                    for position, first in enumerate(self.m_commands[i] for i in ids)
                    for second in (self.m_commands[i] for i in ids[position + 1 :])
                    if _overlap(first, second)
                }
            )
            if found:
                out.append((key, tuple(sorted({part for pair in found for part in pair.split()}))))
        return out

    def typing_keys_outside_view(self) -> list[tuple[str, str]]:
        """(command id, key) for a key that types (``is_typing_key``) on a command that is not of the view scope: it
        would take the letter from a text box."""
        return [(c.id, key) for c in self if c.scope not in (VIEW, TEXT) for key in c.keys if is_typing_key(key)]


def _overlap(first: SCommand, second: SCommand) -> bool:
    if frozenset({first.scope, second.scope}) in EXCLUSIVE:
        return False
    return GLOBAL in (first.scope, second.scope) or first.app == second.app


def _std(command_id: str, label: str, keys: str, scope: str, menu: tuple[str, ...] = (), order: int = 0, **more):
    return SCommand(command_id, label, tuple(keys.split()), scope, "", menu, order, **more)


def standard() -> list[SCommand]:
    """The Toolbox's one key map (docs/ux-design.md, "Shortcuts"): the commands every app means the same by, with the
    keys they have everywhere; an app adds its own and binds these (it never gives one of these keys another meaning)."""
    switch = [
        _std(
            f"app.switch{n}",
            "",
            APP_SWITCH.format(n=n),
            GLOBAL,
            ("tools", "apps"),
            n,
            literal=f"Apps {n}",
            palette=False,
        )
        for n in range(1, 10)
    ]
    return [
        *switch,
        _std("shell.palette", N_("central.cmd_command_palette"), "Ctrl+Shift+P", GLOBAL, ("tools",), 10),
        _std("shell.goto", N_("central.cmd_go_to"), "Ctrl+P", GLOBAL, ("edit",), 90),
        _std("shell.settings", N_("common.settings_dots"), "Ctrl+,", GLOBAL, ("file",), 80),
        _std("shell.help", N_("central.cmd_help"), "F1", GLOBAL, ("help",), 10),
        _std("shell.full_screen", N_("central.full_screen"), "F11", GLOBAL, ("window",), 10),
        _std("shell.quit", N_("islands.quit"), "Ctrl+Q", GLOBAL, ("file",), 99),
        _std("shell.back", N_("central.cmd_back"), "Alt+Left", GLOBAL, ("view",), 10),
        _std("shell.forward", N_("central.cmd_forward"), "Alt+Right", GLOBAL, ("view",), 11),
        _std("doc.new", N_("central.cmd_new"), "Ctrl+N", DOCUMENT, ("file",), 10),
        _std("doc.open", N_("central.cmd_open"), "Ctrl+O", DOCUMENT, ("file",), 20),
        _std("doc.save", N_("central.save"), "Ctrl+S", DOCUMENT, ("file",), 30),
        _std("doc.save_all", N_("central.cmd_save_all"), "Ctrl+Shift+S", DOCUMENT, ("file",), 31),
        _std("doc.close", N_("central.cmd_close"), "Ctrl+W", DOCUMENT, ("file",), 40),
        _std("doc.next_tab", N_("central.cmd_next_tab"), "Ctrl+Tab", DOCUMENT, ("window",), 20),
        _std("doc.previous_tab", N_("central.cmd_previous_tab"), "Ctrl+Shift+Tab", DOCUMENT, ("window",), 21),
        _std("doc.export", N_("central.cmd_export"), "Ctrl+E", DOCUMENT, ("file", "export"), 10),
        _std("doc.build", N_("central.cmd_build_mod"), "Ctrl+Shift+B", DOCUMENT, ("file",), 50),
        _std("doc.print", N_("central.cmd_print"), "Ctrl+Alt+P", DOCUMENT, ("file",), 60),
        _std("console.open", N_("central.debug_commands"), "", GLOBAL, ("tools",), 40),
        _std("edit.undo", N_("central.cmd_undo"), "Ctrl+Z", DOCUMENT, ("edit",), 10),
        _std("edit.redo", N_("central.cmd_redo"), "Ctrl+Y Ctrl+Shift+Z", DOCUMENT, ("edit",), 11),
        _std("edit.cut", N_("central.cmd_cut"), "Ctrl+X", DOCUMENT, ("edit",), 20),
        _std("edit.copy", N_("central.cmd_copy"), "Ctrl+C", DOCUMENT, ("edit",), 21),
        _std("edit.paste", N_("central.cmd_paste"), "Ctrl+V", DOCUMENT, ("edit",), 22),
        _std("edit.duplicate", N_("central.cmd_duplicate"), "Ctrl+D", DOCUMENT, ("edit",), 23),
        _std("edit.delete", N_("central.cmd_delete"), "Del", DOCUMENT, ("edit",), 24),
        _std("edit.rename", N_("central.cmd_rename"), "F2", DOCUMENT, ("edit",), 25),
        _std("edit.select_all", N_("central.cmd_select_all"), "Ctrl+A", DOCUMENT, ("edit",), 26),
        _std("edit.cancel", N_("central.cmd_cancel"), "Esc", DOCUMENT, (), 0, palette=False),
        _std("find.find", N_("central.cmd_find"), "Ctrl+F", DOCUMENT, ("edit",), 30),
        _std("find.next", N_("central.cmd_find_next"), "F3", DOCUMENT, ("edit",), 31),
        _std("find.previous", N_("central.cmd_find_previous"), "Shift+F3", DOCUMENT, ("edit",), 32),
        _std("find.next_problem", N_("central.cmd_next_problem"), "F8", DOCUMENT, ("view",), 40),
        _std("find.previous_problem", N_("central.cmd_previous_problem"), "Shift+F8", DOCUMENT, ("view",), 41),
        _std("run.run", N_("central.cmd_run"), "F5", DOCUMENT, ("tools",), 20),
        _std("run.stop", N_("central.cmd_stop"), "Shift+F5", DOCUMENT, ("tools",), 21),
        _std("run.check", N_("central.cmd_check"), "F7", DOCUMENT, ("tools",), 22),
        _std("pane.next", N_("central.cmd_next_pane"), "F6", GLOBAL, ("window",), 30),
        _std("pane.previous", N_("central.cmd_previous_pane"), "Shift+F6", GLOBAL, ("window",), 31),
        _std("view.frame", N_("central.cmd_frame"), "F", VIEW, ("view",), 50),
        _std("view.frame_all", N_("central.cmd_frame_all"), "Home", VIEW, ("view",), 51),
        _std("view.zoom_in", N_("central.cmd_zoom_in"), "Ctrl+=", VIEW, ("view",), 52),
        _std("view.zoom_out", N_("central.cmd_zoom_out"), "Ctrl+-", VIEW, ("view",), 53),
        _std("view.zoom_reset", N_("central.cmd_zoom_reset"), "Ctrl+0", VIEW, ("view",), 54),
        _std("view.move", N_("central.cmd_tool_move"), "W", VIEW, (), 0),
        _std("view.rotate", N_("central.cmd_tool_rotate"), "E", VIEW, (), 0),
        _std("view.scale", N_("central.cmd_tool_scale"), "R", VIEW, (), 0),
        _std("view.play", N_("central.cmd_play_pause"), "Space", VIEW, (), 0),
    ]


def standard_registry() -> CRegistry:
    """A registry holding the key map."""
    return CRegistry(standard())

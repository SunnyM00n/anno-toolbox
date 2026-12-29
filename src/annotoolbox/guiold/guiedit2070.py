"""The dialog edit of Anno 2070's interface: what differs from the game's own dialogs and templates, as one JSON file
(``gui-edits/anno2070.json``), never a copy of them.

``read_edit(text)`` and ``render_edit(edit)`` are the file's two ends; ``SGuiEdit`` holds the changed properties, the
added widgets, the hidden widgets and the new dialogs and templates, each keyed by the game path of its file and the
``UNIQUEID`` of its widget. A reader raises ``CGuiEditError`` for anything it does not know, so a misspelt key is never
dropped silently. The writer is ``guiwrite2070`` (docs/ui/old-gui-writer.md, section 2.1).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from ..suite import carry

EDIT_FILE = "gui-edits/anno2070.json"  # where a project keeps the edit (the folder the build writes it to too)
GAME = "anno2070"
PROPERTY_NAME = re.compile(r"[A-Z][A-Z0-9_]*")
NEVER_SET = ("PATHID", "UNIQUEID", "TEMPLATE_REF_ID", "EVENTLIST", "MODEL")  # a name, an id, a link: never a change
INT32_MAX = 2**31 - 1


class CGuiEditError(ValueError):
    """A dialog edit file that is not valid JSON, not an object of the known shape, or of another version."""


@dataclass
class SEventSpec:
    """An event of an added widget: its Lua and the slot the compiler names the script's function by.

    Every shipped event with a script has a ``SLOT`` (2,054 of 2,054 read on 2026-12-06): a script without one is not
    run, so ``guicheck2070`` refuses it. The name is unique in its dialog, in the style ``<Window>_<Type>``."""

    type: str
    script: str
    slot: str = ""


@dataclass
class SWidgetSpec:
    """A widget (or a whole frame or template) to write: ``props`` as the readers give them (a text, or a dict of
    fields for ``EXTENT`` and the like)."""

    kind: str
    path_id: str
    uid: int
    templates: tuple[str, ...] = ()
    props: dict = field(default_factory=dict)
    events: tuple[SEventSpec, ...] = ()
    children: tuple[SWidgetSpec, ...] = ()

    def walk(self):
        yield self
        for child in self.children:
            yield from child.walk()


@dataclass
class SChange:
    """Properties set on a shipped widget: a dict merged per field into the widget's own (never into the template's)."""

    file: str
    uid: int
    props: dict
    path: str | None = None  # the PATHIDs from the root joined by ``/``, a check that the widget is the one meant


@dataclass
class SAddition:
    """A widget added under ``parent``, after the sibling ``after`` (the last child when ``None``)."""

    file: str
    parent: int
    widget: SWidgetSpec
    after: int | None = None


@dataclass
class SHiding:
    """A shipped widget hidden (``VISIBLE`` 0): it is never deleted, the program's code may bind it."""

    file: str
    uid: int
    path: str | None = None


@dataclass
class SNewFile:
    """A whole new dialog (``.dlg``, with the pool group its frame goes into) or template (``.tpl``)."""

    file: str
    widget: SWidgetSpec
    pool: str | None = None


@dataclass
class SGuiEdit:
    changes: list[SChange] = field(default_factory=list)
    additions: list[SAddition] = field(default_factory=list)
    hidden: list[SHiding] = field(default_factory=list)
    new_files: list[SNewFile] = field(default_factory=list)

    def files(self) -> list[str]:
        """Every file the edit touches, shipped or new, in the order it is written."""
        names = [item.file for item in (*self.changes, *self.additions, *self.hidden, *self.new_files)]
        return list(dict.fromkeys(names))

    def is_empty(self) -> bool:
        return not (self.changes or self.additions or self.hidden or self.new_files)


def _object(value: object, where: str, keys: set[str], required: set[str]) -> dict:
    if not isinstance(value, dict):
        raise CGuiEditError(f"{where}: an object is expected")
    unknown = sorted(set(value) - keys)
    if unknown:
        raise CGuiEditError(f"{where}: unknown key {', '.join(unknown)}")
    missing = sorted(required - set(value))
    if missing:
        raise CGuiEditError(f"{where}: missing key {', '.join(missing)}")
    return value


def _uid(value: object, where: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 < value <= INT32_MAX:
        raise CGuiEditError(f"{where}: a UNIQUEID is a whole number from 1 to {INT32_MAX}")
    return value


def _text(value: object, where: str) -> str:
    if not isinstance(value, str) or not value:
        raise CGuiEditError(f"{where}: a text is expected")
    return value


def _props(value: object, where: str) -> dict:
    """A property dict: names in capitals, a value a text or a dict of the same."""
    if not isinstance(value, dict):
        raise CGuiEditError(f"{where}: an object is expected")
    out: dict = {}
    for name, inner in value.items():
        if not PROPERTY_NAME.fullmatch(name):
            raise CGuiEditError(f"{where}: {name!r} is not a property name")
        out[name] = _props(inner, f"{where}.{name}") if isinstance(inner, dict) else _property_text(inner, where, name)
    return out


def _property_text(value: object, where: str, name: str) -> str:
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise CGuiEditError(f"{where}.{name}: a text or a number is expected")
    return str(value)


def _event(value: object, where: str) -> SEventSpec:
    item = _object(value, where, {"type", "script", "slot"}, {"type", "script"})
    slot = item.get("slot", "")
    if not isinstance(slot, str):
        raise CGuiEditError(f"{where}.slot: a text is expected")
    return SEventSpec(_text(item["type"], where + ".type"), _text(item["script"], where + ".script"), slot)


def _widget(value: object, where: str) -> SWidgetSpec:
    item = _object(
        value, where, {"kind", "path_id", "uid", "templates", "props", "events", "children"}, {"kind", "path_id", "uid"}
    )
    templates, events, children = (item.get(key, []) for key in ("templates", "events", "children"))
    for name, found in (("templates", templates), ("events", events), ("children", children)):
        if not isinstance(found, list):
            raise CGuiEditError(f"{where}.{name}: a list is expected")
    return SWidgetSpec(
        _text(item["kind"], where + ".kind"),
        _text(item["path_id"], where + ".path_id"),
        _uid(item["uid"], where + ".uid"),
        tuple(_text(name, f"{where}.templates") for name in templates),
        _props(item.get("props", {}), where + ".props"),
        tuple(_event(event, f"{where}.events[{i}]") for i, event in enumerate(events)),
        tuple(_widget(child, f"{where}.children[{i}]") for i, child in enumerate(children)),
    )


def _list(data: dict, key: str) -> list:
    found = data.get(key, [])
    if not isinstance(found, list):
        raise CGuiEditError(f"{key}: a list is expected")
    return found


def _path(value: object, where: str) -> str | None:
    return None if value is None else _text(value, where)


def _change(value: object, where: str) -> SChange:
    item = _object(value, where, {"file", "uid", "path", "set"}, {"file", "uid", "set"})
    props = _props(item["set"], where + ".set")
    for name in props:
        if name in NEVER_SET:
            raise CGuiEditError(f"{where}.set: {name} is never changed (a name, an id or a link of the game's own)")
    return SChange(
        _text(item["file"], where + ".file"), _uid(item["uid"], where + ".uid"), props, _path(item.get("path"), where)
    )


def _addition(value: object, where: str) -> SAddition:
    item = _object(value, where, {"file", "parent", "after", "widget"}, {"file", "parent", "widget"})
    after = item.get("after")
    return SAddition(
        _text(item["file"], where + ".file"),
        _uid(item["parent"], where + ".parent"),
        _widget(item["widget"], where + ".widget"),
        None if after is None else _uid(after, where + ".after"),
    )


def _hiding(value: object, where: str) -> SHiding:
    item = _object(value, where, {"file", "uid", "path"}, {"file", "uid"})
    return SHiding(
        _text(item["file"], where + ".file"), _uid(item["uid"], where + ".uid"), _path(item.get("path"), where)
    )


def _new_file(value: object, where: str) -> SNewFile:
    item = _object(value, where, {"file", "pool", "widget"}, {"file", "widget"})
    pool = item.get("pool")
    return SNewFile(
        _text(item["file"], where + ".file"),
        _widget(item["widget"], where + ".widget"),
        None if pool is None else _text(pool, where + ".pool"),
    )


def read_edit(text: str) -> SGuiEdit:
    """The edit a file's text holds; ``CGuiEditError`` for text that is not an edit of this version."""
    doc = carry.of_text("guiedits2070", text)  # an older file (its number under ``version``) is carried here
    if doc.state in (carry.DAMAGED, carry.NEWER):
        raise CGuiEditError(f"the edit file does not read: {doc.reason}")
    data = _object(
        doc.data, "the edit file", {"format", "game", "changes", "additions", "hidden", "new_files"}, {"format"}
    )
    if data.get("game", GAME) != GAME:
        raise CGuiEditError(f"the edit file is of {data.get('game', GAME)!r}, not {GAME}")
    return SGuiEdit(
        [_change(item, f"changes[{i}]") for i, item in enumerate(_list(data, "changes"))],
        [_addition(item, f"additions[{i}]") for i, item in enumerate(_list(data, "additions"))],
        [_hiding(item, f"hidden[{i}]") for i, item in enumerate(_list(data, "hidden"))],
        [_new_file(item, f"new_files[{i}]") for i, item in enumerate(_list(data, "new_files"))],
    )


def _widget_data(spec: SWidgetSpec) -> dict:
    data: dict = {"kind": spec.kind, "path_id": spec.path_id, "uid": spec.uid}
    if spec.templates:
        data["templates"] = list(spec.templates)
    if spec.props:
        data["props"] = spec.props
    if spec.events:
        data["events"] = [
            {"type": event.type, **({"slot": event.slot} if event.slot else {}), "script": event.script}
            for event in spec.events
        ]
    if spec.children:
        data["children"] = [_widget_data(child) for child in spec.children]
    return data


def edit_data(edit: SGuiEdit) -> dict:
    """The edit as the file's object (keys in a fixed order, an empty list left out), without the format number."""
    data: dict = {"game": GAME}
    if edit.changes:
        data["changes"] = [
            {"file": c.file, "uid": c.uid, **({"path": c.path} if c.path else {}), "set": c.props} for c in edit.changes
        ]
    if edit.additions:
        data["additions"] = [
            {"file": a.file, "parent": a.parent, "after": a.after, "widget": _widget_data(a.widget)}
            for a in edit.additions
        ]
    if edit.hidden:
        data["hidden"] = [{"file": h.file, "uid": h.uid, **({"path": h.path} if h.path else {})} for h in edit.hidden]
    if edit.new_files:
        data["new_files"] = [
            {"file": n.file, **({"pool": n.pool} if n.pool else {}), "widget": _widget_data(n.widget)}
            for n in edit.new_files
        ]
    return data


def render_edit(edit: SGuiEdit) -> str:
    """The edit as the file's text, the format number first, ending in a line end."""
    data = {"format": carry.current_of("guiedits2070"), **edit_data(edit)}
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"

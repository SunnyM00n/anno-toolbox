"""The rules a dialog edit must meet before anything is written: every target exists and is the widget meant, every new
id and name is free, every reference resolves (docs/ui/old-gui-writer.md, section 2.2).

``check_edit(edit, old)`` gives the problems, each with the file, the place in the edit and the reason; none means the
edit may be written. ``CGuiIndex`` is what the rules look up in the game's own files, built once per install.
"""

from __future__ import annotations

import re
from collections import deque
from dataclasses import dataclass

from .files import COldGui
from .gui2070 import WIDGET_CLASSES, CGuiFileError, SWidget, parse_widget_file
from .guiedit2070 import SAddition, SChange, SGuiEdit, SHiding, SNewFile, SWidgetSpec
from .poolgroups2070 import POOLGROUPS, read_pools

MENU_FOLDER = "data/config/gui/menudefinitions/"
_UID = re.compile(r"<UNIQUEID>\s*(-?\d+)\s*</UNIQUEID>")
_ROOT_NAME = re.compile(r"<PATHID>\s*([^<]*?)\s*</PATHID>")
SLOT_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
NO_TEXT = ("", "-1")
NO_BACKGROUND = ("", "(invalid)")
SPEC_KINDS = tuple(kind for kind in WIDGET_CLASSES if kind not in ("FRAME", "TEMPLATE"))  # what may be added


@dataclass(frozen=True)
class SProblem:
    """One rule an edit breaks: ``where`` names the edit's own place (``changes[0]``), ``reason`` says why."""

    where: str
    reason: str

    def __str__(self) -> str:
        return f"{self.where}: {self.reason}"


class CGuiIndex:
    """What the rules ask of the game's files: where each ``UNIQUEID`` lives, the template and frame names, the pools."""

    def __init__(self, old: COldGui) -> None:
        self.m_old = old
        self.m_uid_files: dict[int, list[str]] = {}
        self.m_template_names: set[str] = set()
        self.m_frame_names: set[str] = set()
        self._m_widgets: dict[str, dict[int, list[tuple[str, SWidget]]]] = {}
        for path, entry in old.m_entries.items():
            if entry.kind not in ("dialog", "template"):
                continue
            text = old.read(path).decode("utf-8", errors="replace")
            for uid in _UID.findall(text):
                self.m_uid_files.setdefault(int(uid), []).append(path)
            name = _ROOT_NAME.search(text)
            if name is not None:
                (self.m_template_names if entry.kind == "template" else self.m_frame_names).add(name.group(1))
        try:
            self.m_pools = read_pools(old.read(POOLGROUPS))
        except FileNotFoundError:  # a game tree without the pool list: no pool group exists
            self.m_pools = {}

    def widgets(self, path: str) -> dict[int, list[tuple[str, SWidget]]]:
        """A file's widgets by ``UNIQUEID`` with their path from the root; ``CGuiFileError`` for an unreadable file."""
        if path not in self._m_widgets:
            found: dict[int, list[tuple[str, SWidget]]] = {}
            stack = deque([(parse_widget_file(self.m_old.read(path)), "")])
            while stack:
                widget, above = stack.popleft()
                here = f"{above}/{widget.path_id}" if above else widget.path_id
                if widget.uid is not None:
                    found.setdefault(widget.uid, []).append((here, widget))
                stack.extend((child, here) for child in widget.children)
            self._m_widgets[path] = found
        return self._m_widgets[path]


def _target(
    index: CGuiIndex, where: str, file: str, uid: int, path: str | None
) -> tuple[SWidget | None, list[SProblem]]:
    """The shipped widget an edit names, or what is wrong with the name."""
    if file not in index.m_old.m_entries:
        return None, [SProblem(where, f"the game has no dialog or template {file}")]
    try:
        found = index.widgets(file).get(uid, [])
    except CGuiFileError as error:
        return None, [SProblem(where, f"{file} cannot be read: {error}")]
    if not found:
        return None, [SProblem(where, f"{file} has no widget with UNIQUEID {uid}")]
    if len(found) > 1:
        return None, [SProblem(where, f"UNIQUEID {uid} is on {len(found)} widgets of {file}: it names none")]
    place, widget = found[0]
    if path is not None and path != place:
        return None, [SProblem(where, f"UNIQUEID {uid} of {file} is {place}, not {path}: the dialog changed")]
    return widget, []


def _is_text_id(old: COldGui, value: str) -> bool:
    return value in NO_TEXT or old.has_text(value)


def _reference_problems(where: str, props: dict, old: COldGui) -> list[SProblem]:
    """Text ids, backgrounds and components named in ``props`` (nested groups too) that the game does not have."""
    problems = []
    for name, value in props.items():
        if isinstance(value, dict):
            problems += _reference_problems(f"{where}.{name}", value, old)
        elif name == "TEXTGUID" and not _is_text_id(old, value):
            problems.append(SProblem(where, f"text id {value} does not exist (new texts are not written yet)"))
        elif name == "BACKGROUND" and value not in NO_BACKGROUND and not old.background(value):
            problems.append(SProblem(where, f"background {value} does not exist"))
        elif name == "STRUCTTEMPLATEREF" and not (value.lstrip("-").isdigit() and int(value) in old.components()):
            problems.append(SProblem(where, f"component {value} is not in __custom_windows.dlg"))
    return problems


def _event_problems(where: str, spec: SWidgetSpec) -> list[SProblem]:
    """An event with a script needs a slot: the compiler names the script's function by it, and a script without one is
    not run (all 2,054 shipped events with a script have one)."""
    problems = []
    for event in spec.events:
        if not event.slot:
            problems.append(
                SProblem(
                    where,
                    f"the {event.type} event of {spec.path_id} has a script and no slot: it would not run "
                    f"(name it <Window>_<Type>, e.g. {_camel(spec.path_id)}_{event.type})",
                )
            )
        elif not SLOT_NAME.fullmatch(event.slot):
            problems.append(SProblem(where, f"slot {event.slot!r} of {spec.path_id} is not an identifier"))
    return problems


def _camel(name: str) -> str:
    return "".join(part.capitalize() for part in re.split(r"[^A-Za-z0-9]+", name) if part)


def _slot_problems(edit: SGuiEdit, index: CGuiIndex) -> list[SProblem]:
    """A slot is unique in its dialog: not used twice by the edit, not one the dialog's own events use."""
    problems: list[SProblem] = []
    specs = [(f"additions[{i}]", a.file, a.widget) for i, a in enumerate(edit.additions)]
    specs += [(f"new_files[{i}]", n.file, n.widget) for i, n in enumerate(edit.new_files)]
    taken: dict[str, set[str]] = {}
    for where, file, root in specs:
        if file not in taken:
            try:
                widgets = index.widgets(file) if file in index.m_old.m_entries else {}
            except CGuiFileError:
                widgets = {}
            taken[file] = {e.slot for found in widgets.values() for _, w in found for e in w.events if e.slot}
        for spec in root.walk():
            for event in spec.events:
                if event.slot and event.slot in taken[file]:
                    problems.append(SProblem(where, f"slot {event.slot} is used twice in {file}"))
                taken[file].add(event.slot)
    return problems


def _spec_problems(where: str, spec: SWidgetSpec, old: COldGui, templates: set[str]) -> list[SProblem]:
    """What is wrong inside a widget to write: its kind, its links, its events, its children's names."""
    problems = _reference_problems(where, spec.props, old) + _event_problems(where, spec)
    problems += [
        SProblem(where, f"template {name} is not in the game or in the edit")
        for name in spec.templates
        if name not in templates
    ]
    names = [child.path_id for child in spec.children]
    problems += [
        SProblem(where, f"two children are named {name}")
        for name in dict.fromkeys(n for n in names if names.count(n) > 1)
    ]
    for i, child in enumerate(spec.children):
        if child.kind not in SPEC_KINDS:
            problems.append(SProblem(f"{where}.children[{i}]", f"{child.kind} is not a widget kind to add"))
        problems += _spec_problems(f"{where}.children[{i}]", child, old, templates)
    return problems


def _new_ids(edit: SGuiEdit, index: CGuiIndex) -> list[SProblem]:
    """Every id of a new widget is free in the game's files and unique within the edit."""
    problems, seen = [], set()
    specs = [(f"additions[{i}]", a.widget) for i, a in enumerate(edit.additions)]
    specs += [(f"new_files[{i}]", n.widget) for i, n in enumerate(edit.new_files)]
    for where, root in specs:
        for spec in root.walk():
            if spec.uid in index.m_uid_files:
                problems.append(SProblem(where, f"UNIQUEID {spec.uid} is used in {index.m_uid_files[spec.uid][0]}"))
            elif spec.uid in seen:
                problems.append(SProblem(where, f"UNIQUEID {spec.uid} is used twice in the edit"))
            seen.add(spec.uid)
    return problems


def _check_change(index: CGuiIndex, where: str, change: SChange) -> list[SProblem]:
    _, problems = _target(index, where, change.file, change.uid, change.path)
    return problems + _reference_problems(where, change.props, index.m_old)


def _check_hiding(index: CGuiIndex, where: str, hiding: SHiding) -> list[SProblem]:
    _, problems = _target(index, where, hiding.file, hiding.uid, hiding.path)
    if hiding.file.endswith(".tpl"):
        problems.append(SProblem(where, "a template is not a widget: only a widget is hidden"))
    return problems


def _check_addition(index: CGuiIndex, where: str, item: SAddition, templates: set[str]) -> list[SProblem]:
    parent, problems = _target(index, where, item.file, item.parent, None)
    if item.file.endswith(".tpl"):
        problems.append(SProblem(where, "a template has no children"))
    if item.widget.kind not in SPEC_KINDS:
        problems.append(SProblem(where, f"{item.widget.kind} is not a widget kind to add"))
    if parent is not None:
        siblings = {child.path_id: child for child in parent.children}
        if item.widget.path_id in siblings:
            problems.append(SProblem(where, f"{parent.path_id} already has a child named {item.widget.path_id}"))
        if item.after is not None and item.after not in {child.uid for child in parent.children}:
            problems.append(SProblem(where, f"UNIQUEID {item.after} is not a child of {parent.path_id}"))
    return problems + _spec_problems(where, item.widget, index.m_old, templates)


def _check_new_file(index: CGuiIndex, where: str, item: SNewFile, templates: set[str]) -> list[SProblem]:
    problems: list[SProblem] = []
    stem = item.file.rsplit("/", 1)[-1].rsplit(".", 1)[0]
    kind = item.file.rsplit(".", 1)[-1]
    if (
        not item.file.startswith(MENU_FOLDER)
        or "/" in item.file[len(MENU_FOLDER) :]
        or kind not in ("dlg", "tpl")
        or any(part in item.file for part in ("\\", ":", ".."))  # a path that leaves the folder on Windows
    ):
        return [SProblem(where, f"{item.file} is not a .dlg or .tpl directly in {MENU_FOLDER}")]
    if item.file in index.m_old.m_entries:
        problems.append(SProblem(where, f"the game already has {item.file}: change it, do not replace it"))
    if item.widget.path_id.lower() != stem.lower():
        problems.append(SProblem(where, f"the name {item.widget.path_id} is not the file name {stem}"))
    if kind == "tpl":
        problems += _template_problems(where, item, index)
    else:
        problems += _dialog_problems(where, item, index)
    return problems + _spec_problems(where, item.widget, index.m_old, templates)


def _template_problems(where: str, item: SNewFile, index: CGuiIndex) -> list[SProblem]:
    problems = []
    if item.widget.kind != "TEMPLATE" or item.widget.children or item.widget.events:
        problems.append(SProblem(where, "a template is a TEMPLATE without children and without events"))
    if item.widget.path_id in index.m_template_names:
        problems.append(SProblem(where, f"the game has a template named {item.widget.path_id}"))
    if item.pool:
        problems.append(SProblem(where, "a template goes into the template pool by itself: it has no pool group"))
    return problems


def _dialog_problems(where: str, item: SNewFile, index: CGuiIndex) -> list[SProblem]:
    problems = []
    if item.widget.kind != "FRAME":
        problems.append(SProblem(where, "a dialog is a FRAME"))
    if item.widget.path_id in index.m_frame_names or any(item.widget.path_id in n for n in index.m_pools.values()):
        problems.append(SProblem(where, f"the game has a dialog named {item.widget.path_id}"))
    if item.pool not in index.m_pools:
        problems.append(SProblem(where, f"pool group {item.pool!r} is not one of {', '.join(index.m_pools)}"))
    return problems


def check_edit(edit: SGuiEdit, old: COldGui, index: CGuiIndex | None = None) -> list[SProblem]:
    """Every rule the edit breaks, in the edit's own order; an empty list means it may be written."""
    index = index or CGuiIndex(old)
    new_names = [n.file for n in edit.new_files]
    problems = [
        SProblem("new_files", f"{name} is written twice")
        for name in dict.fromkeys(new_names)
        if new_names.count(name) > 1
    ]
    templates = index.m_template_names | {n.widget.path_id for n in edit.new_files if n.file.endswith(".tpl")}
    for i, change in enumerate(edit.changes):
        problems += _check_change(index, f"changes[{i}]", change)
    for i, hiding in enumerate(edit.hidden):
        problems += _check_hiding(index, f"hidden[{i}]", hiding)
    for i, addition in enumerate(edit.additions):
        problems += _check_addition(index, f"additions[{i}]", addition, templates)
    for i, new_file in enumerate(edit.new_files):
        problems += _check_new_file(index, f"new_files[{i}]", new_file, templates)
    names = {n.file for n in edit.new_files}
    problems += [
        SProblem(where, f"{item.file} is a new file of this edit: put the change into its widget")
        for where, item in [
            *((f"changes[{i}]", c) for i, c in enumerate(edit.changes)),
            *((f"additions[{i}]", a) for i, a in enumerate(edit.additions)),
            *((f"hidden[{i}]", h) for i, h in enumerate(edit.hidden)),
        ]
        if item.file in names
    ]
    return problems + _new_ids(edit, index) + _slot_problems(edit, index)

"""The focus checks over a new widget file, no Qt, used as a save rule (``features.UI_SAVE_RULES``).

Navigation: a file that takes input (declares an event or an action) and holds no Focus component cannot be reached by the pad
[I]; the text focus needs no component. Request: a binding that writes a widget's own ``RequestFocus`` (InteractiveWidget's, the
action that gives a text field the keyboard) must follow the widget being shown: its source is the widget's own ``Visible`` or
one shared with the binding into that ``Visible`` [I]. Other classes' RequestFocus ids are not checked. docs/ui/117/input.md.
"""

from __future__ import annotations

from ..formats import phoenixedit, phoenixfields, phoenixread
from ..infra.i18n import tr
from . import bindings

FOCUS_TEMPLATE = "9c262e49-4a0e-49a5-8630-64037274cd92"
REQUEST_FOCUS = 0x3EAAA3EE  # InteractiveWidget.RequestFocus, the action that gives a text field the keyboard
VISIBLE = phoenixedit.BUILTIN["Visible"]
CUSTOM_PROPERTY, COMPONENT = "1294a820", "51a18126"
INPUT_KINDS = tuple(phoenixedit.PROPERTY_TYPES[kind] for kind in ("event", "action"))


def takes_input(root: dict) -> bool:
    """Whether the file declares an event or an action property."""
    return any(
        node.get("schema_type") == CUSTOM_PROPERTY and phoenixfields.get(node, "PropertyType") in INPUT_KINDS
        for node in phoenixedit.walk(root)
    )


def has_focus(root: dict) -> bool:
    """Whether the file holds a Focus component."""
    return any(
        node.get("schema_type") == COMPONENT and phoenixfields.get(node, "ComponentTemplate") == FOCUS_TEMPLATE
        for node in phoenixedit.walk(root)
    )


def _same_widget(end: bindings.SEnd, other: bindings.SEnd) -> bool:
    return end.kind == "path" and other.kind == "path" and end.steps == other.steps


def _source_key(end: bindings.SEnd) -> tuple:
    return (end.kind, tuple(end.steps), tuple(end.ids), end.field)


def unshown_requests(root: dict) -> int:
    """How many bindings write a widget's own RequestFocus with nothing tying them to that widget being shown."""
    graph = bindings.read(root)
    count = 0
    for binding in graph.bindings:
        for target in binding.targets:
            if target.kind != "path" or target.ids != [REQUEST_FOCUS]:
                continue
            visible = [
                end
                for each in graph.bindings
                for end in each.targets
                if _same_widget(end, target) and end.ids == [VISIBLE]
            ]
            own = any(end.ids == [VISIBLE] and _same_widget(end, target) for end in binding.sources)
            keys = {_source_key(end) for end in binding.sources}
            shared = any(
                _source_key(source) in keys
                for each in graph.bindings
                if any(end in visible for end in each.targets)
                for source in each.sources
            )
            count += 0 if own or shared else 1
    return count


def problems(root: dict) -> list[str]:
    """The lines that say what is wrong with the file, or none."""
    found = [tr("ui.focus_missing")] if takes_input(root) and not has_focus(root) else []
    return [*found, tr("ui.focus_not_shown")] if unshown_requests(root) else found


def run(files, data: bytes) -> list[str]:
    """The save rule: ``problems`` over the bytes of a new file."""
    return problems(phoenixread.load(data, files.m_schema).m_root)

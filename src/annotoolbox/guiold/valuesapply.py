"""A fill plan's values written into a copy of a dialog, before it is placed; components become part of the copy.

``apply(files, dialog, fills)`` is the entry: it returns the new dialog and the fills whose window the dialog lacks.
The placing needs no knowledge of the plans: a value is a property of a widget.
"""

from __future__ import annotations

import copy
from collections import Counter

from .files import COldGui
from .gui2070 import SWidget
from .values import CLiteralText, SFill


def _merge_instance(files: COldGui, widget: SWidget, seen: tuple[int, ...]) -> None:
    """An ``INSTANCE`` with its component's properties and children made its own, as the placing reads them
    (its own properties win; the component's children come first)."""
    ref = str(files.templates().effective(widget).get("STRUCTTEMPLATEREF") or "").strip()
    component = files.components().get(int(ref)) if widget.kind == "INSTANCE" and ref.lstrip("-").isdigit() else None
    if component is not None and int(ref) not in seen:
        own = files.templates().effective(widget)
        base = files.templates().effective(component)
        merged = dict(base)
        for name, value in own.items():
            merged[name] = (
                {**base[name], **value} if isinstance(value, dict) and isinstance(base.get(name), dict) else value
            )
        merged["STRUCTTEMPLATEREF"] = ""
        widget.props, widget.templates = merged, []
        widget.children = [copy.deepcopy(child) for child in component.children] + widget.children
        seen = (*seen, int(ref))
    for child in widget.children:
        _merge_instance(files, child, seen)


def expanded(files: COldGui, dialog: SWidget) -> SWidget:
    """A copy of a dialog whose instances hold their components' windows."""
    tree = copy.deepcopy(dialog)
    _merge_instance(files, tree, ())
    return tree


def child_keys(children: list[SWidget]) -> list[str]:
    """Each child's address in its parent, ``NAME#n`` with n counting that name from 1 (the reference sheet's keys)."""
    seen: Counter[str] = Counter()
    keys = []
    for child in children:
        seen[child.path_id] += 1
        keys.append(f"{child.path_id}#{seen[child.path_id]}")
    return keys


def ordered(children: list[SWidget], wanted: list[str]) -> list[SWidget]:
    """``children`` with those named in ``wanted`` (``child_keys``) in that order, each name's children standing in
    the places the named ones held; the others keep their place."""
    keys = child_keys(children)
    chosen = [key for key in dict.fromkeys(wanted) if key in keys]
    by_key = dict(zip(keys, children, strict=True))
    slots = [index for index, key in enumerate(keys) if key in chosen]
    out = list(children)
    for slot, key in zip(slots, chosen, strict=True):
        out[slot] = by_key[key]
    return out


def _find(tree: SWidget, window: str) -> list[SWidget]:
    found: list[SWidget] = []
    whole: list[SWidget] = []

    def walk(widget: SWidget, path: str) -> None:
        if path == window:
            whole.append(widget)
        if path == window or path.endswith("/" + window):
            found.append(widget)
        for child in widget.children:
            walk(child, f"{path}/{child.path_id}")

    walk(tree, tree.path_id)
    return whole or found  # a window named by its whole path (the sheet's) is that one, not a longer path ending so


def _own_dict(widget: SWidget, name: str) -> dict:
    value = widget.props.get(name)
    out = dict(value) if isinstance(value, dict) else {}
    widget.props[name] = out
    return out


def _write(files: COldGui, widget: SWidget, fill: SFill) -> None:
    value = fill.value
    if fill.prop == "VISIBLE":
        widget.props["VISIBLE"] = "1" if value else "0"
        widget.props.pop("HIDDEN", None)
    elif fill.prop == "TEXT":
        widget.props["TEXT"] = CLiteralText(str(value))
        _own_dict(widget, "TEXTSETTING")["TEXTGUID"] = ""
    elif fill.prop == "TEXTGUID":
        widget.props["TEXT"] = ""
        _own_dict(widget, "TEXTSETTING")["TEXTGUID"] = str(value) if value else "-1"
    elif fill.prop == "TEXTCOLOR":  # a label's colour sits in its text setting
        _own_dict(widget, "TEXTSETTING")["TEXTCOLOR"] = str(value)
    elif fill.prop == "TEMPLATE":
        widget.templates = [str(value)]
    elif fill.prop == "STATE":
        widget.props["FILLSTATE"] = str(value)
    elif fill.prop in ("LEFT", "TOP", "WIDTH", "HEIGHT"):
        _own_dict(widget, "EXTENT")[fill.prop] = str(value)
    elif fill.prop == "CARD":
        picked = [child for child in widget.children if child.path_id == value]
        widget.children = picked or widget.children
        for card in picked:  # the layout shows the card it holds, whatever the file stores for it
            card.props["VISIBLE"] = "1"
        widget.props["PAGEFROM"] = "fill"  # the page is the fill's, not its button group's (``scene._follow_groups``)
    elif fill.prop == "PAGE":  # the card first, the others hidden; every card stays placed for a reader
        widget.children = sorted(widget.children, key=lambda child: child.path_id != value)
        for index, card in enumerate(widget.children):
            card.props["VISIBLE"] = "1" if index == 0 else "0"
        widget.props["PAGEFROM"] = "fill"
    elif fill.prop == "ORDER":
        widget.children = ordered(
            widget.children, [str(key) for key in value] if isinstance(value, list | tuple) else []
        )
    else:  # ICONGUID, ALPHA, BACKGROUND, SCROLLX, SCROLLY: the property itself
        widget.props[fill.prop] = str(value)


def apply(files: COldGui, dialog: SWidget, fills: list[SFill]) -> tuple[SWidget, list[SFill]]:
    """The dialog with ``fills`` written, and those naming no window of it (or more than one)."""
    return apply_expanded(files, expanded(files, dialog), fills)


def apply_expanded(files: COldGui, tree: SWidget, fills: list[SFill]) -> tuple[SWidget, list[SFill]]:
    """``tree`` (an ``expanded`` dialog, written into) with ``fills`` written, and those naming no window of it."""
    missed = []
    for fill in fills:
        found = _find(tree, fill.window)
        if len(found) != 1:
            missed.append(fill)
        elif fill.value is not None:
            _write(files, found[0], fill)
    return tree, missed

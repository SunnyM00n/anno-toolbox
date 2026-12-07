"""The keyboard of a placed dialog of 2070's interface: the focus walk and which button a key presses.

Start at ``tab_order`` and ``step`` (the Tab key's walk) and ``key_button`` (Return and Escape). The names are the
dialogs' [F]: ``TABSTOP`` and ``TABINDEX`` on a widget, ``ACCEPTBUTTON`` and ``CANCELBUTTON`` on a frame (a window id),
``BUTTON_CHECKENTER`` and ``BUTTON_CHECKESCAPE`` on a button. The walk is the game's [E, 2026-12-06]; which button
a key presses is [I] (docs/ui/old-gui-engine.md, "O6: what is built").
"""

from __future__ import annotations

from collections.abc import Callable

from ..sources.assetdb import decimal
from .gui2070 import is_on
from .placing import SNode

RETURN, ESCAPE, TAB, SPACE = "Return", "Escape", "Tab", "Space"
KEY_FLAGS = {RETURN: ("ACCEPTBUTTON", "BUTTON_CHECKENTER"), ESCAPE: ("CANCELBUTTON", "BUTTON_CHECKESCAPE")}


def tab_order(root: SNode, is_shown: Callable[[SNode], bool]) -> list[SNode]:
    """The widgets Tab visits [E: docs/ui/old-gui-engine.md, "O6: what is built"]: from the root, inside each parent the
    children by ``TABINDEX`` then ``ZORDER``, depth first; a shown widget with ``TABSTOP`` is a stop (its children are
    not searched), a hidden one hides its subtree. Enabled is not tested. Shift+Tab is this list reversed."""
    stops: list[SNode] = []

    def visit(parent: SNode) -> None:
        children = sorted(
            parent.children,
            key=lambda node: (decimal(node.props.get("TABINDEX"), 0.0), decimal(node.props.get("ZORDER"), 0.0)),
        )
        for child in children:
            if not is_shown(child):
                continue
            if is_on(child.props, "TABSTOP"):
                stops.append(child)
            else:
                visit(child)

    visit(root)
    return stops


def step(order: list[SNode], current: SNode | None, is_backwards: bool = False) -> SNode | None:
    """The widget Tab (Shift+Tab backwards) moves the focus to from ``current``, round the ring [E]; the first (last)
    one when nothing has it."""
    if not order:
        return None
    if current not in order:
        return order[-1] if is_backwards else order[0]
    return order[(order.index(current) + (-1 if is_backwards else 1)) % len(order)]


def _names(node: SNode, window: str) -> bool:
    uid = node.widget.uid
    return bool(window) and window in (node.widget.path_id, "" if uid is None else str(uid))


def key_button(root: SNode, key: str, is_usable: Callable[[SNode], bool]) -> SNode | None:
    """The button Return or Escape presses: the one the frame's ``ACCEPTBUTTON`` / ``CANCELBUTTON`` names, else the
    first usable button with ``BUTTON_CHECKENTER`` / ``BUTTON_CHECKESCAPE`` on [I: which of the two wins]."""
    if key not in KEY_FLAGS:
        return None
    frame_property, button_flag = KEY_FLAGS[key]
    window = str(root.props.get(frame_property) or "").strip()
    buttons = [node for node in root.walk() if node.kind == "BUTTON" and is_usable(node)]
    named = next((node for node in buttons if _names(node, window)), None)
    return named or next((node for node in buttons if is_on(node.props, button_flag)), None)

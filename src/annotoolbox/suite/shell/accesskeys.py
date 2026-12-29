"""Access keys (``&x``): the titles of a menu, a ribbon or a button row given a key each, none twice (the Toolbox's
windows share these rules)."""

from __future__ import annotations

from collections.abc import Iterable

from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMenu


def access_letters(texts: Iterable[str]) -> str:
    """The access keys (``&x``) the texts carry, in lower case."""
    found = []
    for text in texts:
        plain = text.replace("&&", "")  # an escaped ampersand is no key
        found += [plain[i + 1].lower() for i in range(len(plain) - 1) if plain[i] == "&"]
    return "".join(found)


def access_keys(titles: Iterable[str], avoid: str = "") -> list[str]:
    """The titles with an access key each, no key given twice: a title that has one (``&x``) keeps it, the others take
    the first letter or digit not taken yet (the first of a word first), none of the letters ``avoid``."""
    texts = list(titles)
    taken = set(access_letters(texts)) | set(avoid.lower())
    out = []
    for text in texts:
        if "&" in text.replace("&&", ""):
            out.append(text)
            continue
        starts = [
            i for i, character in enumerate(text) if character.isalnum() and (i == 0 or not text[i - 1].isalnum())
        ]
        order = starts + [i for i, character in enumerate(text) if character.isalnum() and i not in starts]
        key_index = next((i for i in order if text[i].lower() not in taken), None)
        if key_index is None:
            out.append(text)
            continue
        taken.add(text[key_index].lower())
        out.append(f"{text[:key_index]}&{text[key_index:]}")
    return out


def assign_access_keys(actions: Iterable[QAction], shown_together: Iterable[list[QAction]], avoid: str = "") -> None:
    """Give the actions without an access key one that no other action of a list they are shown in carries (a page of
    buttons, a menu), and none of the letters ``avoid``; an action that has one keeps it."""
    groups = [list(group) for group in shown_together]
    for action in actions:
        if "&" in action.text().replace("&&", ""):
            continue
        away = avoid + "".join(
            access_letters(other.text() for other in group if other is not action)
            for group in groups
            if action in group
        )
        action.setText(access_keys([action.text()], away)[0])


def menu_groups(menu) -> list[list[QAction]]:
    """The entries of a menu or menu bar and, below them, of each submenu: the lists whose keys must differ."""
    entries = [action for action in menu.actions() if not action.isSeparator()]
    out = [entries]
    for action in entries:
        if action.menu() is not None:
            out += menu_groups(action.menu())
    return out


def add_docks(menu: QMenu, docks: Iterable) -> None:
    """The docks' show/hide actions in ``menu``, each title with an access key of its own."""
    actions = [dock.toggleViewAction() for dock in docks]
    for action, text in zip(actions, access_keys(dock_action.text() for dock_action in actions), strict=True):
        action.setText(text)
        menu.addAction(action)

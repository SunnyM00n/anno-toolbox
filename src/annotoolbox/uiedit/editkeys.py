"""The UI editor's keyboard model (Qt): the selected element moved by the arrow keys, the next and the previous
sibling by Tab, elements copied, cut and pasted, a file gone to by its name, every file with edits kept at once.

``install(window)`` wires the preview's keys; ``add_actions(window, edit_menu, file_menu)`` makes the menu entries
(the element keys act only while the canvas or the Outline has the focus, so a text field keeps its own).
docs/apps/ui-editor.md, "Keys".
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence

from ..formats import phoenixedit
from ..infra.i18n import tr, trn
from ..suite import windowkit
from ..uicore.framepick import SSelection
from ..uiengine import elements, fields, groupcopy, layout, uifiles
from . import designselect, pickers

PASTE_OFFSET = 10.0  # a pasted copy stands this far right and down of its original [I]


@dataclass
class SClip:
    """What Copy holds: an element's object as it was, the decoder of the file it came from, its name and the group
    templates its group instances show (by GUID, as they were)."""

    node: dict
    decoder: object
    name: str
    kind: str
    groups: dict[str, dict]


def install(window) -> None:
    """The preview's keys: the arrows move the selected element, Tab goes to its next sibling."""
    window.m_clip = None  # the element copied last (``SClip``)
    window.preview.nudged.connect(lambda dx, dy: nudge(window, dx, dy))
    window.preview.sibling_asked.connect(lambda by: step_sibling(window, by))


def _scoped(window, action: QAction) -> QAction:
    """Make a menu entry's key act only with the focus in the canvas or the Outline (the entry itself always works)."""
    action.setShortcutContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
    for widget in (window.preview, window.element_tree):
        widget.addAction(action)
    return action


def add_actions(window, edit_menu, file_menu) -> list[QAction]:
    """Edit > Copy, Cut, Paste (elements), File > Go to file and Save all; Duplicate and Remove get the same focus
    rule. The new entries are returned, for their access keys."""
    made = [
        _scoped(
            window, edit_menu.addAction(tr("ui.copy_element"), lambda: copy(window), QKeySequence.StandardKey.Copy)
        ),
        _scoped(window, edit_menu.addAction(tr("ui.cut_element"), lambda: cut(window), QKeySequence.StandardKey.Cut)),
        _scoped(
            window, edit_menu.addAction(tr("ui.paste_element"), lambda: paste(window), QKeySequence.StandardKey.Paste)
        ),
        file_menu.addAction(tr("ui.go_to_file"), lambda: go_to_file(window), QKeySequence(windowkit.GO_TO_KEY)),
        file_menu.addAction(tr("ui.save_all"), lambda: save_all(window), QKeySequence("Ctrl+Shift+S")),
    ]
    for action in (window.duplicate_action, window.remove_action):
        _scoped(window, action)
    return made


def nudge(window, delta_x: float, delta_y: float) -> None:
    """Move the selected element by units of its parent (the file it stands in takes the edit)."""
    element = window.m_selected
    if element is None or element.kind == "template" or not phoenixedit.has_field(element.node, "Position"):
        return
    node = element.node

    def move(doc) -> None:  # read when it is made: presses that waited for a layout add up
        x, y, z = layout.vector(fields.get(node, "Position"), (0.0, 0.0, 0.0))
        doc.move(node, (x + delta_x, y + delta_y, z))

    window._edit(move)


def step_sibling(window, by: int) -> None:
    """Select the next (1) or previous (-1) element beside the selected one, round the ends; with nothing selected,
    the first element of the level."""
    selected, top = window.m_selected, designselect.edited_top(window)
    if top is None:
        return
    beside = [
        child for child in (selected.parent.children if selected and selected.parent else top.children) if child.guid
    ]
    if not beside:
        return
    at = next(
        (index for index, child in enumerate(beside) if selected is not None and child.node is selected.node), None
    )
    chosen = beside[(at + by) % len(beside)] if at is not None else beside[0 if by > 0 else -1]
    level = window.m_selection.level
    designselect.apply(window, SSelection(level, (*level, (chosen.guid, None))))


def copy(window) -> bool:
    """Hold the selected element for Paste; whether there was one."""
    element, doc = window.m_selected, designselect.edited_doc(window)
    if element is None or doc is None or element.kind == "template":
        window.statusBar().showMessage(tr("ui.select_element_preview_list_first"))
        return False
    held = phoenixedit.clone_object(element.node, is_fresh=False, salt="")
    window.m_clip = SClip(held, doc.m_decoder, element.name, element.kind, groupcopy.held(doc.m_root, element.node))
    window.statusBar().showMessage(tr("ui.copied_element", name=element.name), 4000)
    return True


def cut(window) -> None:
    """Copy the selected element and remove it (one undo step; the bindings that name it go with it)."""
    if copy(window):
        window.remove()


def paste(window) -> None:
    """Add a copy of the element held, with a new GUID, into the file the selection stands in: beside the selected
    element (in its group), else at the file's top; a little right and down of its original, and selected."""
    clip, doc, top = window.m_clip, designselect.edited_doc(window), designselect.edited_top(window)
    if clip is None or doc is None or top is None or doc.kind not in uifiles.EDITABLE:
        window.statusBar().showMessage(tr("ui.nothing_to_paste"))
        return
    node = doc.clone_fresh(clip.node, "paste")
    templates = groupcopy.renew(doc, node, clip.groups)  # a group instance gets a template of its own
    try:
        if clip.decoder is not doc.m_decoder:
            for item in (node, *templates):
                phoenixedit.adopt(doc.m_decoder, clip.decoder, item)
    except ValueError as error:  # stored in another layout version than this file's
        window.statusBar().showMessage(tr("ui.paste_not_made", name=clip.name, error=error))
        return
    doc.drop_foreign_refs([node, *templates], clip.decoder.m_root)  # values naming the source file's instances
    selected = window.m_selected
    parent = selected.parent if selected is not None and selected.parent is not None else top
    if phoenixedit.has_field(node, "Position"):
        x, y, z = layout.vector(fields.get(node, "Position"), (0.0, 0.0, 0.0))
        fields.set_value(node, "Position", (x + PASTE_OFFSET, y + PASTE_OFFSET, z))
    guid, level = elements.SElement(node, clip.kind).guid, window.m_selection.level

    def add(edited) -> None:
        edited.refuse_cycles(node, *templates)  # before the selection moves to a copy that is not made
        window.m_selection = SSelection(level, (*level, (guid, None)))  # the copy is the selection
        edited.add_instance(parent, node, clip.name, templates)

    window._edit(add, doc)
    window.statusBar().showMessage(tr("ui.pasted_element", name=clip.name), 4000)


def go_to_file(window) -> None:
    """Ctrl+P: a scene or a widget file chosen by its name from a list with a search, and opened."""
    if window.game is None:
        return
    files, kinds = window.game.m_files, tuple(sorted(uifiles.EDITABLE))

    def rows(text: str) -> list[tuple[str, object]]:
        return [(name if name == key else f"{name}  ({key})", key) for name, key in pickers.entries(files, kinds, text)]

    key = windowkit.go_to(window, tr("ui.go_to_file").rstrip("…"), rows, tr("ui.filter_name_guid"))
    if key:
        window.open_file(key)


def save_all(window) -> bool:
    """Keep every open file that has edits in the project; False when one could not be written."""
    dirty = [doc for doc in window.m_docs.values() if doc.dirty]
    is_kept = all(window._keep(doc) for doc in dirty)  # stops at the first that cannot be written: it said why
    if dirty:
        designselect.show_marks(window)
        window.statusBar().showMessage(trn("ui.files_kept", len(dirty)) if is_kept else tr("ui.files_not_all_kept"))
    return is_kept

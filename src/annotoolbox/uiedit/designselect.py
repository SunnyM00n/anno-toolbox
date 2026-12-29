"""The UI editor's selection across files (Qt): the window's ``SSelection`` shown in the preview, the Outline, the
Inspector and the binding graph, the breadcrumb of the entered widget files, and the document an edit goes to.

``install(window)`` builds the breadcrumb and the Inspector's note; ``apply(window, selection)`` is the one way the
selection changes, ``refresh`` shows it again after a file changed. The pick itself is ``uiengine.designpick``.
docs/apps/ui-editor.md, "Selecting in the preview".
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QToolButton, QTreeWidgetItem, QVBoxLayout, QWidget

from ..formats import phoenixfields
from ..infra.i18n import tr, trn
from ..suite.widgets import windowkit
from ..uicore.framepick import SSelection
from ..uiengine import bindings, constructor, designpick, elements, inspectdata, library, uidoc
from . import badgeview, contractdock, flowmode, gamedataview, inputsection, modelpage

ROLE = Qt.ItemDataRole.UserRole
PATH_ROLE = Qt.ItemDataRole.UserRole + 1  # an Outline item's path: the GUIDs from the open file down
FILLED_ROLE = Qt.ItemDataRole.UserRole + 2  # a container's item whose placed file is listed under it


def _stacked(*parts: QWidget) -> QWidget:
    page = QWidget()
    column = QVBoxLayout(page)
    column.setContentsMargins(0, 0, 0, 0)
    column.setSpacing(0)
    for part in parts:
        column.addWidget(part, 0 if part is not parts[-1] else 1)
    return page


def install(window) -> None:
    """The breadcrumb above the preview (``window.canvas_page``) and the note above the Inspector's rows
    (``window.props_page``); the window's selection starts empty."""
    window.m_selection = SSelection()
    window.m_edited = None  # (file key, its element tree): the file the selection stands in
    window.m_unkeyed = None  # an element without a GUID picked in the Outline: no path names it
    window.m_entered = set()  # the keys of the widget files opened by entering them from the open file
    window.m_outline = {}  # the Outline's rows by the GUIDs from the open file down
    window.m_mark_followers = []  # called after the files' unsaved marks were shown (the document tabs)
    window.crumb_bar = QWidget()
    row = QHBoxLayout(window.crumb_bar)
    row.setContentsMargins(4, 2, 4, 2)
    row.setSpacing(2)
    window.crumb_bar.hide()
    window.canvas_page = _stacked(window.crumb_bar, window.preview)
    window.owner_note = QLabel()
    window.owner_note.setObjectName("note")
    window.owner_note.setWordWrap(True)
    window.owner_note.hide()
    window.props_filter = QLineEdit(placeholderText=tr("ui.filter_inspector"))
    window.props_filter.setClearButtonEnabled(True)
    window.props_filter.setAccessibleName(tr("ui.filter_inspector"))
    window.props_said = QLabel()  # why a typed value was not taken
    window.props_said.setObjectName("note")
    window.props_said.setWordWrap(True)
    window.props_said.hide()
    window.m_game_copies = None  # the game's own files, for the Inspector's changed mark (``CGameCopies``)
    window.props_page = _stacked(window.owner_note, window.props_filter, window.props_said, window.props)


def reset(window) -> None:
    """Another file or game is shown: nothing is selected or entered."""
    window.m_selection, window.m_edited, window.m_unkeyed, window.m_selected = SSelection(), None, None, None
    window.m_entered.clear()


def apply(window, selection: SSelection) -> None:
    """Select: the preview, the Outline, the Inspector, the bindings and the breadcrumb follow; nothing is laid out."""
    window.m_selection, window.m_unkeyed = selection, None
    refresh(window)


def pick_element(window, element: elements.SElement | None) -> None:
    """Select an element of the open file (None or the file itself: nothing)."""
    path = designpick.own_path(element) if element is not None else None
    apply(window, SSelection((), path))
    if path is None and element is not None and element.kind != "template":
        window.m_unkeyed = element
        refresh(window)


def pick_node(window, node_id: int) -> None:
    """Select the element of the open file whose box the frame keys by ``node_id`` (a comparison's row)."""
    element = elements.by_node_id(window.m_top, node_id)
    if element is not None:
        pick_element(window, element)


def pick_item(window, item: QTreeWidgetItem | None) -> None:
    """The Outline's current row changed: its element is selected, its file entered where it lies in a placed one."""
    path = item.data(0, PATH_ROLE) if item is not None else None
    if path:
        guids = tuple(guid for guid, _index in path)  # a list's item: the copy the frame shows first
        shown = (area.path for area in window.preview.m_pick.m_areas.order)
        path = next((found for found in shown if tuple(guid for guid, _index in found) == guids), path)
        apply(window, SSelection(path[:-1], path))
    else:
        pick_element(window, item.data(0, ROLE) if item is not None else None)


def own_element(window, path) -> elements.SElement | None:
    """The element of the open file a path of one step names (what a drag in the preview moves)."""
    return elements.by_guid(window.m_top, path[0][0]) if path and len(path) == 1 and window.m_top else None


def refresh(window) -> None:
    """Find the selection in the files as they are now and show it everywhere (an edit may have removed it)."""
    if window.doc is None or window.m_top is None or window.game is None:
        return
    files = window.game.m_files
    found = designpick.resolve(files, window.doc.m_key, window.m_top, window.m_selection)
    if found is None:  # the container that was entered is gone
        window.m_selection = SSelection()
        found = (window.doc.m_key, window.m_top, None)
    key, top, element = found
    if element is None and window.m_selection.path is not None:
        window.m_selection = SSelection(window.m_selection.level)
    if element is None and window.m_unkeyed is not None and key == window.doc.m_key:
        element = elements.find(top, window.m_unkeyed.node)
    window.m_edited, window.m_selected = (key, top), element
    if key != window.doc.m_key and key not in window.m_docs:
        _open_entered(window, key)
    window.preview.select(window.m_selection)
    _follow_outline(window)
    _show_inspector(window)
    window._show_graph()
    contractdock.show(window)
    modelpage.refresh(window)
    show_marks(window)


def frame_shown(window) -> None:
    """A new frame: the preview takes its areas; the selection's path finds its element in them again."""
    window.preview.m_pick.set_areas(designpick.areas(window.m_frame, window.m_top))
    window.preview.m_clicks.m_markers = inputsection.markers_of(window)
    window.preview.m_badges.set_marks(badgeview.marks_of(window, constructor.node_badges))
    window.preview.select(window.m_selection)
    if window.doc is None or window.m_edited is None or window.m_selected is None:
        return
    now = [line.text for line in inputsection.lines_of(window, *graph_of(window))]
    is_typing = window.props.state() == window.props.State.EditingState  # an open editor is left alone
    if now != getattr(window, "m_input_lines", now) and not is_typing:
        _show_inspector(window)  # the new frame answers "Takes clicks?" otherwise


# the document an edit goes to


def edited_doc(window) -> uidoc.CUiDoc | None:
    """The document of the file the selection stands in: the open one, or the entered widget file's once it is
    decoded (None until then)."""
    if window.doc is None or window.m_edited is None or window.m_edited[0] == window.doc.m_key:
        return window.doc
    return window.m_docs.get(window.m_edited[0])


def edited_top(window) -> elements.SElement | None:
    """The element tree of the file the selection stands in."""
    return window.m_edited[1] if window.m_edited is not None else window.m_top


def docs_in_view(window) -> list[uidoc.CUiDoc]:
    """What Save keeps: the open file, and the entered widget files that hold edits."""
    entered = [window.m_docs[key] for key in sorted(window.m_entered) if key in window.m_docs]
    return [window.doc, *(doc for doc in entered if doc.dirty and doc is not window.doc)]


def _open_entered(window, key: str) -> None:
    """Decode the entered widget file as a document of its own, off the window's thread: its edits need one."""
    game = window.game
    window.m_entered.add(key)

    def decoded(doc) -> None:
        if game is not window.game or key in window.m_docs:
            return
        if isinstance(doc, Exception):
            window.statusBar().showMessage(tr("ui.key_not_decode_error", key=key, error=doc))
            return
        window._when_idle(lambda: (window._adopt(key, doc), refresh(window)))

    window.m_background.run(window._decode_job(key), decoded, window.m_is_layout_synchronous)


# the followers


def fill_outline(window) -> None:
    """The Outline filled with the open file's elements, each row under its path; the rows of the entered files come
    back with the selection (``refresh``)."""
    tree = window.element_tree
    tree.blockSignals(True)
    tree.clear()
    window.m_outline = {}
    _add_rows(window, tree, window.m_top, (), is_placed=False)
    tree.expandToDepth(1)
    tree.blockSignals(False)


def _add_rows(window, parent, element: elements.SElement, above: tuple, is_placed: bool) -> None:
    """One element's row and its children's; ``above``: the GUIDs of the placing instances, ``is_placed``: a row
    of a placed file, greyed until its file is entered."""
    placed = window.game.m_files.title(element.template) if element.kind == "container" and element.template else ""
    item = QTreeWidgetItem(parent, [element.name, element.kind + (f" -> {placed}" if placed else "")])
    item.setData(0, ROLE, element)
    path = (*above, element.guid) if element.guid and element.kind != "template" else None
    if path is not None:
        item.setData(0, PATH_ROLE, tuple((guid, None) for guid in path))
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)  # F2 renames (``renamed``)
        window.m_outline[path] = item
    if is_placed or not phoenixfields.get(element.node, "Visible", True):
        item.setForeground(0, window.palette().placeholderText())
    for child in element.children:
        _add_rows(window, item, child, above, is_placed)


def _follow_outline(window) -> None:
    """Make the selection the Outline's current row without building the tree again: the files on the way are
    listed under their containers, the row is expanded to and scrolled into view."""
    tree, selection = window.element_tree, window.m_selection
    way = selection.path or selection.level
    guids = tuple(guid for guid, _index in way)
    tree.blockSignals(True)
    for depth in range(1, len(selection.level) + 1):
        holder = window.m_outline.get(guids[:depth])
        if holder is not None:
            holder.setExpanded(True)
        if holder is not None and not holder.data(0, FILLED_ROLE):
            placed = designpick.resolve(window.game.m_files, window.doc.m_key, window.m_top, SSelection(way[:depth]))
            holder.setData(0, FILLED_ROLE, True)
            for child in placed[1].children if placed is not None else ():
                _add_rows(window, holder, child, guids[:depth], is_placed=True)
    entered = tuple(guid for guid, _index in selection.level)
    palette = window.palette()
    for path, item in window.m_outline.items():
        if len(path) > 1 and phoenixfields.get(item.data(0, ROLE).node, "Visible", True):
            is_entered = path[:-1] == entered[: len(path) - 1]
            item.setForeground(0, palette.text() if is_entered else palette.placeholderText())
    item = window.m_outline.get(guids) if selection.path else None
    tree.setCurrentItem(item)
    if item is not None:
        tree.scrollToItem(item)  # expands the rows above it
    tree.blockSignals(False)


def rename_selected(window) -> None:
    """Start editing the selected element's name in the Outline (F2 in the preview)."""
    item = window.element_tree.currentItem()
    if item is not None and item.data(0, PATH_ROLE):
        window.show_dock("Outline")
        window.element_tree.editItem(item, 0)


def renamed(window, item: QTreeWidgetItem, column: int) -> None:
    """A row of the Outline was typed over: the selected element of the file being edited takes the name; any other
    row (another column, a row of a file not entered, an empty name) goes back to what it showed."""
    element, tree = item.data(0, ROLE), window.element_tree
    if element is None or tree.signalsBlocked():
        return
    name, doc = item.text(0).strip(), edited_doc(window)
    selected = window.m_selected
    is_selected = selected is not None and element.node is selected.node and doc is not None
    if column == 0 and is_selected and name and name != element.name:
        window._edit(lambda edited: edited.rename(element.node, name), doc)
        return
    tree.blockSignals(True)
    item.setText(0, element.name)
    placed = window.game.m_files.title(element.template) if element.kind == "container" and element.template else ""
    item.setText(1, element.kind + (f" -> {placed}" if placed else ""))
    tree.blockSignals(False)


def _show_inspector(window) -> None:
    """The Inspector on the selected element (else the entered file itself), under a note that names the widget
    file an edit changes and how many places use it."""
    key, top = window.m_edited
    element, files = window.m_selected, window.game.m_files
    is_own = key == window.doc.m_key
    node = (element or top).node if is_own or key in window.m_docs else None  # an entered file still being decoded
    if window.m_game_copies is None or window.m_game_copies.m_files is not files:
        window.m_game_copies = inspectdata.CGameCopies(files)
    window.props.m_game_node = _game_node(window, key, element) if node is not None else None
    say_inspector(window, "")
    window.props.show_node(node, element.kind if element else "template", window.m_namer)
    window.props.show_origins(gamedataview.origin_rows(window, element if is_own else None))
    window.props.show_bindings(_binding_rows(window, element) if node is not None else [])
    lines = inputsection.lines_of(window, *graph_of(window)) if node is not None else []
    window.m_input_lines = [line.text for line in lines]  # (``frame_shown`` shows them again when they change)
    window.props.show_lines(tr("ui.section_visibility"), lines)
    users = len(files.m_users.get(key, ()))
    name = files.title(key)
    note = trn("ui.in_widget_file_used_places", users, name=name) if users else tr("ui.in_widget_file", name=name)
    window.owner_note.setText("" if is_own else note)
    window.owner_note.setVisible(not is_own)


def _game_node(window, key: str, element) -> dict | None:
    """The game's copy of the shown object, for the changed mark. A file not read yet is decoded off the window's
    thread, and the Inspector is shown again when it is there (None until then)."""
    copies, game = window.m_game_copies, window.game
    if key not in copies.m_tops and key not in copies.m_asked:
        copies.m_asked.add(key)

        def read(_top) -> None:
            if game is window.game and window.doc is not None and window.m_edited and window.m_edited[0] == key:
                _show_inspector(window)

        window.m_background.run(lambda: copies.top(key), read, window.m_is_layout_synchronous)
    return copies.node(key, element) if key in copies.m_tops else None


def _binding_rows(window, element) -> list[tuple[str, str, str]]:
    """The bindings that name `element` (none for the file itself), as (operator, sources, targets)."""
    if element is None or not element.guid:
        return []
    root, describe = graph_of(window)
    return designpick.binding_rows(root, describe, element.guid)


def say_inspector(window, why: str) -> None:
    """The line over the Inspector's rows that says why a typed value was not taken ("": taken, the line goes)."""
    window.props_said.setText(why)
    window.props_said.setVisible(bool(why))


def graph_of(window) -> tuple[dict, Callable]:
    """The binding graph's source for the selection: the root of the file it stands in and how its ends are named."""
    doc, top = edited_doc(window), edited_top(window)
    if doc is None or doc is window.doc or top is None:
        return window.doc.m_root, window._describe_end
    own = library.CNamer.own(doc.m_root)
    return doc.m_root, lambda end: window.m_namer.end(end, top, own)


def show_graph(window) -> None:
    """The bindings of the file the selection stands in, only those that name the selected element unless View >
    Show all bindings is on."""
    if window.doc is None:
        return
    root, describe = graph_of(window)
    graph = bindings.read(root)
    if flowmode.show(window, root, describe, graph):
        return
    guid = None if window.all_bindings.isChecked() or window.m_selected is None else window.m_selected.guid
    shown = graph.touching(guid)
    window.graph.m_empty_text = tr("ui.no_binding_names_element") if guid else tr("ui.file_no_bindings")
    window.graph.show_graph(shown, describe)
    window.docks["Bindings"].setWindowTitle(
        tr("ui.title.bindings_shown_of_total", shown=len(shown), total=len(graph.bindings))
    )


def show_marks(window) -> None:
    """The breadcrumb from the open file to the entered one, each file with its unsaved mark; the title's mark and
    Undo and Redo follow the file being edited."""
    for follow in window.m_mark_followers:
        follow()
    if window.doc is None or window.game is None or window.m_top is None:
        window.crumb_bar.hide()
        return
    files = window.game.m_files
    row = window.crumb_bar.layout()
    while row.count():
        old = row.takeAt(0).widget()
        if old is not None:
            old.deleteLater()
    way = designpick.crumbs(files, window.doc.m_key, window.m_top, window.m_selection.level) or []
    for place, crumb in enumerate(way):
        doc = window.m_docs.get(crumb.key)
        mark = " *" if doc is not None and doc.dirty else ""
        if place:
            row.addWidget(QLabel(">"))  # i18n: ok (a separator)
        button = QToolButton()
        button.setText(f"{crumb.name or files.title(crumb.key)}{mark}")
        button.setAutoRaise(True)
        button.setToolTip(tr("ui.breadcrumb_tip", name=files.title(crumb.key)))
        button.setEnabled(place < len(way) - 1)
        button.clicked.connect(lambda _checked=False, level=crumb.level: apply(window, SSelection(level)))
        row.addWidget(button)
    row.addStretch(1)
    window.crumb_bar.show()
    doc = edited_doc(window) or window.doc
    windowkit.label_undo(window.undo_action, window.redo_action, doc.m_undo)  # "Undo set Position"
    is_dirty = any(found.dirty for found in docs_in_view(window))
    window.setWindowTitle(f"{files.title(window.doc.m_key)}{' *' if is_dirty else ''} - {tr('ui.ui_editor')}")

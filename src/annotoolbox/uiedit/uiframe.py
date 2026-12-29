"""The UI editor window's frame: ``build`` lays out its widgets and docks, ``wire`` connects their signals to the
window's slots, ``menus`` fills the menu bar, ``fill_files`` the list of the game's UI files. Split off ``uiwindow`` so
the window class holds what it does, not how it is put together; the first three take the ``CUiWindow`` and set the
widgets they name on it.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QLineEdit,
    QListWidget,
    QStackedWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..infra.i18n import N_, tr
from ..suite.apps import features
from ..suite.shell import accesskeys, centralmenu
from ..suite.widgets import dialogs, widgets, windowkit
from ..uiengine import backdrop, layout, tweens, uifiles
from . import (
    buildcheck,
    canvasbar,
    checkdock,
    contractdock,
    designselect,
    doctabs,
    editkeys,
    flowmode,
    gallery,
    gamedataview,
    itempath,
    livevalues,
    modelpage,
    phoenixdraw,
    playmode,
    previewmenus,
    previewpanel,
    problems,
    recipemaker,
    startpage,
    textinplace,
    tipcard,
    uidocks,
)
from .inspector import CPropertyPanel
from .panels import CSamplePanel, CStatesPanel, CViewModelPanel
from .preview import CPreview
from .timeline import CSequenceEditor
from .uihost import APP, GAMES

ROLE = Qt.ItemDataRole.UserRole


def fill_files(file_list: QTreeWidget, files: uifiles.CUiFiles, text: str, saved: set[str]) -> None:
    """The (cleared) file list filled: scenes, widget files and - only when ``text`` filters - the other files, each
    group with its count; a file the project holds a copy of (``saved``, by path) is marked."""
    words = text.lower().split()
    groups = {"SC": QTreeWidgetItem(file_list, [tr("ui.scenes"), ""]), "WI": QTreeWidgetItem(file_list, [tr("ui.widget_files"), ""]),
              "": QTreeWidgetItem(file_list, [tr("ui.other_files_properties_only"), ""])}  # fmt: skip
    for entry in sorted(files.m_entries.values(), key=lambda e: (files.title(e.key).lower(), e.key)):
        title = files.title(entry.key)
        if words and not all(word in f"{title} {entry.key}".lower() for word in words):
            continue
        group = groups.get(entry.kind, groups[""])
        if group is groups[""] and not words:
            continue
        mark = " *" if entry.path in saved else ""
        kind = uifiles.KIND_NAMES.get(entry.kind)
        it = QTreeWidgetItem(group, [title + mark, tr(kind) if kind else entry.kind])
        it.setToolTip(0, entry.path)
        it.setData(0, ROLE, entry.key)
    for title_group in groups.values():
        title_group.setText(0, f"{title_group.text(0)} ({title_group.childCount()})")
    groups["SC"].setExpanded(True)


def layout_job(window, doc, ctx):
    """The layout job of ``doc`` for ``CBackground.run``: its frame and the backdrop its scene asks for, made together
    off the window's thread (``backdrop.with_items``); what ``CUiWindow._show_result`` takes."""
    shown = window.preview.m_backdrop  # plain data, no widget: the job may use it
    return lambda: backdrop.with_items(shown, ctx, layout.place(doc.m_key, doc.m_root, ctx))


def say_not_opened(window, name: str, error: Exception) -> None:
    """A file did not decode: what, why and what to do, the exception behind "Details"."""
    dialogs.show_error(window, tr("ui.dialog_title"), tr("ui.file_not_opened", name=name), tr("ui.file_not_opened_why"),
                       tr("ui.file_not_opened_do"), dialogs.error_details(error))  # fmt: skip


def say_not_made(window, error: Exception) -> None:
    """An edit raised: the file is as it was; the reason as the edit gave it, the exception behind "Details"."""
    dialogs.show_error(window, tr("ui.dialog_title"), tr("ui.edit_not_made_what"), str(error), tr("ui.edit_not_made_do"),
                       dialogs.error_details(error))  # fmt: skip


def build(window) -> None:
    """The window's widgets: the preview in the centre, the panels as docks around it; then ``wire``."""
    window.m_source = phoenixdraw.registered()  # what the shell takes of the files' engine
    window.preview = CPreview(window.m_source)
    window.props = CPropertyPanel()
    designselect.install(window)  # the breadcrumb over the preview, the note over the Inspector's rows
    doctabs.install(window)  # a tab for every open file, above the canvas toolbar (``canvasbar``, after the menus)
    window.canvas_page.layout().insertWidget(0, window.doc_tabs)
    window.centre = QStackedWidget()  # the canvas page, or the start page while no file is open
    window.centre.addWidget(window.canvas_page)
    startpage.install(window)
    window.setCentralWidget(window.centre)
    files = QWidget()
    window.file_filter = QLineEdit(placeholderText=tr("ui.find_file_scene_name_guid"))
    widgets.find_key(window, window.file_filter)
    window.file_list = QTreeWidget()
    window.file_list.setHeaderLabels([tr("common.file"), tr("ui.kind")])
    lay = QVBoxLayout(files)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.addWidget(window.file_filter)
    lay.addWidget(window.file_list)
    window.element_tree = QTreeWidget()
    window.element_tree.setHeaderLabels([tr("ui.element"), tr("ui.kind")])
    window.element_tree.setEditTriggers(QTreeWidget.EditTrigger.EditKeyPressed)  # F2 renames, a click only selects
    gallery.install(window)  # the widget files as thumbnails, the basic kinds, the Widget Library
    window.vm, window.sample_panel, window.states = CViewModelPanel(), CSamplePanel(), CStatesPanel()
    modelpage.install(window)  # the view model and signals tabs beside the data sources
    flowmode.pages(window)  # the bindings' graph and their flow
    window.checks = QListWidget()
    contractdock.install(window)
    compare = features.extension(features.UI_COMPARE, "game")  # None in an edition without it
    window.compare = compare if compare is not None and window.m_source.key in compare.kinds else None
    window.compare_panel = window.compare.make_panel() if window.compare else None
    window.sequence = CSequenceEditor()
    previewpanel.install(window)  # what the preview assumes of the player's game
    checkdock.install(window)  # the layout checks on the open file
    buildcheck.install(window)  # the build rules on the open file
    window.m_tween_list: list[tweens.STween] = []
    uidocks.build(window, files)  # eight docks in three regions, closed until a game is open
    startpage.show(window)  # no game yet: the card that opens one
    wire(window)


def wire(window) -> None:
    """Connect the panels' signals to the window's handlers: every edit goes through ``window._edit``."""
    window.file_filter.textChanged.connect(window._fill_files)
    window.file_list.itemDoubleClicked.connect(
        lambda it, _c: window.open_file(it.data(0, ROLE)) if it.data(0, ROLE) else None
    )
    window.element_tree.currentItemChanged.connect(lambda it, _old: designselect.pick_item(window, it))
    window.preview.selected.connect(lambda selection: designselect.apply(window, selection))
    textinplace.install(window)  # a label's text edited over its box
    editkeys.install(window)  # the arrows move the selection, Tab goes to the element beside it
    window.preview.moved.connect(window._moved)
    window.preview.sized.connect(window._sized)
    window.props.edit_field.connect(lambda node, f, v: window._edit(lambda document: document.set_field(node, f, v)))
    window.props.edit_color.connect(
        lambda node, f, rgb: window._edit(lambda document: document.set_color(node, f, rgb))
    )
    window.props.edit_value.connect(
        lambda node, p, c, v: window._edit(lambda document: document.set_property_value(node, p, c, v))
    )
    window.props.edit_boxed_color.connect(
        lambda node, p, rgb: window._edit(
            lambda document: (
                document.set_boxed_color(node, "DefaultValue", rgb)
                if p is None
                else document.set_property_color(node, p, rgb)
            )
        )
    )
    window.props.remove_object.connect(
        lambda node, f, o: window._edit(lambda document: document.remove_object(node, f, o))
    )
    window.graph.picked.connect(window._binding_picked)
    window.graph.change.connect(lambda b, op: window._edit(lambda document: document.set_operator(b, op)))
    window.graph.remove.connect(lambda b: window._edit(lambda document: document.remove_binding(b)))
    window.vm.name_id.connect(lambda uid, name: modelpage.name_id(window, uid, name))
    window.vm.bind.connect(lambda path: modelpage.bind_read(window, path))
    window.vm.add_readout.connect(lambda readout: modelpage.add_readout(window, readout))
    window.vm.load_scripts.connect(lambda: modelpage.load_scripts(window))
    window.sample_panel.changed.connect(window._sample_changed)
    window.sample_panel.reset.connect(lambda key: window._sample_changed(key, None))
    window.props.pick_reference.connect(window._pick_reference)
    window.props.rename.connect(lambda node, name: window._edit(lambda document: document.rename(node, name)))
    window.props.said.connect(lambda why: designselect.say_inspector(window, why))
    window.props_filter.textChanged.connect(window.props.set_filter)
    if window.compare_panel is not None:
        window.compare_panel.changed.connect(window._redraw)  # its texts and rectangles
        window.compare_panel.cleared.connect(
            lambda: (setattr(window.preview, "m_overlay", []), window.preview.update(), window._redraw())
        )
        window.compare_panel.picked.connect(lambda node_id: designselect.pick_node(window, node_id))
    window.preview.dropped.connect(lambda what, which, x, y: gallery.add_entry(window, what, which, (x, y)))
    window.preview.rename_asked.connect(lambda: designselect.rename_selected(window))
    window.element_tree.itemChanged.connect(lambda item, column: designselect.renamed(window, item, column))
    window.layout_checks.counted.connect(lambda: problems.retitle(window))
    window.build_checks.counted.connect(lambda: problems.retitle(window))
    window.status_parts = windowkit.CStatusParts(window)
    window.status_parts.problems_asked.connect(lambda: window.show_dock("Problems"))
    window.states.animation.connect(window._animation)
    window.states.m_stage = window.preview
    window.states.design.connect(window._design)
    window.sequence.add_key.connect(lambda trk, t, v: window._edit_open(lambda document: document.add_key(trk, t, v)))
    window.sequence.set_key.connect(
        lambda trk, k, t, v, i: window._edit_open(lambda document: document.set_key(trk, k, t, v, i))
    )
    window.sequence.remove_key.connect(lambda trk, k: window._edit_open(lambda document: document.remove_key(trk, k)))
    window.sequence.edit_tween.connect(
        lambda node, p, c, v: window._edit_open(lambda document: document.set_property_value(node, p, c, v))
    )


def _open_mirror(window) -> None:
    from . import mirror  # the game mirror's window, made when it is first asked for

    mirror.open_mirror(window)


def _new_entries(window, file) -> list:
    """File > New widget file, New widget from a recipe and A new item of ours: the last two with a file open too, not only from the start page."""
    file.addAction(tr("ui.new_widget_file"), window.new_widget_file, QKeySequence("Ctrl+N"))
    return [
        file.addAction(tr("ui.new_from_recipe"), lambda: recipemaker.choose(window)),
        file.addAction(tr("ui.item_start"), lambda: itempath.start(window), QKeySequence("Ctrl+Shift+N")),
    ]


def _fit_action(window) -> None:
    """The F key fits the preview; the action is listed in View > Zoom and tools, with the zoom steps."""
    window.fit_action = QAction(tr("ui.fit_preview"), window)
    window.fit_action.triggered.connect(lambda: (setattr(window.preview, "m_is_fit", True), window.preview.fit_view()))
    window.fit_action.setShortcut(QKeySequence("F"))
    window.fit_action.setShortcutContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)  # the letter acts in the view
    window.preview.addAction(window.fit_action)


def menus(window) -> None:
    """The menu bar (File, Edit, View, Window), each entry a method of the window."""
    file = window.menuBar().addMenu(tr("common.menu.file"))
    games = centralmenu.mark(file.addMenu(tr("common.menu.open_game")), centralmenu.GAME)
    for key, name in GAMES.items():
        games.addAction(name, lambda k=key: window.open_game(k))
    file.addAction(tr("common.open_folder_loose_files"), window._open_folder)
    made = _new_entries(window, file)
    file.addSeparator()
    centralmenu.mark(
        file.addAction(tr("ui.save_project"), window.save, QKeySequence.StandardKey.Save), centralmenu.SAVE
    )
    file.addAction(tr("ui.revert_file_games"), window.revert)
    close = file.addAction(tr("ui.close_file"), lambda: doctabs.close_file(window), QKeySequence("Ctrl+W"))
    file.addAction(tr("ui.check_projects_references"), window.check_references)
    file.addAction(tr("ui.save_preview_picture"), window._save_picture)  # Ctrl+Shift+S is Save all
    file.addSeparator()
    livevalues.add_file_actions(window, file)
    if window.compare:
        window.compare.add_file_actions(window, file)
    accesskeys.assign_access_keys([close, *made], accesskeys.menu_groups(file))
    edit, window.undo_action, window.redo_action = widgets.edit_menu(window, window.undo, window.redo)
    edit.addSeparator()
    window.duplicate_action = edit.addAction(tr("ui.duplicate_element"), window.duplicate, QKeySequence("Ctrl+D"))
    window.remove_action = edit.addAction(tr("ui.remove_element"), window.remove, QKeySequence.StandardKey.Delete)
    edit.addAction(tr("ui.new_binding"), window.new_binding, QKeySequence("Ctrl+B"))
    edit.addAction(tr("ui.new_custom_property"), window.new_property)
    edit.addSeparator()
    keyed = editkeys.add_actions(window, edit, file)  # copy, cut, paste; go to a file; save all
    accesskeys.assign_access_keys(keyed, [*accesskeys.menu_groups(edit), *accesskeys.menu_groups(file)])
    view = window.menuBar().addMenu(tr("common.menu.view"))
    _fit_action(window)
    tools = canvasbar.add_view_actions(window, view)  # Select and Pan, the zoom steps, the outlines
    view.addSeparator()
    flowmode.add_view_actions(window, view)
    fill = tr("ui.fill_unbound_data_placeholders")
    window.fill_action = widgets.kept_switch(window, view, fill, window._fill_toggled, (APP, "placeholders"))
    window.baseline_action = widgets.kept_switch(
        window, view, tr("ui.baseline_typical_values"), window._baseline_toggled, (APP, "baseline")
    )
    window.game_data_action = gamedataview.add_view_action(window, view, APP)
    window.values_action = livevalues.add_view_action(window, view, APP)
    window.settings_action = view.addAction(tr("ui.preview_settings_open"), lambda: window.show_dock("Preview data"))
    window.step_actions = [
        view.addAction(tr(text), lambda step=by: window.step_object(step), QKeySequence(key))
        for text, by, key in ((N_("ui.preview_objects_previous"), -1, "Alt+PgUp"),
                              (N_("ui.preview_objects_next"), 1, "Alt+PgDown"))
    ]  # fmt: skip
    window.live_action = window.compare.add_view_action(window, view, APP) if window.compare else None
    window.hidden_action = view.addAction(tr("ui.show_layers_hidden_editor_designer"), window._hidden_toggled)
    window.hidden_action.setCheckable(True)
    tipcard.install(window, window.tools_menu, APP)  # an overlay of the preview: with the other overlays
    previewmenus.install(window, view)  # Drawing and Window shape
    play = tr("ui.play_effects_over_time_scroll")
    window.play_action = widgets.kept_switch(window, view, play, window._play_toggled, (APP, "play_effects"))
    window.preview.set_play_effects(window.play_action.isChecked())
    view.addSeparator()
    world = window.m_world_menu
    scene = view.addMenu(tr("ui.scene_behind_ui_menu"))  # its entries say "the scene" once the title has said where
    window.backdrop_menu = scene
    window.world_action = widgets.kept_switch(
        window,
        scene,
        tr("ui.show_3d_scene_behind_ui"),
        world.toggled,
        (APP, "world_scene"),
        is_checked_by_default=False,
    )
    scene.addAction(tr("ui.pick_picture_scene_behind_ui"), world.pick)
    scene.addAction(tr("ui.draw_scene_behind_ui_model"), world.pick_model)
    scene.addAction(tr("ui.draw_scene_behind_ui_island"), world.pick_island)
    scene.addAction(tr("ui.use_stand_scene_behind_ui"), world.stand_in)
    world.apply()
    view.addSeparator()
    window.mirror_action = view.addAction(tr("ui.mirror_open"), lambda: _open_mirror(window))
    playmode.install(window, view)  # the Design / Play switch
    keyed = [window.settings_action, window.mirror_action, window.flow_action, window.design_mode_action, window.play_mode_action,
             window.reset_play_action, *window.step_actions, scene.menuAction(), tools]  # fmt: skip
    accesskeys.assign_access_keys(keyed, accesskeys.menu_groups(view))  # a key no other entry has
    _window_menu(window)
    canvasbar.install(window)  # the row above the canvas, from the entries made here


def _window_menu(window) -> None:
    """Window: the docks, Reset layout, and the open files (back and forward, the tabs in order)."""
    windows = window.menuBar().addMenu(tr("common.menu.window"))
    accesskeys.add_docks(windows, window.docks.values())
    windows.addSeparator()
    added = [windows.addAction(tr("islands.reset_layout"), lambda: uidocks.reset(window))]
    windows.addSeparator()  # the open files: back and forward through the ones visited, the tabs in order
    for text, slot, key in ((N_("ui.file_back"), lambda: doctabs.go(window, -1), "Alt+Left"),
                            (N_("ui.file_forward"), lambda: doctabs.go(window, 1), "Alt+Right"),
                            (N_("ui.file_next"), lambda: doctabs.step(window, 1), "Ctrl+Tab"),
                            (N_("ui.file_previous"), lambda: doctabs.step(window, -1), "Ctrl+Shift+Tab")):  # fmt: skip
        added.append(windows.addAction(tr(text), slot, QKeySequence(key)))
    accesskeys.assign_access_keys(added, accesskeys.menu_groups(windows))

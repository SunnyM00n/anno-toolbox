"""The view model and signals tabs in the UI editor's window: a declared field is a property of the file and a record that
survives, its wiring state follows the script list, sample sets stand in, and New binding offers the engine's fields."""

from __future__ import annotations

from types import SimpleNamespace

from PySide6.QtWidgets import QComboBox, QDialog, QInputDialog, QPushButton
from tests.uiedit.uieditfakes import SCENE, open_scene, settle_window

from annotoolbox.infra.i18n import tr
from annotoolbox.uiedit import bindingdialogs, modelpage
from annotoolbox.uiengine import bindings, bindoffers, wiring
from annotoolbox.uiengine.viewmodels import CScriptList, CViewModels, SClassDef, SFieldDef, SReadout


def _rows(window) -> list[list[str]]:
    tree = window.wiring_page.m_tree
    return [[tree.topLevelItem(n).text(c) for c in range(4)] for n in range(tree.topLevelItemCount())]


def _answer(monkeypatch, *given: str) -> None:
    queue = list(given)
    monkeypatch.setattr(QInputDialog, "getText", lambda *args, **kwargs: (queue.pop(0), True))
    monkeypatch.setattr(QInputDialog, "getItem", lambda *args, **kwargs: (queue.pop(0), True))


def test_the_data_sources_dock_holds_three_tabs(window):
    tabs = window.model_tabs
    assert [tabs.tabText(n) for n in range(3)] == [
        tr("ui.data_sources"),
        tr("ui.view_model_page"),
        tr("ui.signals_page"),
    ]
    assert tabs.widget(0) is window.vm


def test_a_declared_field_becomes_a_property_of_the_file_and_a_record_with_its_state(window, monkeypatch):
    open_scene(window, SCENE)
    settle_window(window)
    window.m_scripts = CScriptList([SReadout("stats", "mood", "readout", (), (), "the mood")])
    _answer(monkeypatch, "Mood", "Float32", "stats.mood()")
    modelpage.declare(window)
    settle_window(window)
    assert "Mood" in [name for name, _t in window._m_own.values()]
    assert _rows(window) == [["Mood", "Float32", tr(wiring.STATE_NAMES[wiring.WIRED]), "stats.mood()"]]
    signals = window.signals_page
    assert signals.topLevelItem(0).text(0) == "stats.mood()" and signals.topLevelItem(0).text(1) == "Mood"
    kept = wiring.COwnModel.load(modelpage._paths(window)[0])
    assert list(kept.m_fields) == ["Mood"]


def test_a_field_with_no_signal_is_declared_and_a_name_taken_is_refused(window, monkeypatch):
    open_scene(window, SCENE)
    settle_window(window)
    _answer(monkeypatch, "Mood", "Float32", "")
    modelpage.declare(window)
    assert _rows(window)[0][2] == tr(wiring.STATE_NAMES[wiring.DECLARED])
    warned = []
    monkeypatch.setattr(modelpage.QMessageBox, "warning", lambda *args: warned.append(args[-1]))
    _answer(monkeypatch, "Mood", "Float32", "")
    modelpage.declare(window)
    assert warned == [tr("ui.wiring_taken", name="Mood")] and len(_rows(window)) == 1


def test_a_refused_save_of_the_model_is_said_and_the_field_stays_in_the_window(window, monkeypatch):
    open_scene(window, SCENE)
    settle_window(window)
    path = modelpage._paths(window)[0]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not json", encoding="utf-8")
    window.m_own_model = wiring.COwnModel.load(path)
    warned = []
    monkeypatch.setattr(modelpage.QMessageBox, "warning", lambda *args: warned.append(args[-1]))
    modelpage._changed(window, lambda: window.m_own_model.declare(wiring.SOwnField("Mood")))
    assert len(warned) == 1 and str(path) in warned[0]
    assert "Mood" in window.m_own_model.m_fields and path.read_text(encoding="utf-8") == "{not json"


def test_a_field_is_seen_only_once_the_build_is_known(window):
    open_scene(window, SCENE)
    settle_window(window)
    window.m_own_model.declare(wiring.SOwnField("Mood"))
    window.game_data = SimpleNamespace(m_build=None)
    modelpage.mark_seen(window, "Mood")
    assert window.statusBar().currentMessage() == tr("ui.wiring_build_unknown")
    window.game_data = SimpleNamespace(m_build="391198200")
    modelpage.mark_seen(window, "Mood")
    assert window.m_own_model.m_fields["Mood"].seen_build == "391198200"
    assert _rows(window)[0][2] == tr(wiring.STATE_NAMES[wiring.SEEN])


def test_a_sample_set_is_kept_and_stands_in_for_the_files_data(window, monkeypatch):
    open_scene(window, SCENE)
    settle_window(window)
    key = window.doc.m_key
    window.m_samples.set(f"{key}/00000001", 7)
    _answer(monkeypatch, "typical")
    modelpage.save_set(window)
    assert window.wiring_page.m_sets.itemText(0) == "typical"
    window.m_samples.set(f"{key}/00000001", 1)
    modelpage.apply_set(window, "typical")
    assert window.m_samples.m_values[f"{key}/00000001"] == 7
    assert window.statusBar().currentMessage() == tr("ui.sets_applied", name="typical")


def test_new_binding_offers_the_engines_fields_first_and_none_for_a_file_without_a_data_object(window, monkeypatch):
    open_scene(window, SCENE)
    settle_window(window)
    assert bindoffers.context_ids(window.doc.m_root) == ()
    assert bindoffers.engine_choices(window) == []
    window.game.m_models = CViewModels([SClassDef("rdgs.CComposedData", [SFieldDef("Title", "string", "value")])])
    window.m_names.m_names[5] = "Title"
    monkeypatch.setattr(bindoffers, "context_ids", lambda root: (9,))
    found = bindoffers.engine_choices(window)
    assert [(label, spec.ids) for label, spec in found] == [(tr("ui.offer_engine", name="Title"), (9, 5))]


def test_the_dialog_lists_the_engines_fields_before_the_files_own_and_not_for_a_target(window, monkeypatch):
    open_scene(window, SCENE)
    settle_window(window)
    monkeypatch.setattr(
        bindoffers, "engine_choices", lambda parent: [("Engine field", bindings.SEndSpec("path", None, (9, 5)))]
    )
    seen = []

    def get_item(_parent, _title, _what, choices, *rest):
        seen.append(list(choices))
        return choices[0], True

    monkeypatch.setattr(
        bindingdialogs, "_pick", lambda _parent, _what, labels, declare=None: get_item(None, "", "", labels)[0]
    )
    window.m_selected = None
    spec = bindingdialogs.choose_end(window, "source", {1: ("Mine", 3)}, window.m_top)
    assert seen[0][:2] == ["Engine field", "own.Mine"] and spec.ids == (9, 5)
    bindingdialogs.choose_end(window, "target", {1: ("Mine", 3)}, window.m_top, has_targets=True)
    assert "Engine field" not in seen[1] and seen[1][0] == "own.Mine"


def _click_new_field(monkeypatch, shown: list) -> None:
    """Run the pick dialog as a person would: press its "New field..." button, then Ok."""

    def run(dialog) -> int:
        combo = dialog.findChild(QComboBox)
        shown.append(combo.currentText())
        next(each for each in dialog.findChildren(QPushButton) if each.text() == tr("ui.new_field")).click()
        shown.append(combo.currentText())
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", run)


def test_new_field_in_the_binding_dialog_declares_through_the_view_model_page_and_selects_the_field(
    window, monkeypatch
):
    open_scene(window, SCENE)
    settle_window(window)
    asked = []
    queue = ["Mood", "Float32", ""]

    def get_text(*_args, **kwargs):
        asked.append(kwargs.get("text"))
        return queue.pop(0), True

    monkeypatch.setattr(QInputDialog, "getText", get_text)
    monkeypatch.setattr(QInputDialog, "getItem", lambda *a, **k: (queue.pop(0), True))
    shown: list = []
    _click_new_field(monkeypatch, shown)
    spec = bindingdialogs.choose_end(window, "source", {}, None)
    settle_window(window)
    assert shown[-1] == "own.Mood" and spec.kind == "own" and spec.name == "Mood"
    assert asked == [shown[0]] and "Mood" in [name for name, _t in window._m_own.values()]
    assert _rows(window)[0][0] == "Mood"  # one record, the view model page's


def test_a_view_model_opens_in_a_tab_of_its_own_with_no_preview_and_declares_into_its_file(window, monkeypatch):
    from annotoolbox.uiedit import modeltab

    open_scene(window, SCENE)
    settle_window(window)
    window.m_own_model.declare(wiring.SOwnField("Kept"))
    modeltab.open_tab(window)
    key = modeltab.key_of(SCENE)
    assert key in window.doc_tabs.keys() and window.doc_tabs.tabData(window.doc_tabs.currentIndex()) == key
    page = window.model_tab_page
    assert page.isVisibleTo(window.canvas_page) and not window.preview.isVisibleTo(window.canvas_page)
    assert [row[0] for row in page.rows()] == ["Kept"] and not page.m_buttons[tr("ui.wiring_mark_seen")].isVisibleTo(
        page
    )
    _answer(monkeypatch, "Added", "Float32", "")
    page.declare.emit()
    settle_window(window)
    assert "Added" in [name for name, _t in window._m_own.values()]
    window.doc_tabs.picked.emit(SCENE)
    settle_window(window)
    assert window.preview.isVisibleTo(window.canvas_page) and not page.isVisibleTo(window.canvas_page)
    modeltab.open_tab(window)
    window.doc_tabs.close_asked.emit(key)
    assert key not in window.doc_tabs.keys() and window.preview.isVisibleTo(window.canvas_page)


def test_the_dock_pages_menu_signal_opens_the_tab_and_the_tab_goes_with_its_file(window):
    from annotoolbox.uiedit import modeltab

    open_scene(window, SCENE)
    settle_window(window)
    window.wiring_page.own_tab.emit()  # the menu entry's signal
    assert modeltab.key_of(SCENE) in window.m_model_tabs
    modeltab.forget(window, SCENE)
    assert window.m_model_tabs == {} and modeltab.key_of(SCENE) not in window.doc_tabs.keys()

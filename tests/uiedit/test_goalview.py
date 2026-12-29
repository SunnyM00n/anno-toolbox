"""The goal tab of the Contract dock and "Replace with our own" in the UI editor's window: the count and its note, a file the
provider reaches, the choice among files of ours that fit, a refusal for one that does not, and a swap that keeps values."""

from __future__ import annotations

import uuid

from PySide6.QtWidgets import QInputDialog, QMessageBox
from tests.uiedit import uieditfakes as fakes
from tests.uiedit.uieditfakes import SCENE, open_scene, settle_window

from annotoolbox.formats import phoenixedit, phoenixfields
from annotoolbox.infra.i18n import tr
from annotoolbox.suite.apps import extspecs, features
from annotoolbox.uiedit import goalview
from annotoolbox.uiengine import goalmeter

OURS = str(uuid.uuid5(uuid.NAMESPACE_URL, "ours for the window"))


def _ours_bytes(*properties: tuple[str, str]) -> bytes:
    root = fakes.root_node(OURS)
    wf = phoenixedit.CWidgetFile(fakes.SCHEMA, root, versions=fakes.UIEDIT_VERSIONS)
    wf.add_instance(fakes.image_node("Picture"))
    for name, kind in properties:
        wf.add_property(name, kind)
    wf.finish("ours")
    return fakes.ui_file_bytes("WI", root)


def _provide(monkeypatch, meter: goalmeter.SMeter, table=None) -> None:
    spec = extspecs.SUiGoals(lambda files, key, data, game_data=None: meter, lambda: dict(table or {}))
    monkeypatch.setattr(features, "extensions", lambda point: {"x": spec} if point == features.UI_GOALS else {})


def _open(window, monkeypatch) -> None:
    open_scene(window, SCENE)
    settle_window(window)
    monkeypatch.setattr(window.docks["Contract"], "isVisible", lambda: True)
    window.goal.m_stamp = None


def _keep_ours(window, data: bytes) -> None:
    files = window.game.m_files
    files.lay_over({f"{files.m_prefix}{OURS}": data})


def _texts(window) -> list[str]:
    view = window.goal
    out = []
    for number in range(view.topLevelItemCount()):
        item = view.topLevelItem(number)
        out += [item.text(0), *(item.child(each).text(0) for each in range(item.childCount()))]
    return out


def test_the_goal_tab_is_the_second_tab_of_the_contract_dock(window):
    tabs = window.contract_tabs
    assert [tabs.tabText(n) for n in range(2)] == [tr("ui.contract"), tr("ui.goal_tab")]
    assert tabs.indexOf(window.contract) == 0 and tabs.indexOf(window.goal) == 1


def test_what_a_provider_reaches_is_counted_by_kind_with_its_referrer_and_the_note(window, monkeypatch):
    meter = goalmeter.SMeter(
        [goalmeter.SReach("widget", fakes.OUTER, "scene", "Outer"), goalmeter.SReach("font", "f", "scene")]
    )
    _provide(monkeypatch, meter)
    _open(window, monkeypatch)
    goalview.show(window)
    texts = _texts(window)
    assert texts[0] == tr("ui.goal_count", n=2) + " " + tr("ui.goal_by_name_not_counted")
    assert tr("ui.goal_row", title="Outer", referrer="scene") in texts and "widget: 1" in texts


def test_without_a_provider_it_says_there_is_no_goal_and_a_closed_dock_reads_nothing(window, monkeypatch):
    monkeypatch.setattr(features, "extensions", lambda point: {})
    _open(window, monkeypatch)
    goalview.show(window)
    assert _texts(window) == [tr("ui.goal_none")]
    asked = []
    spec = extspecs.SUiGoals(lambda *args: asked.append(1) or goalmeter.SMeter(), lambda: {})
    monkeypatch.setattr(features, "extensions", lambda point: {"x": spec})
    monkeypatch.setattr(window.docks["Contract"], "isVisible", lambda: False)
    goalview.show(window)
    assert asked == []


def test_a_file_that_does_not_read_says_why(window, monkeypatch):
    def broken(*args):
        raise ValueError("no such file")

    monkeypatch.setattr(
        features,
        "extensions",
        lambda point: {"x": extspecs.SUiGoals(broken, lambda: {})} if point == features.UI_GOALS else {},
    )
    _open(window, monkeypatch)
    goalview.show(window)
    assert _texts(window) == [tr("ui.goal_unread", error="no such file")]


def _choose_first(monkeypatch) -> list:
    seen = []

    def get_item(_parent, _title, _what, labels, *rest):
        seen.append(list(labels))
        return labels[0], True

    monkeypatch.setattr(QInputDialog, "getItem", get_item)
    return seen


def test_a_container_is_swapped_for_a_file_of_ours_that_fits_and_the_values_that_fit_stay(window, monkeypatch):
    _provide(monkeypatch, goalmeter.SMeter())
    _open(window, monkeypatch)
    _keep_ours(window, _ours_bytes())
    window.game.m_files.m_entries[OURS].kind = "WI"
    seen = _choose_first(monkeypatch)
    goalview.replace(window, fakes.OUTER)
    settle_window(window)
    placed = [e for e in window.m_top.walk() if e.kind == "container"]
    assert [phoenixfields.get(each.node, "Template") for each in placed if each.name == "Outer"] == [OURS]
    assert len(seen[0]) >= 1 and tr("ui.replace_source_file") in seen[0][0]
    title = window.game.m_files.title(OURS) or OURS
    assert window.statusBar().currentMessage() == tr(
        "ui.replace_done", n=1, title=title
    )  # the layout that follows leaves it


def test_a_file_that_does_not_fit_is_refused_with_its_reasons(window, monkeypatch):
    _provide(monkeypatch, goalmeter.SMeter())
    _open(window, monkeypatch)
    # the open scene reads the file's Width through "Outer", so ours with no properties lacks nothing here; make it need one
    outer = window.m_top
    container = next(each for each in outer.walk() if each.name == "Outer")
    pv = phoenixedit.new_object(fakes.SCHEMA, "2df5f3e4", versions=fakes.UIEDIT_VERSIONS)
    phoenixedit.set_field(pv, "PropertyIdPath", [phoenixedit.unique_id(0x10000000, "Gone")])
    phoenixedit.set_objects(container.node, "PropertyValues", [pv])
    _keep_ours(window, _ours_bytes())
    window.game.m_files.m_entries[OURS].kind = "WI"
    warned = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warned.append(args[-1]))
    _choose_first(monkeypatch)
    goalview.replace(window, fakes.OUTER)
    gone = phoenixedit.unique_id(0x10000000, "Gone")
    assert warned == [tr("ui.replace_missing_property", uid=f"{gone:08x}")]
    assert phoenixfields.get(container.node, "Template") == fakes.OUTER


def test_with_no_container_that_places_it_or_nothing_of_ours_it_says_so(window, monkeypatch):
    _provide(monkeypatch, goalmeter.SMeter())
    _open(window, monkeypatch)
    goalview.replace(window, "not-a-file")
    assert window.statusBar().currentMessage() == tr("ui.replace_not_here")
    window.game.m_items.m_items.clear()
    goalview.replace(window, fakes.OUTER)
    assert window.statusBar().currentMessage() == tr("ui.replace_none_of_ours")


def test_the_names_the_file_writes_by_value_are_listed_by_kind_with_the_widget(window, monkeypatch):
    from annotoolbox.uiengine import byname

    meter = goalmeter.SMeter(by_name=[byname.SByName(byname.PICTURE, "img-1", "scene", "Face")], by_name_counted=True)
    _provide(monkeypatch, meter)
    _open(window, monkeypatch)
    goalview.show(window)
    texts = _texts(window)
    assert tr("ui.goal_run_time_not_counted") in texts[0]
    assert tr("ui.goal_names_picture", n=1) in texts and tr("ui.goal_name_row", value="img-1", where="Face") in texts


def test_the_whole_project_merges_the_meter_of_every_file_of_ours_and_the_open_one(window, monkeypatch):
    seen = []

    def reach(files, key, data, game_data=None):
        seen.append(key)
        return goalmeter.SMeter([goalmeter.SReach("widget", f"g-{key[:4]}", key)])

    spec = extspecs.SUiGoals(reach, lambda: {})
    monkeypatch.setattr(features, "extensions", lambda point: {"x": spec} if point == features.UI_GOALS else {})
    _open(window, monkeypatch)
    _keep_ours(window, _ours_bytes())
    window.game.m_files.m_entries[OURS].kind = "WI"
    goalview.show(window)
    assert seen == [SCENE]
    window.goal.set_whole(True)
    assert sorted(seen[1:]) == sorted([SCENE, OURS]) and "widget: 2" in _texts(window)

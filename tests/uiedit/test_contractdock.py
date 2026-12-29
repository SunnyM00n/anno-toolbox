"""The Contract dock in the UI editor's window: it says why where there is no contract, shows the sections of a provider's
coverage, reads a scene again only when it changed, and says when the contract cannot be read."""

from __future__ import annotations

from types import SimpleNamespace

from tests.uiedit.uieditfakes import SCENE, open_scene, settle_window

from annotoolbox.infra.i18n import tr
from annotoolbox.suite.apps import extspecs, features
from annotoolbox.uiedit import contractdock


def _coverage():
    return SimpleNamespace(
        kinds=[SimpleNamespace(name="writes", total=2, covered=1), SimpleNamespace(name="reads", total=1, covered=1)],
        missing=[],
        fatal=["write a.b"],
    )


def _provide(monkeypatch, provider) -> list:
    asked: list = []

    def coverage(files, key, data):
        asked.append(key)
        return provider()

    spec = extspecs.SUiContract(coverage)
    monkeypatch.setattr(features, "extensions", lambda point: {"x": spec} if point == features.UI_CONTRACT else {})
    return asked


def _open_dock(window, monkeypatch) -> None:
    open_scene(window, SCENE)
    settle_window(window)
    monkeypatch.setattr(window.docks["Contract"], "isVisible", lambda: True)
    window.contract.m_stamp = None


def _texts(window) -> list[str]:
    view = window.contract
    out = []
    for number in range(view.topLevelItemCount()):
        item = view.topLevelItem(number)
        out.append(item.text(0))
        out += [item.child(each).text(0) for each in range(item.childCount())]
    return out


def test_the_dock_stands_beside_the_problems_dock(window):
    assert "Contract" in window.docks
    assert window.docks["Contract"] in [*window.tabifiedDockWidgets(window.docks["Problems"])]


def test_without_a_provider_it_says_there_is_no_contract(window, monkeypatch):
    monkeypatch.setattr(features, "extensions", lambda point: {})
    _open_dock(window, monkeypatch)
    contractdock.show(window)
    assert _texts(window) == [tr("ui.contract_none")]


def test_a_providers_coverage_shows_as_sections_with_the_refusals_below(window, monkeypatch):
    asked = _provide(monkeypatch, _coverage)
    _open_dock(window, monkeypatch)
    entry = window.game.m_files.m_entries[window.doc.m_key]
    monkeypatch.setattr(type(entry), "is_scene", property(lambda self: True))
    contractdock.show(window)
    texts = _texts(window)
    assert texts[0] == tr("ui.contract_not_held")
    assert f"{tr('ui.contract_writes')}: 1/2" in texts and "write a.b" in texts
    contractdock.show(window)
    assert asked == [window.doc.m_key]  # not read again while the scene is as it was


def test_a_file_that_is_not_a_scene_says_so(window, monkeypatch):
    _provide(monkeypatch, _coverage)
    _open_dock(window, monkeypatch)
    entry = window.game.m_files.m_entries[window.doc.m_key]
    monkeypatch.setattr(type(entry), "is_scene", property(lambda self: False))
    contractdock.show(window)
    assert _texts(window) == [tr("ui.contract_not_scene")]


def test_a_contract_that_does_not_read_says_why_and_is_tried_again(window, monkeypatch):
    def broken():
        raise ValueError("no data object")

    asked = _provide(monkeypatch, broken)
    _open_dock(window, monkeypatch)
    entry = window.game.m_files.m_entries[window.doc.m_key]
    monkeypatch.setattr(type(entry), "is_scene", property(lambda self: True))
    contractdock.show(window)
    assert _texts(window) == [tr("ui.contract_unread", error="no data object")]
    contractdock.show(window)
    assert len(asked) == 2


def test_a_closed_dock_reads_nothing(window, monkeypatch):
    asked = _provide(monkeypatch, _coverage)
    open_scene(window, SCENE)
    settle_window(window)
    window.contract.m_stamp = None
    contractdock.show(window)
    assert asked == []

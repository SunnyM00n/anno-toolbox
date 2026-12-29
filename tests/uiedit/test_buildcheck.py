"""The Build tab (uiedit/buildcheck): the build rules after each edit, counted in the Problems dock's title, a fix as one
undo step, and a save refused for a refusal the session's edit brought."""

from __future__ import annotations

import pytest
from tests.uiedit.uieditfakes import WIDGET

from annotoolbox.infra.i18n import tr
from annotoolbox.uiedit import buildcheck, problems
from annotoolbox.uiengine import buildfixes


@pytest.fixture
def window(qt, ui_tree, tmp_path):
    """The UI editor's window offscreen on the synthetic game, the layout on this thread; closed without a question."""
    from annotoolbox.suite.settings import CSettings
    from annotoolbox.uiedit.uiwindow import CUiWindow, _CGame

    w = CUiWindow(CSettings(workspace=str(tmp_path / "ws"), project=str(tmp_path / "proj")))
    w.m_is_layout_synchronous = True
    w._opened("anno117", "", _CGame("anno117", ui_tree, None))
    yield w
    for doc in w.m_docs.values():
        doc.m_undo.mark_clean()
    w.close()
    qt.processEvents()


def break_count(window) -> None:
    """The edit that makes a finding: a count of flagged bindings that no binding of the file matches."""
    window._edit_open(lambda doc: doc.set_field(doc.m_root, buildfixes.COUNT, 5))


def pick_first(window) -> None:
    window.build_checks.m_list.setCurrentItem(window.build_checks.m_list.topLevelItem(0))


def title_count(window) -> str:
    return window.docks["Problems"].windowTitle()


def test_a_clean_file_has_no_finding_and_an_edit_that_breaks_a_rule_is_counted_in_the_title(window):
    window.open_file(WIDGET)
    assert window.build_checks.m_findings == []
    before = title_count(window)
    break_count(window)
    (found,) = window.build_checks.m_findings
    assert found.tag == "B6" and "DynamicBindingCount is 5" in found.message
    assert title_count(window) != before
    assert title_count(window) == tr("ui.title.problems_n", n=1 + _notes(window))


def _notes(window) -> int:
    return getattr(window, "m_note_count", 0) + len([f for f in window.layout_checks.m_findings if f.check != "note"])


def test_a_fix_is_one_undo_step_and_undo_brings_the_finding_back(window):
    window.open_file(WIDGET)
    break_count(window)
    assert buildfixes.stored_count(window.doc.m_root) == 5
    pick_first(window)
    window.build_checks.apply_picked()
    assert buildfixes.stored_count(window.doc.m_root) == buildfixes.flagged_count(window.doc.m_root)
    assert window.build_checks.m_findings == []
    window.undo()  # one step takes the whole fix back
    assert buildfixes.stored_count(window.doc.m_root) == 5
    assert [row.tag for row in window.build_checks.m_findings] == ["B6"]


def test_a_finding_without_a_fix_is_said_and_applies_nothing(window):
    window.open_file(WIDGET)
    finding = buildcheck.buildrules.SBuildFinding(9, WIDGET, "no fix")
    assert buildcheck.apply_fix(window.doc, finding) is False
    assert not window.doc.dirty


def test_the_fix_has_its_key_in_the_edit_menu(window):
    from PySide6.QtGui import QAction

    keys = {action.shortcut().toString() for action in window.findChildren(QAction)}
    assert "Ctrl+." in keys


def test_a_save_is_refused_for_a_refusal_the_session_brought_and_not_for_one_the_file_came_with(window, monkeypatch):
    shown = []
    monkeypatch.setattr(problems.dialogs, "show_error", lambda *args: shown.append(args))
    window.open_file(WIDGET)
    assert problems.refuse_save(window, window.doc) is False and shown == []
    break_count(window)
    assert problems.refuse_save(window, window.doc) is True
    assert "DynamicBindingCount is 5" in shown[0][-1] and shown[0][2] == tr("ui.build_refused", name=WIDGET)
    pick_first(window)
    window.build_checks.apply_picked()
    assert problems.refuse_save(window, window.doc) is False


def test_the_findings_of_a_file_as_it_was_opened_do_not_refuse_its_save(window, monkeypatch):
    monkeypatch.setattr(problems.dialogs, "show_error", lambda *args: None)
    window.open_file(WIDGET)
    break_count(window)
    window.doc.m_undo.undo()
    assert buildcheck.introduced(window.doc) == []


def test_the_rules_run_once_for_a_file_that_did_not_change_and_again_after_an_edit_and_an_undo(window, monkeypatch):
    window.open_file(WIDGET)
    runs = []
    real = buildcheck.buildrules.check_root
    monkeypatch.setattr(buildcheck.buildrules, "check_root", lambda *a, **k: runs.append(1) or real(*a, **k))
    window.build_checks.refresh()
    window.build_checks.refresh()
    assert runs == []  # listed already for this generation
    break_count(window)
    assert len(runs) == 1
    first = buildcheck.findings(window.doc)
    assert buildcheck.findings(window.doc) is first and len(runs) == 1
    window.doc.m_undo.undo()
    assert len(runs) == 2  # the undo is a change too: the counter, not the undo index, keys the result


def test_play_mode_does_not_run_the_rules(window, monkeypatch):
    window.open_file(WIDGET)
    break_count(window)
    window.build_checks.m_listed = None
    runs = []
    monkeypatch.setattr(buildcheck, "findings", lambda doc: runs.append(1) or [])
    monkeypatch.setattr(window.play, "m_active", True)
    window.build_checks.refresh()
    assert runs == []
    monkeypatch.setattr(window.play, "m_active", False)
    window.build_checks.refresh()
    assert runs == [1]


def test_a_run_that_an_edit_overtook_is_dropped_and_run_again(window, monkeypatch):
    window.open_file(WIDGET)
    doc = window.doc
    stale = [buildcheck.buildrules.SBuildFinding(9, WIDGET, "stale")]
    window.build_checks._m_is_running = True
    doc.m_generation += 1
    window.build_checks._done((doc, doc.m_generation - 1, stale))
    assert window.build_checks.m_findings != stale


def test_the_game_components_reach_the_rules_and_the_opened_findings(window, monkeypatch):
    window.open_file(WIDGET)
    seen = []
    real = buildcheck.buildrules.check_root
    monkeypatch.setattr(buildcheck.buildrules, "check_root", lambda *a, **k: seen.append(k) or real(*a, **k))
    monkeypatch.setattr(window.doc.m_files, "game_components", lambda: frozenset({7}), raising=False)
    buildcheck._g_kept.pop(window.doc, None)
    break_count(window)
    assert seen and all(k["game_components"] == frozenset({7}) for k in seen)


def test_ctrl_dot_with_nothing_picked_picks_the_first_fix_and_changes_nothing(window):
    window.open_file(WIDGET)
    break_count(window)
    checks = window.build_checks
    checks.m_list.setCurrentItem(None)
    before = buildfixes.stored_count(window.doc.m_root)
    checks.apply_picked()
    assert buildfixes.stored_count(window.doc.m_root) == before and checks.picked() is checks.m_findings[0]

"""The Layout checks dock's run (uiedit/checkdock): a registered check that fails becomes a row of its own, and the
layout's own findings stand."""

from __future__ import annotations

import pytest

from annotoolbox.suite import extspecs, features
from annotoolbox.uicore.framerules import SFrameFinding
from annotoolbox.uiedit import phoenixsource
from annotoolbox.uiengine import framecheck
from annotoolbox.uimodel.sources import SUiSource

checkdock = pytest.importorskip("annotoolbox.uiedit.checkdock")
SOURCE = phoenixsource.registered()


def test_a_failing_registered_check_is_a_row_and_the_layouts_findings_stand(monkeypatch):
    def broken(_settings, _key, _root, _frame):
        raise OSError("the record cannot be read")

    found = SFrameFinding("text", "too wide")
    monkeypatch.setattr(framecheck, "frame_findings", lambda _ctx, _frame: [found])
    monkeypatch.setattr(framecheck, "overlap_findings", lambda _files, _key, _frame: [])
    monkeypatch.setattr(framecheck, "recorded_findings", lambda _ctx, _files, _key, _frame: [])
    monkeypatch.setattr(features, "extensions", lambda _point: {"broken": extspecs.SUiCheck("Broken", broken)})
    rows = checkdock.run_checks(SOURCE, None, None, "widget", {}, None, None)
    assert rows[0] is found and rows[1].check == "failed" and "OSError: the record cannot be read" in rows[1].message


def test_a_check_for_another_kind_of_page_does_not_run(monkeypatch):
    monkeypatch.setattr(framecheck, "frame_findings", lambda _ctx, _frame: [])
    monkeypatch.setattr(framecheck, "overlap_findings", lambda _files, _key, _frame: [])
    monkeypatch.setattr(framecheck, "recorded_findings", lambda _ctx, _files, _key, _frame: [])
    other = extspecs.SUiCheck("Old", lambda *_a: [SFrameFinding("text", "old")], kinds=("old",))
    monkeypatch.setattr(features, "extensions", lambda _point: {"old": other})
    assert checkdock.run_checks(SOURCE, None, None, "widget", {}, None, None) == []


def test_a_source_gives_its_own_checks_and_one_without_has_none_of_the_layouts(monkeypatch):
    monkeypatch.setattr(features, "extensions", lambda _point: {})
    seen = []
    own = SUiSource(
        "fake",
        "l",
        "t",
        (),
        lambda shell: None,
        checks=lambda _ctx, _files, key, _frame, root: seen.append(root) or [SFrameFinding("fake", key)],
    )
    bare = SUiSource("bare", "l", "t", (), lambda shell: None)
    assert [row.message for row in checkdock.run_checks(own, None, None, "widget", {"r": 1}, None, None)] == ["widget"]
    assert seen == [{"r": 1}]  # the source is given the open file's root, for the checks that follow its references
    assert checkdock.run_checks(bare, None, None, "widget", {}, None, None) == []


def test_a_check_registered_for_a_source_runs_for_that_source_only(monkeypatch):
    spec = extspecs.SUiCheck("Fake", lambda *_a: [SFrameFinding("text", "ran")], kinds=("fake",))
    monkeypatch.setattr(features, "extensions", lambda _point: {"fake": spec})
    own = SUiSource("fake", "l", "t", (), lambda shell: None)
    assert [row.message for row in checkdock.run_checks(own, None, None, "widget", {}, None, None)] == ["ran"]
    assert (
        checkdock.run_checks(SUiSource("other", "l", "t", (), lambda shell: None), None, None, "widget", {}, None, None)
        == []
    )

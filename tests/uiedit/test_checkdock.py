"""The Layout checks dock's run (uiedit/checkdock): a registered check that fails becomes a row of its own, and the
layout's own findings stand."""

from __future__ import annotations

import pytest

from annotoolbox.suite import extspecs, features
from annotoolbox.uicore.framerules import SFrameFinding
from annotoolbox.uiengine import framecheck

checkdock = pytest.importorskip("annotoolbox.uiedit.checkdock")


def test_a_failing_registered_check_is_a_row_and_the_layouts_findings_stand(monkeypatch):
    def broken(_settings, _key, _root, _frame):
        raise OSError("the record cannot be read")

    found = SFrameFinding("text", "too wide")
    monkeypatch.setattr(framecheck, "frame_findings", lambda _ctx, _frame: [found])
    monkeypatch.setattr(framecheck, "overlap_findings", lambda _files, _key, _frame: [])
    monkeypatch.setattr(framecheck, "recorded_findings", lambda _ctx, _files, _key, _frame: [])
    monkeypatch.setattr(features, "extensions", lambda _point: {"broken": extspecs.SUiCheck("Broken", broken)})
    rows = checkdock.run_checks(None, None, "widget", {}, None, None)
    assert rows[0] is found and rows[1].check == "failed" and "OSError: the record cannot be read" in rows[1].message


def test_a_check_for_another_kind_of_page_does_not_run(monkeypatch):
    monkeypatch.setattr(framecheck, "frame_findings", lambda _ctx, _frame: [])
    monkeypatch.setattr(framecheck, "overlap_findings", lambda _files, _key, _frame: [])
    monkeypatch.setattr(framecheck, "recorded_findings", lambda _ctx, _files, _key, _frame: [])
    other = extspecs.SUiCheck("Old", lambda *_a: [SFrameFinding("text", "old")], kinds=("old",))
    monkeypatch.setattr(features, "extensions", lambda _point: {"old": other})
    assert checkdock.run_checks(None, None, "widget", {}, None, None) == []

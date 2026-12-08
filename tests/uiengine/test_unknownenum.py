"""An enum nobody knows (uiengine/scope): with the placeholders off it stays unknown through the operators and what
depends on it is reported as set at run time; with them on its first entry stands in, marked as a placeholder."""

from __future__ import annotations

import uuid

import pytest
from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import arrange_files, image_node, root_node

from annotoolbox.formats import phoenixedit
from annotoolbox.uiengine import enumoperators, layout, operators, scope, scopevalues, viewmodels

FILE = str(uuid.uuid5(uuid.NAMESPACE_URL, "unknown-enum"))
VISIBLE = phoenixedit.BUILTIN["Visible"]
FIELD = 0x2891C796  # a field of a game object nobody fills
FIRST = 7  # the enum's first entry
INVERT = next(guid for guid, found in operators.OPERATORS.items() if found.name == "LogicalInvert")


@pytest.fixture
def files(tmp_path, monkeypatch):
    """``Flag`` from an enum operator on a game value; ``Page`` shows by the flag, ``Other`` by its inverse."""
    monkeypatch.setattr(scope, "first_entry", lambda ctx, asset: FIRST)
    monkeypatch.setattr(
        enumoperators, "outputs",
        lambda operator, node, count, entry, root_of: None if entry is None else [entry == FIRST],
    )  # fmt: skip
    root = root_node(FILE)
    wf = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    page, other = image_node("Page"), image_node("Other", (0.0, 100.0, 0.0))
    wf.add_instance(page)
    wf.add_instance(other)
    data = wf.add_property("Data", "gameobject")
    wf.add_property("Flag", "bool", False)
    wf.bind(wf.end(None, [data, FIELD]), wf.own("Flag"), scopevalues.ENUM_BOOLEAN)
    wf.bind(wf.own("Flag"), wf.end(page, [VISIBLE]))
    wf.bind(wf.own("Flag"), wf.end(other, [VISIBLE]), INVERT)
    wf.finish("unknown-enum")
    return arrange_files(tmp_path, **{FILE: root})


def _placed(files, is_filling: bool, **view):
    samples = viewmodels.CSamples()
    samples.m_should_fill = is_filling
    ctx = layout.CContext(files, samples, **view)
    frame = layout.place(FILE, files.root(FILE), ctx)
    return frame, samples


def test_without_placeholders_the_unknown_goes_through_the_operators_and_is_reported(files):
    frame, samples = _placed(files, False)
    assert len([i for i in frame.items if i.kind == "image"]) == 2  # both as the file stores them: nothing decided
    assert sorted(ghost.name for ghost in frame.ghosts) == ["Other", "Page"]
    assert all(ghost.is_set_at_run_time and ghost.owner in frame.boxes for ghost in frame.ghosts)
    assert not samples.m_generated
    assert _placed(files, False, m_is_design_view=False)[0].ghosts == []
    assert _placed(files, False, m_play={})[0].ghosts == []


def test_with_placeholders_the_first_entry_stands_in_and_is_marked(files):
    frame, samples = _placed(files, True)
    assert len([i for i in frame.items if i.kind == "image"]) == 1 and frame.ghosts == []  # Page shows, Other hides
    (key,) = [key for key in samples.m_generated if samples.m_values[key] == FIRST]
    assert key.endswith(f"/{FIELD:08x}") and key in samples.m_seen
    samples.set(key, 9)  # a value of the author's: used, and no longer a placeholder
    frame = layout.place(FILE, files.root(FILE), layout.CContext(files, samples))
    assert len([i for i in frame.items if i.kind == "image"]) == 1 and key not in samples.m_generated

"""The ``TextSizing`` component: it reports the scene's text sizing factor, and a label's font size follows that factor
(1 in every scene shown, so they measure nothing here)."""

from __future__ import annotations

import pytest
from tests.uiedit.uieditfakes import scene_instance
from tests.uiengine.components.componentfakes import view_of

from annotoolbox.formats import phoenixfields as fields
from annotoolbox.uiengine import labels, layout
from annotoolbox.uiengine.components import lookup
from annotoolbox.uiengine.components import textsizing as t

STYLE = {"style": True}  # stands for a text style file's root


def _ctx(factor: float | None = None) -> layout.CContext:
    ctx = layout.CContext(None)
    ctx.root = lambda _key: STYLE  # type: ignore[method-assign]
    ctx.tint = lambda *_args: (255, 255, 255)  # type: ignore[method-assign]
    if factor is not None:
        ctx.m_text_sizing = factor
    return ctx


@pytest.fixture
def style_size(monkeypatch):
    real = fields.get

    def get(node, name, default=None):
        return {"Size": 20.0}.get(name, default) if node is STYLE else real(node, name, default)

    monkeypatch.setattr(labels.phoenixfields, "get", get)


def test_the_factor_is_1_unless_the_scene_says_otherwise():
    assert layout.CContext(None).m_text_sizing == 1.0
    assert t.TEXT_SIZING_FACTOR in lookup.KINDS[t.TEXT_SIZING_GUID].outputs


def test_the_component_reports_the_scenes_factor():
    view = view_of(t.TEXT_SIZING_GUID)
    view.scope.m_ctx.m_text_sizing = 1.25
    assert lookup.computed(view.scope, "target", view.node, (view.uid, t.TEXT_SIZING_FACTOR)) == 1.25


def test_a_label_scales_its_font_size_by_the_factor(style_size):
    node = scene_instance("41a404e5", "Caption")
    assert labels.text_style(_ctx(), node).size == 20.0
    assert labels.text_style(_ctx(1.0), node).size == 20.0
    assert labels.text_style(_ctx(1.5), node).size == 30.0


def test_a_labels_own_factor_wins_over_the_scenes(style_size):
    node = scene_instance("41a404e5", "Caption")
    own = {(t.OWN_FACTOR,): 2.0}
    assert labels.text_style(_ctx(1.5), node, own).size == 40.0
    assert labels.text_style(_ctx(1.5), node, {(t.OWN_FACTOR,): 0.0}).size == 30.0  # no usable factor: the scene's


def test_the_component_on_a_label_reports_the_labels_own_factor_else_the_scenes():
    label = scene_instance("41a404e5", "Caption")
    view = view_of(t.TEXT_SIZING_GUID, node=label)
    view.scope.m_ctx.m_text_sizing = 1.25
    assert lookup.computed(view.scope, "target", view.node, (view.uid, t.TEXT_SIZING_FACTOR)) == 1.25
    own = view_of(t.TEXT_SIZING_GUID, writes={t.OWN_FACTOR: 1.75}, node=scene_instance("41a404e5", "Caption"))
    own.scope.m_ctx.m_text_sizing = 1.25
    assert lookup.computed(own.scope, "target", own.node, (own.uid, t.TEXT_SIZING_FACTOR)) == 1.75
    other = view_of(t.TEXT_SIZING_GUID, writes={t.OWN_FACTOR: 1.75})  # a picture: the scene's factor
    other.scope.m_ctx.m_text_sizing = 1.25
    assert lookup.computed(other.scope, "target", other.node, (other.uid, t.TEXT_SIZING_FACTOR)) == 1.25


def test_the_factor_is_one_of_the_conditions_the_kept_results_depend_on():
    assert _ctx(1.0).conditions() != _ctx(2.0).conditions()

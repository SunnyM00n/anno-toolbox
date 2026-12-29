"""guiold.viewmodel: the old interface page's data with no window."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

from annotoolbox.guiold import viewmodel


def test_a_mapping_value_becomes_a_row_with_children_and_the_rest_text():
    rows = [("a", 1), ("b", {"x": 2, "y": {"z": 3}})]
    assert viewmodel.tree_rows(rows) == [("a", "1", []), ("b", "", [("x", "2", []), ("y", "", [("z", "3", [])])])]


def test_a_template_shows_kind_name_templates_then_its_props():
    widget = SimpleNamespace(kind="Window", path_id="main", templates=["t1", "t2"], props={"Color": "red"})
    rows = viewmodel.template_rows(widget)
    assert [value for _key, value in rows] == ["Window", "main", "t1, t2", "red"]


def test_a_typed_text_is_an_edit_of_the_stored_text_and_a_widget_without_id_has_none():
    node = SimpleNamespace(widget=SimpleNamespace(uid=7))
    edit = viewmodel.text_edit(node, "hi")
    assert edit is not None and edit.node_id == "7" and edit.key == "TEXT" and edit.value == "hi"
    assert viewmodel.text_edit(SimpleNamespace(widget=SimpleNamespace(uid=None)), "hi") is None


def test_a_screenshot_must_have_the_dialogs_shape():
    assert viewmodel.fits_screen((1080, 1920), (1920.0, 1080.0))
    assert not viewmodel.fits_screen((1080, 1280), (1920.0, 1080.0))
    assert not viewmodel.fits_screen((1080, 1920), (1920.0, 0.0))  # no screen height: no fit, no division by zero


def test_the_comparison_reads_the_covered_pixels_of_a_drawn_dialog(monkeypatch):
    seen = {}
    monkeypatch.setattr(viewmodel.boxcompare, "compare_boxes", lambda *a, **k: seen.setdefault("boxes", "B"))
    monkeypatch.setattr(
        viewmodel.pixelcompare, "compare", lambda rgb, game, cover, boxes: (rgb.shape, cover.max(), boxes)
    )
    texels = np.full((2, 3, 4), 255, np.uint8)
    root = SimpleNamespace(name="r", walk=lambda: [SimpleNamespace(name="n")])
    out = viewmodel.compare_drawn(texels, np.zeros((2, 3, 3), np.uint8), object(), root, 1.0, (0.0, 0.0))
    assert out == ((2, 3, 3), 1.0, "B")


def test_the_module_loads_without_numpy_and_only_the_comparison_needs_it(monkeypatch):
    import importlib
    import sys

    monkeypatch.setitem(sys.modules, "numpy", None)  # an install without the extra
    monkeypatch.delitem(sys.modules, "annotoolbox.guiold.viewmodel", raising=False)
    fresh = importlib.import_module("annotoolbox.guiold.viewmodel")
    assert fresh.tree_rows([("a", 1)]) == [("a", "1", [])]
    with pytest.raises(ImportError):
        fresh.compare_drawn(None, None, None, SimpleNamespace(walk=lambda: []), 1.0, (0.0, 0.0))

"""``uiedit/previewmenus``: View > Sample values for variables is off by default, is kept in the settings and lays the
preview out again."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication, QMenu

from annotoolbox.uiedit import phoenixsource, previewmenus


def test_the_variables_switch_is_off_by_default_kept_and_applied():
    _app = QApplication.instance() or QApplication([])
    views: list = []
    window = SimpleNamespace(
        settings=SimpleNamespace(apps={}),
        m_source=phoenixsource.registered(),
        preview=SimpleNamespace(set_backend=lambda _backend: None, drawn_by=SimpleNamespace(connect=lambda _f: None)),
        m_ctx=object(),
        _set_view=lambda **values: views.append(values),
    )
    menu = QMenu()
    previewmenus.install(window, menu)
    action = window.sample_variables_action
    assert not action.isChecked() and previewmenus.kept_variables(window) == "written"
    assert "&" in action.text()  # an access key
    action.trigger()
    assert views[-1] == {"variables": "sample"} and previewmenus.kept_variables(window) == "sample"
    action.trigger()
    assert views[-1] == {"variables": "written"} and previewmenus.kept_variables(window) == "written"


def test_the_interface_size_is_one_of_the_options_factors_kept_and_applied():
    _app = QApplication.instance() or QApplication([])
    views: list = []
    window = SimpleNamespace(
        settings=SimpleNamespace(apps={}),
        m_source=phoenixsource.registered(),
        preview=SimpleNamespace(set_backend=lambda _backend: None, drawn_by=SimpleNamespace(connect=lambda _f: None)),
        m_ctx=SimpleNamespace(m_ui_scaling=1.0, m_variables="written"),
        _set_view=lambda **values: views.append(values),
    )
    assert previewmenus.kept_interface_size(window) == 1.0
    previewmenus.set_interface_size(window, 1.125)
    assert views[-1] == {"ui_scaling": 1.125} and previewmenus.kept_interface_size(window) == 1.125
    window.m_source = SimpleNamespace(apply_shape=lambda ctx, shape: None, shapes=window.m_source.shapes)
    previewmenus.apply_kept(window)
    assert window.m_ctx.m_ui_scaling == 1.125  # a new context takes the kept size
    previewmenus.kept(window)["interface_size"] = 3.0  # not an option of the game: the default
    assert previewmenus.kept_interface_size(window) == 1.0

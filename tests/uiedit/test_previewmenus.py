"""``uiedit/previewmenus``: View > Sample values for variables is off by default, is kept in the settings and lays the
preview out again."""

from __future__ import annotations

import os
from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication, QMenu

from annotoolbox.uiedit import previewmenus

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def test_the_variables_switch_is_off_by_default_kept_and_applied():
    _app = QApplication.instance() or QApplication([])
    views: list = []
    window = SimpleNamespace(
        settings=SimpleNamespace(apps={}),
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

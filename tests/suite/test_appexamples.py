"""The plugin examples in ``docs/examples/apps/`` load against ``suite.appapi`` as a user's app would: the
public docs import the Toolbox as ``annotoolbox``, which the export names the package; here it is the same package."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

import annotoolbox
from annotoolbox.suite import appapi
from annotoolbox.suite import settings as st
from annotoolbox.suite.apps import appplugins

EXAMPLES = Path(__file__).resolve().parents[2] / "docs/examples/apps"


@pytest.fixture
def public_names(monkeypatch):
    """``annotoolbox`` as the exported package is named, and the loader's own bookkeeping put back afterwards."""
    suite_module = sys.modules["annotoolbox.suite"]
    for name, module in (
        ("annotoolbox", annotoolbox),
        ("annotoolbox.suite", suite_module),
        ("annotoolbox.suite.appapi", appapi),
    ):
        monkeypatch.setitem(sys.modules, name, module)
    monkeypatch.setattr(sys, "path", list(sys.path))
    before = set(sys.modules)
    yield
    for name in set(sys.modules) - before:
        if name.startswith("anno_toolbox_app_"):
            del sys.modules[name]


def test_every_example_loads_and_is_taken_by_the_toolbox(public_names):
    found = appplugins.from_folder(EXAMPLES, set())
    assert {item.id for item in found} == {"folder:hello-app", "folder:hello-program"}
    assert [(item.id, item.status, item.error) for item in found if item.status != appplugins.OK] == []
    python = next(item for item in found if item.kind == appplugins.PYTHON)
    assert isinstance(python.app, appapi.SExternalApp) and appapi.refusal(python.app.api_version) == ""


def test_the_python_example_builds_its_page_from_a_context(public_names, qt, tmp_path):
    from PySide6.QtWidgets import QWidget

    python = next(item for item in appplugins.from_folder(EXAMPLES, set()) if item.kind == appplugins.PYTHON)
    context = appapi.CAppContext("hello-app", st.CSettings(workspace=str(tmp_path)), tmp_path / "settings.json")
    page = python.app.make(context)
    assert isinstance(page, QWidget) and page.can_close() is True

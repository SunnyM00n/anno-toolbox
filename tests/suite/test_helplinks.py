"""The documents the Toolbox's windows point to exist (docs/README.md): the setup page's link-helper guide."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from annotoolbox.suite.shell import setuppage
from annotoolbox.suite.update import updates

REPO = Path(__file__).resolve().parents[2]


def test_the_guide_the_setup_page_names_is_a_document_of_the_folder():
    guide = setuppage.GUIDE
    assert guide.startswith("docs/") and guide.endswith(".md")
    assert (REPO / guide).is_file()


def test_the_guide_link_is_a_page_of_the_release_repository(monkeypatch):
    monkeypatch.setattr(updates, "enabled", lambda: True)
    url = setuppage.guide_url()
    assert url == f"https://github.com/{updates.RELEASES}/blob/main/{setuppage.GUIDE}"


def test_no_link_is_made_without_a_release_page(monkeypatch):
    monkeypatch.setattr(updates, "enabled", lambda: False)
    assert setuppage.guide_url() == ""


def test_the_exported_guide_path_is_a_document_of_the_export():
    exported = setuppage.GUIDE.replace("docs/", "docs/", 1)
    assert exported.startswith("docs/")
    source = REPO / "docs" / "toolbox"  # the export carries this folder as its docs/
    folder = source if source.is_dir() else REPO / "docs"
    assert (folder / exported.removeprefix("docs/")).is_file()

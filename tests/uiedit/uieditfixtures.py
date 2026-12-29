"""The UI editor's fixtures: a game tree with scene and widget files, the same composed, and the editor's window on it.

A folder that asks for them imports them in its ``conftest.py``; a test file of another folder imports the ones it
asks for. They are not in ``tests/conftest.py``: that would tie every test to the UI editor's modules."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from annotoolbox.sources import gametree


@pytest.fixture
def ui_tree(tmp_path: Path):
    # the UI engine needs numpy, which the light install lacks: imported here, so a test that asks for it skips
    from tests.uiedit.uieditfakes import GEN, IMAGE, WIDGET, image_file, scene_file, widget_file

    from annotoolbox.uiengine import layout as layout_uiedit

    gen = tmp_path / "game" / GEN
    gen.mkdir(parents=True)
    (gen / WIDGET).write_bytes(widget_file())
    (gen / IMAGE).write_bytes(image_file())
    (gen / "testscene").write_bytes(scene_file())
    texts = tmp_path / "game" / "data/base/config/gui/texts_english.xml"
    texts.parent.mkdir(parents=True)
    line = int("A010D06813984305", 16) - (1 << 64)
    texts.write_text(
        f"<TextExport><Texts><Text><LineId>{line}</LineId><Text>Tom &amp; Jerry</Text></Text></Texts></TextExport>"
    )
    pwl = tmp_path / "game" / "data/ui/pwl/components/pivot_c7b1e237.json"
    pwl.parent.mkdir(parents=True)
    pwl.write_text(json.dumps({"PhoenixAssetData": {"Object": {
        "ObjectID": "C7B1E237-0000-0000-0000-000000000000", "Name": "ProportionalPivotPoint", "FolderPath": "Layouts",
        "Description": "The pivot as a <Bold>fraction</Bold>.", "CustomProperties": [{"Object": {
            "UniqueId": layout_uiedit.PPP_VALUE, "PropertyName": "ProportionalPivotPoint", "PropertyType": "CustomPropertyType_Vector3",
            "Description": "x and y fractions"}}]}}}))  # fmt: skip
    return gametree.loose_tree(tmp_path / "game")


@pytest.fixture
def composed(tmp_path):
    from tests.uiedit import uieditfakes as fakes

    from annotoolbox.uiengine import uifiles

    gen = tmp_path / "game" / fakes.GEN
    gen.mkdir(parents=True)
    files = {fakes.INNER: fakes.inner_file(), fakes.OUTER: fakes.outer_file(), fakes.LIST: fakes.list_file()}
    files |= {fakes.IMAGE: fakes.image_file(), "composed": fakes.composed_scene_file()}
    for key, data in files.items():
        (gen / key).write_bytes(data)
    return uifiles.CUiFiles(gametree.loose_tree(tmp_path / "game"))


@pytest.fixture
def scene_files(request):
    """A scene composed of widget files (the fixture ``composed`` of ``test_uiedit_compose``)."""
    return request.getfixturevalue("composed")


@pytest.fixture
def window(qt, scene_files, tmp_path):
    """The UI editor's window on the composed scene, its first layout done."""
    pytest.importorskip("PySide6")
    from tests.uiedit.uieditfakes import settle_window

    from annotoolbox.suite.settings import CSettings
    from annotoolbox.uiedit.uiwindow import CUiWindow, _CGame

    w = CUiWindow(CSettings(workspace=str(tmp_path / "ws"), project=str(tmp_path / "proj")))
    w._opened("anno117", "", _CGame("anno117", scene_files.m_tree, None))
    w.qt = qt
    yield w
    settle_window(w)
    for doc in w.m_docs.values():
        doc.m_undo.mark_clean()  # closing asks about unsaved edits otherwise
    settle_window(w)  # and the layout that starts ends before the window closes: no thread outlives the test
    w.close()
    qt.processEvents()

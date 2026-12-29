"""File > Export of the object builder (``objbuild.exportmenu``): the assembled object as one glTF and the object with
its files, both from the edits of the moment, with the status line and the report; offscreen, the dialogs answered."""

from __future__ import annotations

import json
import threading
import time

import pytest
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
from tests.objbuild.objbuildfakes import HOUSE_CFG as HOUSE
from tests.objbuild.objbuildfakes import objbuild_game as game  # noqa: F401
from tests.objbuild.objbuildfakes import window_on

from annotoolbox.exporting import assembly
from annotoolbox.formats import gltf
from annotoolbox.infra import i18n
from annotoolbox.infra.i18n import trn
from annotoolbox.models.cfg import cfgdoc
from annotoolbox.objbuild import objexport
from annotoolbox.suite.background import CStopped
from annotoolbox.suite.widgets import inform

SHARED_CFG = "shared/base/house/house.cfg"


def lift(window, height: str) -> None:
    """An unsaved edit: the house's height."""
    document = window.m_object_doc.document("cfg")
    node = next(n for n in document.root.iter() if n.name == "Position.y")
    window.m_object_doc.apply("cfg", cfgdoc.set_value(node, height))


def settle(window, qt, until, seconds: float = 20.0) -> None:
    """Let the job's thread and its callbacks run until ``until()`` holds."""
    end = time.monotonic() + seconds
    while not until() and time.monotonic() < end:
        window.m_background.join(0.05)
        qt.processEvents()
        time.sleep(0.01)
    assert until(), window.statusBar().currentMessage()


@pytest.fixture
def reports(monkeypatch):
    """The export report (the details of the InfoBar), not posted."""
    seen: list[str] = []
    monkeypatch.setattr(inform, "tell", lambda _window, _key, _severity, _text, detail="": seen.append(detail))
    return seen


def test_the_object_is_one_gltf_as_edited_with_a_report(qt, game, tmp_path, monkeypatch, reports):  # noqa: F811
    window = window_on(game, tmp_path, HOUSE)
    lift(window, "2.5")  # not saved: the export reads the document, not the game's file
    target = tmp_path / "chosen" / "house.glb"
    target.parent.mkdir()
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_a, **_k: (str(target), ""))
    window.m_export.export_model()
    assert not window.m_export.m_model_action.isEnabled()  # one job at a time
    settle(window, qt, lambda: target.is_file())
    settle(window, qt, lambda: window.m_export.m_model_action.isEnabled())
    doc, _blob = gltf.parse_glb(target.read_bytes())
    meshes = [node for node in doc["nodes"] if "mesh" in node]
    assert len(meshes) == 2  # the house file's two meshes
    assert {node["matrix"][13] for node in meshes if "matrix" in node} == {2.5}  # the edit, y is not mirrored
    assert "house.glb" in window.statusBar().currentMessage()
    (report,) = reports
    assert trn("objects.export_not_sequences", 1) in report and "info file" in report and "feedback file" in report
    assert "wall.psd" in report  # the texture the files do not hold
    assert window.m_settings.apps["objects"]["export_folder"] == str(target.parent)
    window.m_object_doc.m_undo.mark_clean()
    window.close()


def test_the_game_is_untouched_and_a_cancelled_dialog_exports_nothing(qt, game, tmp_path, monkeypatch):  # noqa: F811
    window = window_on(game, tmp_path, HOUSE)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_a, **_k: ("", ""))
    window.m_export.export_model()
    assert window.m_export.m_model_action.isEnabled() and window.m_export.m_talk is None
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_a, **_k: "")
    window.m_export.export_files()
    assert window.m_export.m_files_action.isEnabled()
    window.close()


def test_without_an_open_object_the_status_line_says_so_and_no_dialog_opens(qt, game, tmp_path, monkeypatch):  # noqa: F811
    window = window_on(game, tmp_path)
    asked = []
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_a, **_k: asked.append("save") or ("", ""))
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_a, **_k: asked.append("folder") or "")
    window.m_export.export_model()
    assert window.statusBar().currentMessage() == i18n.tr("objects.export_open_first")
    window.m_export.export_files()
    assert asked == []
    window.close()


@pytest.mark.parametrize(
    ("failure", "said"),
    [(CStopped(), "objects.export_stopped"), (OSError("disk full"), "disk full")],
)
def test_a_stopped_or_failed_export_says_so_on_the_status_line(qt, game, tmp_path, monkeypatch, failure, said):  # noqa: F811
    window = window_on(game, tmp_path, HOUSE)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_a, **_k: (str(tmp_path / "x.glb"), ""))

    def failing(*_args, **_kwargs):
        raise failure

    monkeypatch.setattr(assembly, "assemble", failing)
    window.m_export.export_model()
    settle(window, qt, lambda: window.m_export.m_model_action.isEnabled())
    expected = i18n.tr(said) if said.startswith("objects.") else said
    assert expected in window.statusBar().currentMessage() and not (tmp_path / "x.glb").exists()
    window.close()


def test_the_object_with_its_files_goes_into_the_folder_edited_and_indexed(qt, game, tmp_path, monkeypatch):  # noqa: F811
    window = window_on(game, tmp_path, HOUSE)
    lift(window, "2.5")
    out = tmp_path / "out"
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_a, **_k: str(out))
    monkeypatch.setattr(QMessageBox, "information", lambda *_a, **_k: None)  # the run's summary
    window.m_export.export_files()
    settle(window, qt, lambda: window.m_export.m_files_action.isEnabled())
    assert b"<Position.y>2.5" in (out / SHARED_CFG).read_bytes()  # the edits, as stored beside the game's
    assert b"<Position.y>2.5" not in game.read(SHARED_CFG)
    assert (out / "data/base/house/house.ifo").is_file() and (out / "data/base/house/house.fc").is_file()
    mesh = out / "shared/base/house/rdm/house_lod0.rdm"
    assert mesh.read_bytes() == game.read("shared/base/house/rdm/house_lod0.rdm")  # as stored
    assert (out / "shared/base/house/rdm/house_lod0.glb").is_file()  # and in its converted form
    listed = {entry["source"] for entry in json.loads((out / "index.json").read_text(encoding="utf-8"))}
    assert SHARED_CFG in listed and "shared/base/house/rdm/house_lod0.rdm" in listed
    assert str(out) in window.statusBar().currentMessage()
    window.m_object_doc.m_undo.mark_clean()
    window.close()


def test_an_export_again_replaces_the_files_of_the_earlier_one(qt, game, tmp_path, monkeypatch):  # noqa: F811
    window = window_on(game, tmp_path, HOUSE)
    out = tmp_path / "out"
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_a, **_k: str(out))
    monkeypatch.setattr(QMessageBox, "information", lambda *_a, **_k: None)
    window.m_export.export_files()
    settle(window, qt, lambda: window.m_export.m_files_action.isEnabled())
    assert b"<Position.y>2.5" not in (out / SHARED_CFG).read_bytes()
    lift(window, "2.5")
    window.m_export.export_files()
    settle(window, qt, lambda: window.m_export.m_files_action.isEnabled())
    assert b"<Position.y>2.5" in (out / SHARED_CFG).read_bytes()
    window.m_object_doc.m_undo.mark_clean()
    window.close()


def test_the_scene_and_the_file_list_are_made_off_the_windows_thread(qt, game, tmp_path, monkeypatch):  # noqa: F811
    window = window_on(game, tmp_path, HOUSE)
    out = tmp_path / "out"
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_a, **_k: str(out))
    monkeypatch.setattr(QMessageBox, "information", lambda *_a, **_k: None)
    threads: dict[str, object] = {}
    scene, listed = window.m_object_doc.scene, objexport.referenced_files

    def scene_on_thread(*args, **kwargs):
        threads["scene"] = threading.current_thread()
        return scene(*args, **kwargs)

    def listed_on_thread(*args, **kwargs):
        threads["files"] = threading.current_thread()
        return listed(*args, **kwargs)

    monkeypatch.setattr(window.m_object_doc, "scene", scene_on_thread)
    monkeypatch.setattr(objexport, "referenced_files", listed_on_thread)
    window.m_export.export_files()
    assert not window.m_export.m_files_action.isEnabled()  # busy from the moment the folder is chosen
    settle(window, qt, lambda: window.m_export.m_files_action.isEnabled())
    assert set(threads) == {"scene", "files"}
    assert all(thread is not threading.main_thread() for thread in threads.values())
    window.m_object_doc.m_undo.mark_clean()
    window.close()


def test_a_config_that_does_not_read_ends_the_job_and_says_so(qt, game, tmp_path, monkeypatch):  # noqa: F811
    window = window_on(game, tmp_path, HOUSE)
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_a, **_k: str(tmp_path / "out"))

    def unreadable(*_args, **_kwargs):
        raise ValueError("no mesh")

    monkeypatch.setattr(window.m_object_doc, "scene", unreadable)
    window.m_export.export_files()
    settle(window, qt, lambda: window.m_export.m_files_action.isEnabled())
    assert i18n.tr("objects.config_not_draw", kind="ValueError", error="no mesh") in window.statusBar().currentMessage()
    window.m_object_doc.m_undo.mark_clean()
    window.close()


@pytest.mark.parametrize("code", ["en", "de"])
def test_the_export_entries_have_access_keys_of_their_own_in_the_file_menu(qt, game, tmp_path, monkeypatch, code):  # noqa: F811
    monkeypatch.setenv(i18n.ENV_VAR, code)
    i18n.use(code)
    try:
        window = window_on(game, tmp_path)
        file_menu = window.menuBar().actions()[0].menu()
        export = next(a.menu() for a in file_menu.actions() if a.menu() is not None and "xport" in a.text())
        assert len(export.actions()) == 3  # the two exports and Save picture, which sits under Export too
        texts = [a.text() for a in export.actions()][:2]
        keys = [text.split("&", 1)[1][0].lower() for text in texts]
        assert (
            len(texts) == 2
            and len(set(keys)) == 2
            and "&" in next(a.text() for a in file_menu.actions() if a.menu() is export)
        )
        window.close()
    finally:
        i18n.use("en")
    QApplication.processEvents()

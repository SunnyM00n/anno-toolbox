"""The view's model library (``render.modellibrary``): what it keeps of the models' readiness."""

from __future__ import annotations

import threading

import numpy as np

from annotoolbox.render import modellibrary
from annotoolbox.render.modellibrary import CModelLibrary


def _library() -> CModelLibrary:
    """A library with one resolved config whose one part's mesh has loaded, without a pool or an editor."""
    library = object.__new__(CModelLibrary)
    library._m_lock, library._m_ready, library._m_full = threading.Lock(), set(), None
    library._m_parts, library._m_meshes = {"a.cfg": [{"mesh_key": "m"}]}, {"m": [("vertices", "indices")]}
    library._m_boxes, library._m_users, library._m_decal_maps, library._m_textures = {}, {}, set(), {}
    library.m_changed = threading.Event()
    return library


def test_a_ready_model_stays_ready_until_what_loads_in_full_changes():
    """``ready`` was worked out for every batch at each look of the status bar: 0.3 s of a continental island's window
    each time (performance.md 6, item 2). Once ready, a model stays so until ``set_full`` changes what loads in full."""
    library = _library()
    assert library.ready("a.cfg") and not library.ready("b.cfg")
    library._m_parts["a.cfg"] = None  # what ``ready`` reads is not asked again
    assert library.ready("a.cfg")
    library._m_parts["a.cfg"] = [{"mesh_key": "m"}]
    library.set_full(set())  # the model now loads its boxes alone: it waits for them
    assert not library.ready("a.cfg")
    library._m_boxes["m"] = ["box"]
    assert library.ready("a.cfg")


class FakeBoxEditor:
    """The editor's table of boxes over a dict, and the meshes it reads; it counts the meshes read."""

    def __init__(self, primitives: list) -> None:
        self.m_table: dict[str, bytes] = {}
        self.m_primitives, self.m_reads = primitives, 0

    def kept_box(self, key: str, _path: str) -> bytes | None:
        return self.m_table.get(key)

    def keep_box(self, key: str, _path: str, data: bytes) -> None:
        self.m_table[key] = data

    def mesh_glb(self, _path: str) -> bytes:
        self.m_reads += 1
        return b"glb"


def _mesh_library(editor: FakeBoxEditor, monkeypatch) -> CModelLibrary:
    library = _library()
    library.m_editor, library._m_boxes, library._m_meshes = editor, {}, {}
    monkeypatch.setattr(modellibrary, "read_glb", lambda _glb: editor.m_primitives)
    return library


def _primitive(columns: int = 12) -> tuple:
    vertices = np.zeros((3, columns), "f4")
    vertices[:, :3] = [[-1.5, 0.25, 2.0], [3.0, -4.0, 0.5], [0.0, 7.5, -2.5]]
    vertices[:, 8:10] = 0.125
    return vertices, np.arange(3, dtype="u4")


def test_a_box_from_the_table_equals_the_one_made_from_the_mesh(monkeypatch):
    monkeypatch.setenv(modellibrary.BOX_TABLE_ENV, "1")
    primitives = [_primitive()]
    editor = FakeBoxEditor(primitives)
    library = _mesh_library(editor, monkeypatch)
    library._load_box("glb:a.rdm", "a.rdm")
    assert editor.m_reads == 1 and len(editor.m_table["glb:a.rdm"]) == 28
    library._m_boxes.clear()
    library._load_box("glb:a.rdm", "a.rdm")  # the table's: no mesh read
    assert editor.m_reads == 1
    (kept_vertices, kept_indices), (made_vertices, made_indices) = (
        library._m_boxes["glb:a.rdm"][0],
        modellibrary.box_mesh(primitives)[0],
    )
    assert kept_vertices.tobytes() == made_vertices.tobytes() and kept_indices.tobytes() == made_indices.tobytes()


def test_without_the_switch_the_table_is_not_asked_and_an_empty_mesh_is_not_kept(monkeypatch):
    monkeypatch.delenv(modellibrary.BOX_TABLE_ENV, raising=False)
    editor = FakeBoxEditor([_primitive()])
    library = _mesh_library(editor, monkeypatch)
    library._load_box("glb:a.rdm", "a.rdm")
    assert editor.m_table == {} and editor.m_reads == 1
    monkeypatch.setenv(modellibrary.BOX_TABLE_ENV, "1")
    empty = FakeBoxEditor([])
    library = _mesh_library(empty, monkeypatch)
    library._load_box("glb:b.rdm", "b.rdm")
    assert empty.m_table == {} and library._m_boxes["glb:b.rdm"] == []


def test_a_damaged_box_entry_is_made_again(monkeypatch):
    monkeypatch.setenv(modellibrary.BOX_TABLE_ENV, "1")
    editor = FakeBoxEditor([_primitive()])
    editor.m_table["glb:a.rdm"] = b"short"
    library = _mesh_library(editor, monkeypatch)
    library._load_box("glb:a.rdm", "a.rdm")
    assert editor.m_reads == 1 and len(editor.m_table["glb:a.rdm"]) == 28


def test_a_banners_box_is_never_taken_from_or_put_in_the_table(monkeypatch):
    monkeypatch.setenv(modellibrary.BOX_TABLE_ENV, "1")
    editor = FakeBoxEditor([_primitive()])
    library = _mesh_library(editor, monkeypatch)
    monkeypatch.setattr(library, "_read_mesh", lambda _key, _path: [_primitive()])
    library._load_box("banner:a.rdm", "a.rdm")
    assert editor.m_table == {} and "banner:a.rdm" in library._m_boxes

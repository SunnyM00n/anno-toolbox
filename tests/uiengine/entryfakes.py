"""A synthetic scene with a TextField and a SearchInput, laid out in Play mode (the text entry's tests share it)."""

from __future__ import annotations

import uuid

from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import GEN, IMAGE, image_file, root_node, template_container
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import ui_file_bytes as _write

from annotoolbox.formats import phoenix, phoenixedit
from annotoolbox.sources import gametree
from annotoolbox.uiengine import layout, playstate, uifiles, viewmodels

FIELD_TYPE = "9e09a49e-9a9d-4ce5-a9ac-fa0ae0ab67de"
SEARCH_TYPE = "ee3ad051-417d-4d4e-9708-f513173d4ec9"
FIELD, SEARCH = (str(uuid.uuid5(uuid.NAMESPACE_URL, f"entry-{n}")) for n in ("field", "search"))
SCENE = "entryscene"


def _typed(guid: str, kind: str) -> bytes:
    root = root_node(guid)
    phoenixedit.set_raw(root, "WidgetType", phoenix.ref_bytes("ab6b1e33", kind))
    builder = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    builder.finish("entry")
    return _write("WI", root)


def _scene() -> bytes:
    root = phoenixedit.new_object(SCHEMA, "1795cb2b", guid=uuid.uuid4().bytes_le, is_root=True, versions=VERSIONS)
    phoenixedit.set_field(root, "ReferenceSize", (1920.0, 1080.0))
    builder = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    builder.add_instance(template_container("Name", FIELD, (100.0, 100.0, 0.0)))
    builder.add_instance(template_container("Filter", SEARCH, (100.0, 300.0, 0.0)))
    builder.finish("entry-scene")
    return _write("SC", root)


def placed(tmp_path):
    """(context, frame, files) of the scene laid out with Play mode's values (none yet)."""
    gen = tmp_path / "game" / GEN
    gen.mkdir(parents=True)
    for key, data in ((IMAGE, image_file()), (SCENE, _scene()), (FIELD, _typed(FIELD, FIELD_TYPE)),
                      (SEARCH, _typed(SEARCH, SEARCH_TYPE))):  # fmt: skip
        (gen / key).write_bytes(data)
    files = uifiles.CUiFiles(gametree.loose_tree(tmp_path / "game"))
    ctx = layout.CContext(files, viewmodels.CSamples())
    ctx.m_play = playstate.CPlayState().trees(SCENE)
    return ctx, layout.place(SCENE, files.root(SCENE), ctx), files

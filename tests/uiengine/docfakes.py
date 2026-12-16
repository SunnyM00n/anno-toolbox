"""Stand-ins for the UI engine's document edits: a scene with a group, and a widget file in the History Editions'
layout."""

from __future__ import annotations

import uuid
from pathlib import Path

from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import GEN, WIDGET, guids_of, image_node, scene_instance
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS

from annotoolbox.formats import phoenix, phoenixedit, phoenixwrite
from annotoolbox.sources import gametree
from annotoolbox.uiengine import uidoc, uifiles

GROUP_TEMPLATE = "2f208351"  # the type hash of a group template
TEMPLATE_HISTORY = "9fb62ff2-d074-846e-66b4-73903920785a"  # these games' widget file layout: no GroupTemplate


def add_group(doc: uidoc.CUiDoc, name: str = "Box") -> dict:
    """A group instance ``name`` in the file, its template (in the file's ``Groups``) holding the picture ``InGroup``."""
    seed = f"{doc.m_key}/{name}"
    template = phoenixedit.new_object(
        SCHEMA, GROUP_TEMPLATE, guid=uuid.uuid5(uuid.NAMESPACE_URL, f"{seed}/template").bytes_le, versions=VERSIONS
    )
    picture = image_node("InGroup")
    picture["guid"] = uuid.uuid5(uuid.NAMESPACE_URL, f"{seed}/picture").bytes_le
    phoenixedit.set_objects(template, "WidgetInstances", [picture])
    group = scene_instance("fa702d0c", name)
    group["guid"] = uuid.uuid5(uuid.NAMESPACE_URL, f"{seed}/group").bytes_le
    reference = str(uuid.UUID(bytes_le=template["guid"]))
    phoenixedit.set_raw(group, "GroupTemplate", phoenix.ref_bytes(GROUP_TEMPLATE, reference))
    for node in (template, picture, group):
        doc.register(node)

    def add() -> None:
        phoenixedit.set_objects(doc.m_root, "Groups", [*phoenixedit.objects(doc.m_root, "Groups"), template])
        phoenixedit.set_objects(
            doc.m_root, "WidgetInstances", [*phoenixedit.objects(doc.m_root, "WidgetInstances"), group]
        )

    doc.change(f"add {name}", [doc.m_root], add)
    return group


def history_doc(tmp_path: Path) -> uidoc.CUiDoc:
    """An open widget file (one label ``Caption``) in the History Editions' layout, which keeps the binding ends and
    data objects under names of their own."""
    versions = {**VERSIONS, "da06bd6e": TEMPLATE_HISTORY}
    versions.pop(GROUP_TEMPLATE)
    root = phoenixedit.new_object(
        SCHEMA, phoenixedit.WIDGET_TEMPLATE, guid=uuid.UUID(WIDGET).bytes_le, is_root=True, versions=versions
    )
    phoenixedit.set_objects(root, "WidgetInstances", [scene_instance("41a404e5", "Caption")])
    guid_of = {record: versions[record] for record in guids_of(root) if record in versions}
    (tmp_path / GEN).mkdir(parents=True)
    (tmp_path / GEN / WIDGET).write_bytes(phoenixwrite.write_file(SCHEMA, "WI", root, guid_of))
    files = uifiles.CUiFiles(gametree.loose_tree(tmp_path))
    return uidoc.CUiDoc(files, WIDGET, files.read(WIDGET))

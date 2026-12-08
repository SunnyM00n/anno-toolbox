"""Reading a list file of the preview: a grid type's default counts and a wheel's ``RadialGroupLayout`` groups
(synthetic)."""

from __future__ import annotations

import uuid
from types import SimpleNamespace

from tests.ui.uifakes import SCHEMA
from tests.uiedit.uieditfakes import UIEDIT_VERSIONS as VERSIONS
from tests.uiedit.uieditfakes import scene_instance

from annotoolbox.formats import phoenix, phoenixedit
from annotoolbox.uiengine import listlayout

RADIAL_GROUP = "28ee1403-bdff-479d-be96-fad20734dc60"
TYPE = "af18fdbb-0000-4000-8000-000000000000"  # a synthetic grid widget type


def test_a_grids_default_counts_are_what_its_widget_type_declares():
    """The packing's default is read from the type file, not kept as a measured number."""
    kind = phoenixedit.new_object(SCHEMA, "17afa8e7", guid=uuid.UUID(TYPE).bytes_le, is_root=True, versions=VERSIONS)
    typed = phoenixedit.CWidgetFile(SCHEMA, kind, versions=VERSIONS)
    typed.add_property("HorizontalVisibleItemCount", "float", 3.0)
    phoenixedit.set_field(typed.m_properties[-1], "UniqueId", listlayout.GRID_COLUMNS)
    phoenixedit.set_objects(kind, "CustomProperties", typed.m_properties)
    root = phoenixedit.new_object(SCHEMA, phoenixedit.WIDGET_TEMPLATE, guid=uuid.uuid4().bytes_le, is_root=True,
                                  versions=VERSIONS)  # fmt: skip
    phoenixedit.set_raw(root, "WidgetType", phoenix.ref_bytes("17afa8e7", TYPE))
    files = SimpleNamespace(root={TYPE: kind}.get)
    assert listlayout.declared_counts(files, root) == {listlayout.GRID_COLUMNS: 3.0}
    assert listlayout.declared_counts(SimpleNamespace(root=lambda key: None), root) == {}  # no type file: none


def test_a_wheels_groups_are_read_from_its_placing_instance():
    node = scene_instance("0f561333", "radial")
    phoenixedit.set_objects(node, "Components", [
        phoenixedit.component(SCHEMA, RADIAL_GROUP, "Late", 31, VERSIONS),
        phoenixedit.component(SCHEMA, RADIAL_GROUP, "Early", 32, VERSIONS)])  # fmt: skip
    values = {
        (31, listlayout.GROUP_FIELDS[0]): 9,
        (32, listlayout.GROUP_FIELDS[0]): 0,
        (32, listlayout.GROUP_FIELDS[4]): 5.0,
    }
    groups = listlayout.radial_groups(node, values, lambda path: 0)
    assert groups == [(0, 0, 0, 0, 5.0, 0), (9, 0, 0, 0, 0, 0)]
    assert listlayout.radial_groups(scene_instance("0f561333", "plain"), {}, lambda path: 0) == []

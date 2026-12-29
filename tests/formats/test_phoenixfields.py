"""A boxed colour (a property value, a custom property's default, a binding constant) written back in the files' own
form and read again (``phoenixfields.set_boxed_color``, docs/formats/phoenix-scene-format.md "Colours")."""

from __future__ import annotations

import struct
import uuid

import pytest

from annotoolbox.formats import phoenix, phoenixedit, phoenixread, phoenixwrite
from annotoolbox.formats import phoenixfields as fields
from annotoolbox.uiengine import bindings

SCHEMA = phoenix.load_schema()
VERSIONS = {h: str(uuid.uuid5(uuid.NAMESPACE_URL, h)) for h in phoenix.full_schema(SCHEMA)}
HEAD = bytes.fromhex("0040c196d333")  # the boxed ColorType prefix of the shipped files


def make_color() -> dict:
    return phoenixedit.new_object(SCHEMA, fields.COLOR_TYPE, versions=VERSIONS)


def widget_file(rgb) -> bytes:
    """A widget file with one boxed colour: its custom property's default."""
    root = phoenixedit.new_object(SCHEMA, phoenixedit.WIDGET_TEMPLATE, guid=bytes(range(16)), is_root=True)
    builder = phoenixedit.CWidgetFile(SCHEMA, root, versions=VERSIONS)
    builder.add_property("Tint", "color")
    fields.set_boxed_color(builder.m_properties[0], "DefaultValue", rgb, make_color)
    builder.finish("colour")
    return phoenixwrite.write_file(SCHEMA, "WI", root, VERSIONS)


def default_of(document):
    (custom_property,) = bindings.custom_properties(document.m_root)
    return custom_property


def test_a_boxed_color_is_written_in_the_files_form_and_read_again():
    data = widget_file((16, 19, 26))
    document = phoenixread.load(data, SCHEMA)
    custom_property = default_of(document)
    entry = phoenixedit.get_entry(custom_property, "DefaultValue")
    assert entry["head"] == HEAD and "raw" not in entry
    assert fields.get(custom_property, "DefaultValue") == (fields.EMBEDDED, fields.SColor((16, 19, 26)))
    assert phoenixwrite.save(document) == data


def test_editing_a_boxed_color_and_back_gives_the_same_bytes():
    data = widget_file((16, 19, 26))
    document = phoenixread.load(data, SCHEMA)
    fields.set_boxed_color(default_of(document), "DefaultValue", (200, 1, 2), make_color)
    changed = phoenixwrite.save(document)
    assert changed != data
    again = phoenixread.load(changed, SCHEMA)
    assert fields.get(default_of(again), "DefaultValue")[1] == fields.SColor((200, 1, 2))
    fields.set_boxed_color(default_of(again), "DefaultValue", (16, 19, 26), make_color)
    assert phoenixwrite.save(again) == data


def test_an_edit_clears_the_palette_entry_that_would_stand_over_the_color():
    node = default_of(phoenixread.load(widget_file((1, 2, 3)), SCHEMA))
    (held,) = phoenixedit.get_entry(node, "DefaultValue")["objs"]
    phoenixedit.set_raw(held, "ColorPaletteAsset", phoenix.ref_bytes("6af47f78", str(uuid.uuid4())))
    phoenixedit.set_field(held, "ReferencedColor", 4)
    fields.set_boxed_color(node, "DefaultValue", (9, 9, 9), make_color)
    assert fields.get(node, "DefaultValue")[1] == fields.SColor((9, 9, 9))


def test_a_box_holding_a_number_becomes_a_color_box():
    node = default_of(phoenixread.load(widget_file((1, 2, 3)), SCHEMA))
    fields.set_value(node, "DefaultValue", (fields.U32, 7))
    fields.set_boxed_color(node, "DefaultValue", (5, 6, 7), make_color)
    entry = phoenixedit.get_entry(node, "DefaultValue")
    assert entry["head"] == struct.pack("<HI", fields.EMBEDDED, int(fields.COLOR_TYPE, 16)) and "raw" not in entry
    assert fields.get(node, "DefaultValue")[1].rgb == (5, 6, 7)


@pytest.mark.parametrize("rgb", [(1, 2), (1, 2, 3, 4), (256, 0, 0), (-1, 0, 0)])
def test_a_color_that_is_not_three_bytes_is_refused_and_changes_nothing(rgb):
    document = phoenixread.load(widget_file((1, 2, 3)), SCHEMA)
    before = phoenixwrite.save(document)
    with pytest.raises(ValueError, match="colour"):
        fields.set_boxed_color(default_of(document), "DefaultValue", rgb, make_color)
    assert phoenixwrite.save(document) == before


@pytest.mark.parametrize("code", [fields.U16, fields.I32, fields.FLOAT, fields.BOXED])
def test_a_value_too_short_for_its_type_is_a_value_error_not_a_struct_error(code):
    with pytest.raises(ValueError, match="does not fit"):
        fields.decode(code, b"\x01")

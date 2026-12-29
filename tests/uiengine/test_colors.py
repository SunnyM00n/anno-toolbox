"""The colour forms of the game's UI files as the shared reader decodes them, and as the placing draws them."""

import struct

import pytest

from annotoolbox.formats import phoenixfields as fields
from annotoolbox.uicore.textstyle import STextStyle
from annotoolbox.uiengine import effects, layout, layoutrules, operators, placeholders
from annotoolbox.uiengine.labels import BASE_COLOR, _written_colors


def entry(name, code, **parts):
    return {"field": {"name": name, "hash": "", "code": f"{code:#x}"}, "record": "", **parts}


def color(rgb, entry_id=0):
    channels = [
        entry(name, fields.U8, raw=bytes([value]))
        for name, value in zip(("5767df55", "3aba3bbe", "4ad0cf31"), rgb, strict=True)
    ]
    inner = {"schema_type": "a79767ed", "fields": channels}
    return {
        "schema_type": fields.COLOR_TYPE,
        "fields": [
            entry("ReferencedColor", fields.U32, raw=struct.pack("<I", entry_id)),
            entry("Color", fields.EMBEDDED, head=b"", objs=[inner]),
        ],
    }


def boxed(rgb, type_hash=fields.COLOR_TYPE, head=None):
    head = struct.pack("<HI", fields.EMBEDDED, int(type_hash, 16)) if head is None else head
    return {"fields": [entry("DefaultValue", fields.BOXED, head=head, objs=[color(rgb)])]}


def test_a_boxed_color_constant_is_decoded():
    value = fields.get(boxed((16, 19, 26)), "DefaultValue")
    assert value == (fields.EMBEDDED, fields.SColor((16, 19, 26)))


def test_an_embedded_color_field_is_decoded():
    node = {"fields": [entry("ColorTint", fields.EMBEDDED, head=b"", objs=[color((1, 2, 3), 7)])]}
    assert fields.get(node, "ColorTint") == fields.SColor((1, 2, 3), None, 7)


def test_a_property_value_holding_a_color_is_decoded():
    value = boxed((9, 8, 7))["fields"][0]
    value["field"]["name"] = "Value"
    node = {"fields": [entry("PropertyValues", fields.OBJECTS, head=b"\x01", objs=[{"fields": [value]}])]}
    assert fields.property_values(node) == {(): fields.SColor((9, 8, 7))}


@pytest.mark.parametrize("head", [b"", b"\x00\x40", struct.pack("<HI", fields.EMBEDDED, 0x11111111)])
def test_a_malformed_boxed_object_is_refused(head):
    with pytest.raises(ValueError, match="boxed object"):
        fields.get(boxed((0, 0, 0), head=head), "DefaultValue")


def test_a_written_color_tints_instead_of_the_stored_one():
    ctx = layout.CContext(None)
    node = {"fields": [entry("ColorTint", fields.EMBEDDED, head=b"", objs=[color((200, 200, 200))])]}
    assert layoutrules.drawn_tint(ctx, node, {}) == (200, 200, 200)
    written = {(layoutrules.COLOR_TINT,): fields.SColor((16, 19, 26))}
    assert layoutrules.drawn_tint(ctx, node, written) == (16, 19, 26)


def test_a_color_through_an_operator_stays_a_color():
    """The construction buttons divide the colour they are given by (1, 1, 1) before they tint with it."""
    (made,) = operators.evaluate("b52f3dd9", [fields.SColor((80, 94, 115)), (1.0, 1.0, 1.0)])
    assert layout.CContext(None).written_rgb(made) == (80, 94, 115)


def test_an_effects_color_default_reaches_it_as_drawn():
    ctx = layout.CContext(None)
    assert effects.to_rgb(ctx.resolved(fields.SColor((255, 0, 0)))) == (1.0, 0.0, 0.0)


def test_an_unknown_color_gets_no_placeholder():
    """The incident button's disc turned white once colour writes applied: the made-up value was white."""
    assert placeholders._by_type("color", "IncidentColor") is None


def test_a_written_base_color_replaces_the_text_styles():
    style = STextStyle()
    _written_colors(layout.CContext(None), style, {(BASE_COLOR,): fields.SColor((5, 6, 7))})
    assert style.color == (5, 6, 7)

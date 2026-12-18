"""The two ``ButtonConverter`` components: the type is the code where it is a value of the enum, else ``Invalid``."""

from __future__ import annotations

import re
from pathlib import Path

from tests.uiengine.components.componentfakes import view_of

from annotoolbox.uiengine.components import buttonconverter as b
from annotoolbox.uiengine.components import lookup

ENUMS = Path(__file__).parents[3] / "docs/formats/enums-117.md"  # one string: the export names the folder docs/


def _values(enum: str) -> list[int]:
    """The numbers of one enum's table in the generated enum list, in order."""
    text = ENUMS.read_text(encoding="utf-8")
    section = text.split(f"### {enum}\n", 1)[1].split("\n### ", 1)[0]
    return [int(number, 16) for number in re.findall(r"\| `[^`]+` \| (0x[0-9A-F]+) \|", section)]


def test_the_tables_are_the_enums_in_the_generated_list():
    mouse, gamepad = _values("halo.MouseButtonType"), _values("halo.GamepadButtonType")
    assert (len(mouse), len(gamepad)) == (12, 41)
    assert b.MOUSE_BUTTONS == set(mouse) and b.GAMEPAD_BUTTONS == set(gamepad)
    assert mouse[0] == b.MOUSE_INVALID and gamepad[0] == b.GAMEPAD_INVALID


def test_a_code_that_is_an_enum_value_is_its_own_type():
    left, a_button = 0x5A6779D3, 0x58743AC7
    assert b.mouse_type(view_of(b.MOUSE_GUID, stored={b.MOUSE_BUTTON_ID: left})) == left
    assert b.gamepad_type(view_of(b.GAMEPAD_GUID, stored={b.GAMEPAD_BUTTON_ID: a_button})) == a_button
    assert b.mouse_type(view_of(b.MOUSE_GUID, writes={b.MOUSE_BUTTON_ID: left})) == left  # as a binding wrote it


def test_anything_else_is_invalid_also_a_code_of_the_other_enum_and_zero():
    pad_a = 0x58743AC7
    assert b.mouse_type(view_of(b.MOUSE_GUID, stored={b.MOUSE_BUTTON_ID: pad_a})) == b.MOUSE_INVALID
    assert b.mouse_type(view_of(b.MOUSE_GUID, stored={b.MOUSE_BUTTON_ID: 0})) == b.MOUSE_INVALID
    assert b.mouse_type(view_of(b.MOUSE_GUID)) == b.MOUSE_INVALID  # no code held: the declared 0
    assert b.gamepad_type(view_of(b.GAMEPAD_GUID, stored={b.GAMEPAD_BUTTON_ID: 0x5A6779D3})) == b.GAMEPAD_INVALID
    assert b.gamepad_type(view_of(b.GAMEPAD_GUID, stored={b.GAMEPAD_BUTTON_ID: "x"})) == b.GAMEPAD_INVALID


def test_the_kinds_compute_the_type_property_of_their_component():
    assert b.MOUSE_BUTTON_TYPE in lookup.KINDS[b.MOUSE_GUID].outputs
    assert b.GAMEPAD_BUTTON_TYPE in lookup.KINDS[b.GAMEPAD_GUID].outputs
    assert b.MOUSE_GUID not in lookup.PENDING and b.GAMEPAD_GUID not in lookup.PENDING

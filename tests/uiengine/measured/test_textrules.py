"""The measured text rules (uiengine/measured/textrules): each reads its record, so an ablation changes what it gives.
Measured from the running game and the text probe; open: no file states the text layout."""

from __future__ import annotations

from annotoolbox.uiengine import measured
from annotoolbox.uiengine.measured import textrules


def test_a_stored_field_reaches_the_text_atoms_like_a_written_one():
    stored, written = {(1,): 1.35}, {(2,): 2}
    assert textrules.passed_down(textrules.TEXT_PROPERTIES, stored, written) == ({}, {(1,): 1.35, (2,): 2})
    assert textrules.passed_down("another template", stored, written) == (stored, written)
    with measured.without("text"):
        assert textrules.passed_down(textrules.TEXT_PROPERTIES, stored, written) == (stored, written)


def test_what_the_glyph_data_leaves_out_and_markup_shows_rests_on_measured_values():
    space, soft_hyphen = chr(0xA0), chr(0xAD)
    assert textrules.is_drawn_as_space(space) and not textrules.is_drawn_as_space("a")
    assert soft_hyphen in textrules.undrawn()
    assert textrules.unknown_tag("<x>") == "<x>"
    assert textrules.picture_drop(30.0, 20.0) == 5.0
    with measured.without("text"):
        assert not textrules.is_drawn_as_space(space)
        assert soft_hyphen not in textrules.undrawn()
        assert textrules.unknown_tag("<x>") == ""
        assert textrules.picture_drop(30.0, 20.0) == 0.0

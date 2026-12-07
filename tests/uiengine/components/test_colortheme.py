"""The ``ColorTheme`` component: the preview shows the default palette."""

from __future__ import annotations

from tests.uiengine.components.componentfakes import view_of

from annotoolbox.uiengine.components import colortheme


def test_the_palette_is_the_default_theme_whatever_a_file_stores():
    assert colortheme.color_palette(view_of("bb44cc5c")) == colortheme.DEFAULT
    stored = view_of("bb44cc5c", stored={colortheme.COLOR_PALETTE: colortheme.DEUTERANOPIA})
    assert colortheme.color_palette(stored) == colortheme.DEFAULT


def test_a_theme_name_selects_its_first_matching_word_in_the_games_order_else_default():
    palette = colortheme.palette_for
    assert palette("Deuteranopia") == colortheme.DEUTERANOPIA
    assert palette("Protanopia") == colortheme.PROTANOPIA and palette("Tritanopia") == colortheme.TRITANOPIA
    assert palette("") == palette("Unknown") == palette("Default") == colortheme.DEFAULT
    assert palette("xx_Tritanopia_Default") == colortheme.DEFAULT  # Default is tested first, as a substring
    assert palette("ProtanopiaTritanopia") == colortheme.PROTANOPIA


def test_the_four_themes_are_the_engines_entries():
    assert len({colortheme.DEFAULT, colortheme.DEUTERANOPIA, colortheme.PROTANOPIA, colortheme.TRITANOPIA}) == 4

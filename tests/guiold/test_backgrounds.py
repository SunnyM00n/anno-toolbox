"""2070's backgrounds as quads: the state shown, the tiles by their flags, the cut and the cross-fade."""

from __future__ import annotations

import pytest

pytest.importorskip("numpy")

from annotoolbox.formats import bkgtiling
from annotoolbox.guiold import backgrounds, scene
from annotoolbox.guiold.files import SLook, STile


def _tile(x: int = 0, width: int = 8, height: int = 8, flags: int = 0) -> STile:
    return STile("a.png", x, 0, width, height, flags, bool(flags & 5), bool(flags & 66))


def _look(name: str = "Normal", tiles=(), columns: int = 1, rows: int = 1, flags: int = 0) -> SLook:
    return SLook(name, columns, rows, tuple(tiles) or (_tile(),), flags=flags)


def _targets(items) -> list:
    return [item.target for item in items]


STATES = {name: _look(name) for name in ("Normal", "Normal+MouseOver", "Checked", "Checked+Disabled")}


@pytest.mark.parametrize(
    ("state", "kind", "toggle", "disabled", "wanted"),
    [
        ("Normal+MouseOver", "BUTTON", False, False, "Normal+MouseOver"),
        ("Checked+MouseOver", "BUTTON", True, False, "Checked+MouseOver"),
        ("Checked+MouseOver", "BUTTON", False, False, "Normal+MouseOver"),
        ("Normal+MouseButtonDown", "BUTTON", False, True, "Normal+Disabled"),
        ("Normal+MouseOver", "PANEL", False, False, "Normal"),
        ("Normal+Disabled", "LABEL", False, False, "Normal+Disabled"),
        ("Normal+Disabled", "PANEL", False, False, "Normal"),
    ],
)
def test_a_widget_asks_for_the_state_its_kind_has(state, kind, toggle, disabled, wanted):
    assert backgrounds.state_name(state, kind, toggle, disabled) == wanted


def test_a_state_the_background_lacks_keeps_the_picture_shown_last():
    assert backgrounds.shown_look(STATES, "normal+mouseover").name == "Normal+MouseOver"  # by name, not by case
    assert backgrounds.shown_look(STATES, "Normal+MouseButtonDown", STATES["Normal+MouseOver"]).name == (
        "Normal+MouseOver")  # fmt: skip
    assert backgrounds.shown_look(STATES, "Normal+MouseButtonDown").name == "Normal"
    assert backgrounds.shown_look(STATES, "Checked+MouseOver").name == "Checked"
    only = {"EmptyLayout": _look("EmptyLayout")}
    assert backgrounds.shown_look(only, "Normal+MouseOver").name == "EmptyLayout"
    assert backgrounds.shown_look({}, "Normal") is None and backgrounds.tile_items(None, (0, 0, 9, 9)) == []


def test_a_toggled_button_without_checked_art_shows_its_hover_picture():
    plain = {name: _look(name) for name in ("Normal", "Normal+MouseOver")}
    assert backgrounds.shown_look(plain, "Checked").name == "Normal+MouseOver"
    assert backgrounds.shown_look(plain, "Checked", plain["Normal"]).name == "Normal"  # with a picture shown last
    assert backgrounds.shown_look({"Normal": _look("Normal")}, "Checked").name == "Normal"  # no hover art either


def test_widths_are_shared_per_row_and_heights_per_column():
    tiles = [_tile(), _tile(8, flags=4), _tile(16), _tile(24), _tile(32), _tile(40, flags=4)]
    cells = backgrounds.tile_cells(_look(tiles=tiles, columns=3, rows=2), 100.0, 16.0)
    assert [cell[2] for _tile_, cell in cells] == [8.0, 84.0, 8.0, 8.0, 8.0, 84.0]  # each row on its own
    assert cells[5][1][:2] == (16.0, 8.0)


def test_flags_1_and_2_repeat_the_picture_and_4_and_64_stretch_it():
    stretched = backgrounds.tile_items(_look(tiles=[_tile(flags=68)]), (10.0, 20.0, 20.0, 12.0))
    assert _targets(stretched) == [(10.0, 20.0, 20.0, 12.0)] and stretched[0].source == (0.0, 0.0, 8.0, 8.0)
    across = backgrounds.tile_items(_look(tiles=[_tile(flags=1)]), (0.0, 0.0, 20.0, 8.0))
    assert _targets(across) == [(0.0, 0.0, 8.0, 8.0), (8.0, 0.0, 8.0, 8.0), (16.0, 0.0, 4.0, 8.0)]
    assert across[2].source == (0.0, 0.0, 4.0, 8.0)  # the last repeat is cut, not squeezed
    down = backgrounds.tile_items(_look(tiles=[_tile(flags=2)]), (0.0, 0.0, 8.0, 12.0))
    assert _targets(down) == [(0.0, 0.0, 8.0, 8.0), (0.0, 8.0, 8.0, 4.0)]


def test_flags_8_and_16_flip_and_mirror_and_32_takes_its_place_without_being_drawn():
    tiles = [_tile(flags=8), _tile(flags=32), _tile(flags=16)]
    items = backgrounds.tile_items(_look(tiles=tiles, columns=3), (0.0, 0.0, 24.0, 8.0))
    assert [(item.is_flipped_x, item.is_flipped_y, item.target[0]) for item in items] == [
        (False, True, 0.0),
        (True, False, 16.0),
    ]


def test_a_tile_without_a_picture_or_size_draws_nothing_and_repeats_are_bounded():
    look = _look(tiles=[STile("", 0, 0, 8, 8), _tile(width=0)], columns=2)
    assert backgrounds.tile_items(look, (0, 0, 16, 8)) == []
    assert len(backgrounds.tile_items(_look(tiles=[_tile(width=1, flags=1)]), (0, 0, 1e6, 8))) == (
        backgrounds.MAX_REPEATS)  # fmt: skip


def test_a_scaling_state_scales_every_tile_by_the_widget_over_its_design_size():
    look = _look(tiles=[_tile(), _tile(8, flags=4)], columns=2, flags=backgrounds.SCALES_TILES)
    assert _targets(backgrounds.tile_items(look, (0.0, 0.0, 32.0, 24.0))) == [
        (0.0, 0.0, 16.0, 24.0), (16.0, 0.0, 16.0, 24.0)]  # fmt: skip


def test_a_cut_takes_the_source_along_also_of_a_mirrored_quad():
    item = backgrounds.SItem("a.png", (0.0, 0.0, 10.0, 10.0), (0.0, 0.0, 20.0, 20.0))
    (cut,) = backgrounds.cut_items([item], (0.0, 0.0, 5.0, 20.0))
    assert cut.target == (0.0, 0.0, 5.0, 20.0) and cut.source == (0.0, 0.0, 2.5, 10.0)
    mirrored = backgrounds.SItem("a.png", item.source, item.target, is_flipped_x=True, is_flipped_y=True)
    (cut,) = backgrounds.cut_items([mirrored], (0.0, 15.0, 5.0, 5.0))
    assert cut.source == (7.5, 0.0, 2.5, 2.5)
    assert backgrounds.cut_items([item], (30.0, 0.0, 5.0, 5.0)) == []


def test_a_drop_zone_rests_on_its_background_and_not_on_a_drags_highlight():
    names = ("DZ_MatchingHighlight", "DZ_DropOverHighlight", "DZ_Background")
    looks = {name: _look(name) for name in names}
    assert bkgtiling.rest_state(looks).name == "DZ_Background"
    assert backgrounds.shown_look(looks, "Normal").name == "DZ_Background"
    assert "DZ_Background" in scene.STATE_ORDER


def test_only_rest_and_hover_cross_fade_in_300_ms_and_a_turned_fade_goes_on_from_its_point():
    assert backgrounds.blends("Normal", "Normal+MouseOver") and backgrounds.blends("Checked+MouseOver", "Checked")
    assert not backgrounds.blends("Normal", "Checked")
    assert not backgrounds.blends("Normal+MouseOver", "Normal+MouseButtonDown")
    assert [backgrounds.old_alpha(ms) for ms in (0, 75, 300, 900)] == [1.0, 0.75, 0.0, 0.0]
    assert backgrounds.old_alpha(backgrounds.reversed_start(75.0)) == pytest.approx(1 - backgrounds.old_alpha(75.0))

"""The old interface's widget tree (``scene.build``): a widget in the state picked, its icons, fonts and rich
text, and every dialog of the installed games placed with its backgrounds."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from annotoolbox.guiold import files, fontfaces, richlayout, richmarkup, richstyle, richtext, scene
from annotoolbox.guiold.values import CLiteralText
from annotoolbox.sources import gametree


def test_a_widget_is_drawn_in_the_state_picked_with_its_text_colors(styled):
    old, dialog = styled
    rest = next(n for n in scene.build(old, dialog).walk() if n.name == "GO")
    assert rest.look.name == "Normal" and rest.look.tint is None  # (0, 1, 1, 1) leaves the picture as it is
    assert rest.text_color == (0, 0, 255)  # the known colour's ARGB
    hover = next(n for n in scene.build(old, dialog, "Normal+MouseOver").walk() if n.name == "GO")
    assert hover.look.name == "Normal+MouseOver" and hover.text_color == (255, 0, 0)
    other = next(n for n in scene.build(old, dialog, "Checked").walk() if n.name == "GO")
    assert other.look.name == "Normal"  # a state the background lacks: its state at rest


def test_a_checked_button_takes_the_pressed_text_color_from_its_own_properties(styled):
    old, _ = styled
    props = {"TEXTSETTING": {"TEXTCOLOR": "16711680"}, "PRESSEDBUTTONTEXTCOLOR": "255"}  # not inside the settings
    assert scene.text_color_of(old, props, "Checked") == (0, 0, 255)
    assert scene.text_color_of(old, props, "Normal") == (255, 0, 0)
    assert scene.text_color_of(old, props, "Normal+MouseOver") == (255, 0, 0)


@pytest.mark.parametrize(
    ("state", "wanted"),
    [
        ("Normal", (255, 0, 0)),
        ("Normal+MouseOver", (0, 255, 0)),
        ("Normal+MouseButtonDown", (0, 0, 255)),
        ("Checked", (0, 0, 255)),
        ("Checked+MouseOver", (0, 0, 255)),
        ("Checked+Disabled", (128, 128, 128)),
        ("Normal+Disabled", (128, 128, 128)),
    ],
)
def test_a_buttons_text_takes_the_color_of_its_state(styled, state, wanted):
    old, _ = styled
    props = {
        "TEXTSETTING": {"TEXTCOLOR": "16711680"},
        "MOUSEOVERTEXTCOLOR": "65280",
        "PRESSEDBUTTONTEXTCOLOR": "255",
        "DISABLEDTEXTCOLOR": "8421504",
    }
    assert scene.text_color_of(old, props, state) == wanted


def test_a_text_id_the_texts_lack_draws_nothing_and_a_plan_s_literal_is_drawn(styled):
    old, _ = styled
    assert scene.text_of(old, {"TEXTSETTING": {"TEXTGUID": "5"}}) == "Start"
    assert scene.text_of(old, {"TEXTSETTING": {"TEXTGUID": "142504"}}) == ""  # the game shows no "#142504"
    assert scene.text_of(old, {"TEXTSETTING": {"TEXTGUID": ""}, "TEXT": CLiteralText("14")}) == "14"
    assert (old.has_text("5"), old.has_text(142504), old.has_text(CLiteralText("5")), old.has_text("x")) == (
        True, False, False, False)  # fmt: skip


def test_icons_fonts_rich_text_and_autosize(styled):
    old, dialog = styled
    nodes = {n.name: n for n in scene.build(old, dialog).walk()}
    go, stretched, grows = nodes["GO"], nodes["STRETCHED"], nodes["GROWS"]
    assert (go.icon.atlas, go.icon.x, go.icon.y, go.icon.w) == ("data/graphics/ui/icons.tga", 3, -1, 16)
    # ICONSPACE is insets (4 left, 2 top): the icon at its own size, at them
    assert go.icon_rect == (go.rect[0] + 4, go.rect[1] + 2, 16.0, 16.0)
    assert stretched.icon_rect == stretched.rect
    designed = {n.name: n for n in scene.build_design(old, dialog).walk()}
    assert designed["GO"].icon_rect == go.icon_rect
    assert go.font == files.SFont("Headlines", "MagistralTT Bold", 22.0, 600, "fonts/MGS65__U.TTF")
    assert richtext.plain(go.text) == "Go\non [PLAYER] now"  # the markup read, a break a new line
    assert grows.rect[3] == 20 + 20 + 5  # the child's bottom plus the padding
    assert richtext.plain("a < b &amp; c") == "a < b & c"


@pytest.mark.parametrize(("game", "variable"), [("anno2070", "ANNO2070_DIR"), ("anno1404", "ANNO1404_DIR"),
                                                ("anno1701", "ANNO1701_DIR")])  # fmt: skip
def test_every_dialog_of_the_installed_game_is_placed_with_its_backgrounds(game, variable):
    folder = os.environ.get(variable)
    if not folder:
        pytest.skip(f"{variable} is not set")
    old = files.COldGui(gametree.open_game(game, Path(folder)))
    dialogs = old.dialogs()
    assert len(dialogs) > 50
    looks = widgets = icons = hovers = held = styled = 0
    for path in dialogs:
        root = scene.build(old, old.dialog(path), "Normal+MouseOver")
        nodes = list(root.walk())
        widgets += len(nodes)
        looks += sum(1 for n in nodes if n.look is not None)
        icons += sum(1 for n in nodes if n.icon is not None)
        hovers += sum(1 for n in nodes if n.look is not None and n.look.name == "Normal+MouseOver")
        held += sum(len(n.children) for n in nodes if n.kind == "INSTANCE")
        styled += sum(1 for n in nodes if n.style is not None)
        wide = scene.build(old, old.dialog(path), screen=scene.SCREENS["16:9"])
        assert len(list(wide.walk())) == len(nodes) and wide.rect[2] <= scene.SCREENS["16:9"][0] + 2000
    assert widgets > 1000 and looks > widgets // 20  # the pictures are found for a good share of the widgets
    assert icons > 50 and hovers > 20  # the icons of icons.xml, the hover states of the buttons
    assert (held > 1000 and styled > 500) if game == "anno2070" else not (held or styled)  # components, the sheet
    layout = richlayout.CRichLayout(fontfaces.COldMetrics(old), old.sheet)
    start = richstyle.root_style(layout.m_metrics, old.fonts.get("Default"), (255, 255, 255))
    for text in old._texts.values() if game == "anno2070" else ():
        assert layout.lay_out(richmarkup.parse(text), start, 300.0).height >= 0  # every text's markup lays out
    assert old.fonts  # 2070's font table, 1404's and 1701's from their localisation files
    assert game != "anno2070" or old.font_file(old.fonts["Default"])  # and its font files

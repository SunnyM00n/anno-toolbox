"""The old interface's files (``files.COldGui``): dialogs, templates and backgrounds listed by kind, texts by id,
colours and the font table's fallback, on synthetic installs."""

from __future__ import annotations

from pathlib import Path

import pytest
from tests.guiold.guioldfakes import GUI

from annotoolbox.guiold import files
from annotoolbox.sources import gametree


def test_the_files_are_listed_by_kind_and_texts_are_found_by_id(tree):
    old = files.COldGui(tree)
    assert old.dialogs() == [GUI + "menudefinitions/test.dlg"]  # the library of components is not a window
    assert {e.kind for e in old.m_entries.values()} == {"dialog", "template", "background"}
    assert old.text("5") == "Start" and old.text(-1) == "" and old.text("99") == "#99"


def test_a_german_installs_texts_are_read_past_the_english_credits(tmp_path):
    root = tmp_path / "german"
    for name, text in {
        "eng/txt/credits.txt": "7=Producer\n",
        "eng/txt/addon/credits.txt": "8=Producer\n",
        "ger/txt/credits.txt": "7=Produzent\n",
        "ger/txt/gui.txt": "5=Anfang\n",
        "ger/txt/addon/gui.txt": "6=Ende\n",
    }.items():
        path = root / "data/loca" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-16"))
    old = files.COldGui(gametree.loose_tree(root))
    assert (old.text(5), old.text(6), old.text(7)) == ("Anfang", "Ende", "Produzent")
    assert files.COldGui(gametree.loose_tree(tmp_path / "nothing")).text(5) == "#5"


def test_a_bg2_names_cells_of_an_atlas_by_number(tree):
    state = files.COldGui(tree).background("data\\config\\gui\\bg2\\icon.bg2")["EmptyLayout"]
    real, empty = state.tiles
    assert (real.atlas, real.x, real.y, real.w, real.h) == ("data/graphics/ui/icons.tga", 5, -1, 16, 16)
    assert empty.atlas == "" and files.stem("Data\\X\\Y.TGA") == "data/x/y"


@pytest.mark.parametrize("damage", ["", "<TEMPLATE><PATHID>BT", "not XML"], ids=["empty", "truncated", "not XML"])
def test_damaged_files_are_left_out_of_what_is_read_together(tree, tmp_path, damage):
    root = tmp_path / "game" / GUI
    broken = ["menudefinitions/broken.tpl", "menudefinitions/__custom_broken.dlg", "backgrounds/bad.bkg", "bg2/bad.bg2"]
    for name in broken:
        (root / name).write_text(damage, encoding="utf-8")
    (root / "iconfilemap.xml").write_text(damage, encoding="utf-8")
    old = files.COldGui(gametree.loose_tree(tmp_path / "game"))
    assert list(old.templates().m_by_name) == ["BTN"] and old.components() == {}
    assert old.background(GUI + "backgrounds/bad.bkg") == {} and old.background(GUI + "bg2/bad.bg2") == {}
    assert old.atlases() == {}


def test_colors_are_read_by_name_number_and_hsv():
    old = files.COldGui(gametree.loose_tree(Path("missing")))
    assert old.color("16711680") == (255, 0, 0) and old.color("0") is None and old.color("") is None
    assert old.color("HSV;120;100;100") == (0, 255, 0) and old.color("NoSuchName") is None


def test_a_game_without_the_font_table_file_reads_its_fonts_from_the_localisation_file(tree, tmp_path: Path):
    loca = tmp_path / "game/data/loca/eng/localisation.xml"
    loca.write_text(
        "<Localisation><Font><Name>Default</Name><RelativeFontSize>18</RelativeFontSize><Weight>700</Weight>"
        "<FontName>Times New Roman</FontName></Font></Localisation>",
        encoding="utf-8",
    )
    old = files.COldGui(gametree.loose_tree(tmp_path / "game"))
    font = old.fonts["Default"]
    assert (font.family, font.size, font.weight, font.file) == ("Times New Roman", 18.0, 700, "")
    assert old.font_file(font) is None  # a Windows family: the install ships no file for it

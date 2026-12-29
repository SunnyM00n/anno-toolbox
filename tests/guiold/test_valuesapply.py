"""A plan's values written into a copy of a dialog: components expanded, windows found by their path's end."""

from __future__ import annotations

import pytest
from tests.guiold.guioldfakes import BAR_STRUCT, CFakeGame, dialog, find

from annotoolbox.guiold import scene, valuesapply
from annotoolbox.guiold.values import CLiteralText, ESource, SFill

BAR = "NAME_BAR"


def _fill(window, prop, value):
    return SFill(window, prop, value, ESource.GIVEN)


def test_a_left_value_moves_the_window_and_keeps_the_rest_of_its_extent(tmp_path):
    game = CFakeGame(tmp_path)
    source = game.parse(dialog(["PLAIN"]))
    source.children[0].props["EXTENT"] = {"LEFT": "177", "WIDTH": "56"}
    tree, missed = valuesapply.apply(game.m_files, source, [_fill("PLAIN", "LEFT", 175)])
    assert not missed and find(tree, "PLAIN").props["EXTENT"] == {"LEFT": "175", "WIDTH": "56"}
    assert source.children[0].props["EXTENT"]["LEFT"] == "177"
    tree, _ = valuesapply.apply(game.m_files, source, [_fill("PLAIN", "HEIGHT", 500), _fill("PLAIN", "TOP", 3)])
    assert find(tree, "PLAIN").props["EXTENT"] == {"LEFT": "177", "WIDTH": "56", "HEIGHT": "500", "TOP": "3"}


def test_a_text_color_goes_into_the_labels_text_setting(tmp_path):
    game = CFakeGame(tmp_path)
    source = game.parse(dialog(["VALUE"]))
    source.children[0].props["TEXTSETTING"] = {"TEXTGUID": "5"}
    tree, _ = valuesapply.apply(game.m_files, source, [_fill("VALUE", "TEXTCOLOR", "PositiveValueGreen")])
    assert find(tree, "VALUE").props["TEXTSETTING"] == {"TEXTGUID": "5", "TEXTCOLOR": "PositiveValueGreen"}


def test_values_go_into_a_copy_and_into_components(tmp_path):
    game = CFakeGame(tmp_path)
    source = game.parse(dialog([BAR, "PLAIN"], {BAR: BAR_STRUCT}))
    tree, missed = valuesapply.apply(
        game.m_files,
        source,
        [
            _fill(f"{BAR}/PANEL/LEFT/TEXT", "TEXT", "14"),
            _fill("PLAIN", "VISIBLE", False),
            _fill("GONE", "VISIBLE", True),
        ],
    )
    assert [f.window for f in missed] == ["GONE"]
    assert not source.children[0].children  # the dialog itself is untouched
    label = find(tree, f"{BAR}/PANEL/LEFT/TEXT")
    assert isinstance(label.props["TEXT"], CLiteralText)
    root = scene.build(game.m_files, tree)
    texts = {node.name: (node.text, node.is_visible) for node in root.walk()}
    assert texts["TEXT"][0] == "14"  # a literal number is not looked up as a text id
    assert texts["PLAIN"][1] is False


def test_a_placeholder_writes_nothing_and_an_ambiguous_window_is_missed(tmp_path):
    game = CFakeGame(tmp_path)
    source = game.parse(dialog(["A/X", "B/X", "C"]))
    tree, missed = valuesapply.apply(game.m_files, source, [_fill("X", "VISIBLE", False), _fill("C", "TEXT", None)])
    assert [f.window for f in missed] == ["X"]
    assert "TEXT" not in find(tree, "C").props


def test_the_pages_pictures_use_a_widgets_filled_state(qt, tmp_path, monkeypatch):
    pytest.importorskip("PySide6")

    from annotoolbox.guiold import pictures2070
    from annotoolbox.uiedit.oldstage import CAtlases, CStage

    game = CFakeGame(tmp_path)
    fills = [_fill("A", "STATE", "Normal+Disabled")]
    tree, _ = valuesapply.apply(game.m_files, game.parse(dialog(["A", "B"])), fills)
    root = scene.build(game.m_files, tree)
    asked = []
    monkeypatch.setattr(pictures2070, "widget_pictures", lambda _sources, subject, _size: asked.append(subject.state))
    stage = CStage(CAtlases(game.m_files.m_tree))
    stage.m_files = game.m_files
    for node in root.children:
        stage.pictures_of(node)
    assert asked == ["Normal+Disabled", "Normal"]


def test_a_card_keeps_only_the_chosen_window(tmp_path):
    game = CFakeGame(tmp_path)
    tree, _ = valuesapply.apply(
        game.m_files, game.parse(dialog(["TITLES/A", "TITLES/B"])), [_fill("TITLES", "CARD", "B")]
    )
    assert [child.path_id for child in find(tree, "TITLES").children] == ["B"]


def test_a_page_fill_shows_its_card_first_and_keeps_the_others_placed(tmp_path):
    game = CFakeGame(tmp_path)
    tree, _ = valuesapply.apply(
        game.m_files, game.parse(dialog(["TITLES/A", "TITLES/B"])), [_fill("TITLES", "PAGE", "B")]
    )
    assert [child.path_id for child in find(tree, "TITLES").children] == ["B", "A"]


def test_a_page_fill_leaves_one_card_shown_though_the_file_stores_both_visible(tmp_path):
    game = CFakeGame(tmp_path)
    tree, _ = valuesapply.apply(
        game.m_files, game.parse(dialog(["TITLES/A", "TITLES/B"])), [_fill("TITLES", "PAGE", "A")]
    )
    shown = {node.name: node.is_visible for node in scene.build(game.m_files, tree).walk() if node.name in "AB"}
    assert shown == {"A": True, "B": False}  # the file's last visible card (B) would have won without the fill


def test_children_take_the_named_order_in_the_places_the_named_ones_held(tmp_path):
    game = CFakeGame(tmp_path)
    source = game.parse(dialog(["A", "B", "C"]))
    source.children.append(source.children[1])  # a second B: told apart by its number
    assert valuesapply.child_keys(source.children) == ["A#1", "B#1", "C#1", "B#2"]
    ordered = valuesapply.ordered(source.children, ["C#1", "A#1", "GONE#1"])
    assert [child.path_id for child in ordered] == ["C", "B", "A", "B"]  # the others keep their places
    assert valuesapply.ordered(source.children, ["A#1"]) == source.children

"""What the reference sheet gives a dialog: only values every reading held, each marked measured; a value a file states
is checked, never overwritten."""

from __future__ import annotations

from tests.guiold.guioldfakes import window
from tests.guiold.referencefakes import SCALE_DOWN, menu, sheet, shown

from annotoolbox.guiold import measured, scene, valuesapply
from annotoolbox.guiold.fillplans import referenceplan2070
from annotoolbox.guiold.values import MEASURED, ESource

TOGGLE = "<TOGGLEBUTTON>1</TOGGLEBUTTON>"


def given(tmp_path, records: dict, *children: str, readings: int = 3):
    old, dialog = menu(tmp_path, *children)
    return referenceplan2070.fills(sheet(shown(**records), readings), old, dialog)


def props(result, window_path: str, prop: str) -> list:
    return [item.value for item in result.fills if item.window == f"MENU/{window_path}" and item.prop == prop]


def test_a_window_the_game_holds_hidden_or_shown_against_the_file_is_written_as_measured(tmp_path):
    result = given(
        tmp_path,
        {"A": {"s": 0}, "B": {"s": 1}, "C": {"s": 1}},
        window("PANEL", "A"),
        window("PANEL", "B", body="<VISIBLE>0</VISIBLE>"),
        window("PANEL", "C"),
    )
    assert props(result, "A", "VISIBLE") == [False] and props(result, "B", "VISIBLE") == [True]
    assert props(result, "C", "VISIBLE") == []  # the file says it already
    item = result.fills[0]
    assert item.mark == MEASURED and item.source == ESource.STORED
    assert item.note.startswith("game_visibility_at_rest: measured in the game, 2026-12-21 (3 readings)")


def test_a_value_the_readings_differ_on_or_a_window_only_some_readings_hold_is_left_as_it_is(tmp_path):
    result = given(
        tmp_path,
        {"A": {"s": "~"}, "B": {"s": 0, "n": 2}, "C": {"s": 0, "x": "~", "m": 1}},
        window("PANEL", "A"),
        window("PANEL", "B"),
        window("PANEL", "C"),
    )
    assert props(result, "A", "VISIBLE") == [] and props(result, "B", "VISIBLE") == []
    assert [item.prop for item in result.fills] == ["VISIBLE"]  # only C's constant state


def test_a_name_the_dialog_holds_twice_is_no_address(tmp_path):
    twice = {"A#1": {"s": 0}, "A#2": {"s": 0}}
    result = given(tmp_path, twice, window("PANEL", "A"), window("PANEL", "A"))
    assert result.fills == []


def test_a_card_layout_shows_the_page_the_game_held(tmp_path):
    cards = "".join(window("PANEL", name) for name in ("ONE", "TWO"))
    inner = window("CARDLAYOUT", "PAGES", body=cards)
    result = given(tmp_path, {"PAGES": {"s": 1, "a": "TWO#1"}}, inner)
    assert props(result, "PAGES", "CARD") == ["TWO"]
    assert props(given(tmp_path, {"PAGES": {"s": 1, "a": "GONE#1"}}, inner), "PAGES", "CARD") == []
    assert props(given(tmp_path, {"PAGES": {"s": 1, "a": "~"}}, inner), "PAGES", "CARD") == []


def test_a_toggle_button_the_game_holds_on_is_toggled_and_checked_where_the_file_has_it_off(tmp_path):
    result = given(tmp_path, {"T": {"s": 1, "g": 1}, "P": {"s": 1, "g": 1}}, window("BUTTON", "T", body=TOGGLE),
                   window("BUTTON", "P"))  # fmt: skip
    assert props(result, "T", "TOGGLED") == ["1"] and props(result, "T", "STATE") == ["Checked"]
    assert props(result, "P", "TOGGLED") == []  # a plain button is no toggle
    on = window("BUTTON", "T", body=TOGGLE + "<TOGGLED>1</TOGGLED>")
    assert given(tmp_path, {"T": {"s": 1, "g": 1}}, on).fills == []
    assert props(given(tmp_path, {"T": {"s": 1, "g": 0}}, on), "T", "TOGGLED") == ["0"]


def test_a_scale_a_script_or_a_file_gives_is_checked_never_replaced_and_one_nothing_gives_is_written(tmp_path):
    exits = {"MouseExit": SCALE_DOWN}
    result = given(
        tmp_path,
        {"S": {"s": 1}, "R": {"s": 1, "c": [0.8, 0.8]}, "F": {"s": 1, "c": [0.5, 0.5]}, "G": {"s": 1, "c": [0.8, 0.8]}},
        window("BUTTON", "S", events=exits),
        window("BUTTON", "R", events=exits),
        window("BUTTON", "F", body="<SCALEX>0.9</SCALEX><SCALEY>0.9</SCALEY>"),
        window("BUTTON", "G"),
    )
    assert props(result, "S", "SCALEX") == [] and props(result, "S", "SCALEFIXED") == []  # the rule's result stays
    assert "MENU/S: the script's rest scale is 0.8, the game held [1.0, 1.0]" in result.disagreements
    assert props(result, "R", "SCALEX") == []  # the script's 0.8 is what the game held
    assert props(result, "F", "SCALEX") == [] and "MENU/F: the file gives scale [0.9, 0.9]" in result.disagreements[1]
    assert props(result, "G", "SCALEX") == [0.8]  # nothing states it


def test_a_toggled_button_rests_at_its_stored_scale_not_the_scripts(tmp_path):
    exits = {"MouseExit": SCALE_DOWN}
    result = given(tmp_path, {"T": {"s": 1, "g": 1}}, window("BUTTON", "T", body=TOGGLE, events=exits))
    assert props(result, "T", "TOGGLED") == ["1"] and props(result, "T", "SCALEX") == []  # scale 1 is the game's too


def test_a_window_the_code_places_takes_the_size_the_game_held(tmp_path):
    result = given(
        tmp_path,
        {"M": {"s": 1, "m": 1, "x": [0, 10, 954, 36]}, "P": {"s": 1, "x": [0, 0, 5, 5]}},
        window("PANEL", "M", 0, 10, 954, 200),
        window("PANEL", "P", 0, 0, 100, 40),
    )
    assert props(result, "M", "HEIGHT") == [26] and props(result, "M", "WIDTH") == []
    assert props(result, "P", "WIDTH") == []  # a window of the file keeps its stored size


def test_each_record_switches_its_kind_off_and_a_sheet_without_the_dialog_gives_nothing(tmp_path):
    records = {"A": {"s": 0, "m": 1, "x": [0, 0, 9, 9]}}
    old, dialog = menu(tmp_path, window("PANEL", "A", 0, 0, 100, 40))
    reference = sheet(shown(**records))
    assert {item.prop for item in referenceplan2070.fills(reference, old, dialog).fills} == {
        "VISIBLE",
        "WIDTH",
        "HEIGHT",
    }
    with measured.without("game_visibility_at_rest"):
        assert "VISIBLE" not in {item.prop for item in referenceplan2070.fills(reference, old, dialog).fills}
    with measured.without():
        assert referenceplan2070.fills(reference, old, dialog).fills == []
    other = sheet(shown(), dialog="ELSEWHERE")
    assert referenceplan2070.fills(other, old, dialog).fills == []


def two_sizes(tmp_path, small: dict, large: dict, *children: str):
    """``MENU`` read once at 1920 x 1080 (``small``, the root's children) and 22 times at 2560 x 1440 (``large``)."""
    old, dialog = menu(tmp_path, *children)
    reference = sheet(shown(**small), readings=1)
    entry = reference.m_data["dialogs"]["MENU"]
    entry["readings"]["2560x1440"] = 22
    entry["sizes"]["2560x1440"] = {"MENU#1": shown(**large)}
    return reference, old, dialog


def test_the_size_with_most_readings_is_the_one_the_plan_reads_where_the_sizes_agree(tmp_path):
    """A dialog read once at 1920 x 1080 and 22 times at 2560 x 1440 takes the thicker evidence."""
    both = {"A": {"s": 0}}
    reference, old, dialog = two_sizes(tmp_path, both, both, window("PANEL", "A"))
    result = referenceplan2070.fills(reference, old, dialog)
    assert props(result, "A", "VISIBLE") == [False] and "(22 readings)" in result.fills[0].note


def test_a_value_the_screen_sizes_disagree_on_is_varying_for_a_state_a_toggle_a_page_a_scroll_and_an_order(tmp_path):
    cards = window("CARDLAYOUT", "PAGES", body=window("PANEL", "ONE") + window("PANEL", "TWO"))
    children = (
        window("PANEL", "A"),
        window("BUTTON", "T", body=TOGGLE),
        cards,
        window("SCROLLBOX", "BOX"),
        window("PANEL", "B"),
        window("PANEL", "C"),
    )
    main = {"A": {"s": 0}, "T": {"s": 1, "g": 1}, "PAGES": {"s": 1, "a": "TWO#1"}, "BOX": {"s": 1, "h": [0, 9]},
            "C": {"s": 1}, "B": {"s": 1}}  # fmt: skip
    other = {"A": {"s": 1}, "T": {"s": 1, "g": 0}, "PAGES": {"s": 1, "a": "ONE#1"}, "BOX": {"s": 1, "h": [0, 4]},
             "B": {"s": 1}, "C": {"s": 1}}  # fmt: skip
    reference, old, dialog = two_sizes(tmp_path, main, other, *children)
    result = referenceplan2070.fills(reference, old, dialog)
    assert result.fills == []
    assert {kind: result.varying[kind] for kind in ("shown", "toggled", "page", "scroll", "order")} == {
        "shown": 1, "toggled": 1, "page": 1, "scroll": 1, "order": 1,
    }  # fmt: skip


def test_an_order_the_readings_differ_on_is_not_written(tmp_path):
    old, dialog = menu(tmp_path, window("PANEL", "A"), window("PANEL", "B"))
    root = shown(**{"B#1": {"s": 1}, "A#1": {"s": 1}})
    assert referenceplan2070.fills(sheet(root), old, dialog).applied["order"] == 1
    root["o"] = "~"
    result = referenceplan2070.fills(sheet(root), old, dialog)
    assert [item for item in result.fills if item.prop == "ORDER"] == [] and result.varying["order"] == 1


def test_a_size_with_no_reading_at_the_screen_is_applied_only_where_two_sizes_agree(tmp_path):
    big = {"M#1": {"s": 1, "m": 1, "x": [0, 10, 954, 36]}}
    child = window("PANEL", "M", 0, 10, 954, 200)
    alone, old, dialog = two_sizes(tmp_path, {}, big, child)  # held at one size only
    alone.m_data["dialogs"]["MENU"]["sizes"]["1920x1080"] = {"MENU#1": shown()}
    alone.m_data["dialogs"]["MENU"]["readings"]["1920x1080"] = 0
    result = referenceplan2070.fills(alone, old, dialog, "1920x1080")
    assert props(result, "M", "HEIGHT") == [] and result.left_out["screen"] == 1  # a live value must not stand in
    agree, old, dialog = two_sizes(tmp_path, big, big, child)
    agree.m_data["dialogs"]["MENU"]["readings"]["1920x1080"] = 0
    assert props(referenceplan2070.fills(agree, old, dialog, "1920x1080"), "M", "HEIGHT") == [26]
    differ, old, dialog = two_sizes(tmp_path, {"M#1": {"s": 1, "m": 1, "x": [0, 10, 954, 99]}}, big, child)
    differ.m_data["dialogs"]["MENU"]["readings"]["1920x1080"] = 0
    result = referenceplan2070.fills(differ, old, dialog, "1920x1080")
    assert props(result, "M", "HEIGHT") == [] and result.left_out["screen"] == 1


def test_a_scroll_a_file_stores_is_never_replaced_even_where_the_game_held_another(tmp_path):
    stored = window("SCROLLBOX", "BOX", body="<SCROLLY>10</SCROLLY>")
    result = given(tmp_path, {"BOX": {"s": 1, "h": [5, 300]}}, stored)
    assert props(result, "BOX", "SCROLLY") == [] and props(result, "BOX", "SCROLLX") == [5]  # only the unset one


def test_the_children_come_in_the_order_the_game_held_and_the_unlisted_keep_their_place(tmp_path):
    old, dialog = menu(tmp_path, window("PANEL", "A"), window("PANEL", "B"), window("PANEL", "C"))
    reference = sheet(shown(**{"C#1": {"s": 1}, "A#1": {"s": 1}}))
    result = referenceplan2070.fills(reference, old, dialog)
    assert props(result, "", "ORDER") == [] and [item.value for item in result.fills if item.prop == "ORDER"] == [
        ["C#1", "A#1"]
    ]
    filled, _ = valuesapply.apply(old, dialog, result.fills)
    assert [child.path_id for child in filled.children] == ["C", "B", "A"]  # C and A swap the places they held
    assert result.applied["order"] == 1


def test_an_order_is_written_only_where_a_sibling_it_moves_is_drawn_over_another(tmp_path):
    # the old engine's internal child order is no design: apart from each other, nothing shows which came first
    apart = (
        window("PANEL", "A", 0, 0, 50, 20),
        window("PANEL", "B", 100, 0, 50, 20),
        window("PANEL", "C", 200, 0, 50, 20),
    )
    old, dialog = menu(tmp_path / "apart", *apart)
    reference = sheet(shown(**{"C#1": {"s": 1}, "A#1": {"s": 1}, "B#1": {"s": 1}}))
    result = referenceplan2070.fills(reference, old, dialog)
    assert [item for item in result.fills if item.prop == "ORDER"] == [] and result.left_out["order"] == 1
    touching = (window("PANEL", "A", 0, 0, 50, 20), window("PANEL", "B", 50, 0, 50, 20))
    old, dialog = menu(tmp_path / "touching", *touching)  # sharing an edge is sharing no area
    assert orders(referenceplan2070.fills(sheet(shown(**{"B#1": {"s": 1}, "A#1": {"s": 1}})), old, dialog)) == []
    over = (
        window("PANEL", "A", 0, 0, 50, 20),
        window("PANEL", "B", 40, 10, 50, 20),
        window("PANEL", "C", 200, 0, 50, 20),
    )
    old, dialog = menu(tmp_path / "over", *over)  # A and B overlap and swap: C, which stays, has nothing to do with it
    result = referenceplan2070.fills(sheet(shown(**{"B#1": {"s": 1}, "A#1": {"s": 1}, "C#1": {"s": 1}})), old, dialog)
    assert orders(result) == [["B#1", "A#1", "C#1"]]
    far = (
        window("PANEL", "A", 0, 0, 50, 20),
        window("PANEL", "B", 40, 10, 50, 20),
        window("PANEL", "C", 200, 0, 50, 20),
    )
    old, dialog = menu(tmp_path / "far", *far)  # B and A overlap but only A and C swap: the moved pair is apart
    result = referenceplan2070.fills(sheet(shown(**{"C#1": {"s": 1}, "B#1": {"s": 1}, "A#1": {"s": 1}})), old, dialog)
    assert orders(result) == []


def test_the_order_a_dialog_already_has_writes_nothing(tmp_path):
    old, dialog = menu(tmp_path, window("PANEL", "A"), window("PANEL", "B"))
    result = referenceplan2070.fills(sheet(shown(**{"A#1": {"s": 1}, "B#1": {"s": 1}})), old, dialog)
    assert [item for item in result.fills if item.prop == "ORDER"] == []


def test_a_scroll_box_rests_where_the_game_left_it_and_a_file_that_says_so_is_left_alone(tmp_path):
    box = window("SCROLLBOX", "BOX")
    result = given(tmp_path, {"BOX": {"s": 1, "h": [0, 300]}}, box)
    assert props(result, "BOX", "SCROLLY") == [300] and props(result, "BOX", "SCROLLX") == []
    assert result.applied["scroll"] == 1
    stored = window("SCROLLBOX", "BOX", body="<SCROLLY>300</SCROLLY>")
    assert props(given(tmp_path, {"BOX": {"s": 1, "h": [0, 300]}}, stored), "BOX", "SCROLLY") == []


def test_the_counts_say_what_was_written_what_varied_and_what_was_left(tmp_path):
    result = given(
        tmp_path,
        {"A": {"s": 0}, "B": {"s": "~"}, "C": {"s": 0, "n": 2}},
        window("PANEL", "A"),
        window("PANEL", "B"),
        window("PANEL", "C"),
    )
    assert result.applied["shown"] == 1 and result.varying["shown"] == 1 and result.left_out["partial"] == 1


def test_a_window_sized_by_code_takes_the_size_of_the_screen_asked_for_or_is_left_out_when_the_sizes_differ(tmp_path):
    old, dialog = menu(tmp_path, window("PANEL", "M", 0, 10, 954, 200))
    root = {"s": 1, "k": {"M#1": {"s": 1, "m": 1, "x": [0, 10, 954, 36]}}}
    reference = sheet(root)
    entry = reference.m_data["dialogs"]["MENU"]
    entry["sizes"]["2560x1440"] = {"MENU#1": {"s": 1, "k": {"M#1": {"s": 1, "m": 1, "x": [0, 10, 954, 60]}}}}
    entry["readings"]["2560x1440"] = 9  # the main size: 9 readings against 3
    big = referenceplan2070.fills(reference, old, dialog)
    assert props(big, "M", "HEIGHT") == [50]  # the main size's, without a screen asked for
    asked = referenceplan2070.fills(reference, old, dialog, "1920x1080")
    assert props(asked, "M", "HEIGHT") == [26]  # the reading at the screen the caller places at
    entry["sizes"]["1920x1080"] = {}
    entry["readings"]["1920x1080"] = 0
    left = referenceplan2070.fills(reference, old, dialog, "1920x1080")
    assert props(left, "M", "HEIGHT") == [] and left.left_out["screen"] == 1


def test_a_card_layout_can_keep_its_other_cards_placed(tmp_path):
    cards = "".join(window("PANEL", name) for name in ("ONE", "TWO"))
    old, dialog = menu(tmp_path, window("CARDLAYOUT", "PAGES", body=cards))
    reference = sheet(shown(PAGES={"s": 1, "a": "TWO#1"}))
    dropped = referenceplan2070.fill_dialog(reference, old, dialog).dialog
    kept = referenceplan2070.fill_dialog(reference, old, dialog, is_page_kept=True).dialog
    assert [child.path_id for child in dropped.children[0].children] == ["TWO"]
    assert [child.path_id for child in kept.children[0].children] == ["TWO", "ONE"]


def test_a_gated_window_and_everything_below_it_is_not_shown_or_hidden_by_the_sheet(tmp_path):
    old, dialog = menu(tmp_path, window("PANEL", "ROW", body=window("PANEL", "STATE")), window("PANEL", "OTHER"))
    reference = sheet(shown(ROW={"s": 0, "k": {"STATE#1": {"s": 0}}}, OTHER={"s": 0}))
    filled = referenceplan2070.fill_dialog(reference, old, dialog, gated=("ROW",))
    assert [item.window for item in filled.sheet.fills if item.prop == "VISIBLE"] == ["MENU/OTHER"]
    assert filled.sheet.left_out["rule"] == 2 and filled.sheet.applied["shown"] == 1


def test_a_dialog_nothing_applies_to_comes_back_as_it_was(tmp_path):
    old, dialog = menu(tmp_path, window("PANEL", "A"))
    assert referenceplan2070.fill_dialog(sheet(shown(A={"s": 1})), old, dialog).dialog is dialog


def test_the_scripts_scale_is_not_stopped_by_the_sheet(tmp_path):
    exits = {"MouseExit": SCALE_DOWN}
    old, dialog = menu(tmp_path, window("BUTTON", "S", 10, 10, 100, 40, events=exits))
    filled = referenceplan2070.fill_dialog(sheet(shown(S={"s": 1})), old, dialog).dialog
    assert float(scene.build(old, filled, "Normal", (400.0, 300.0)).children[0].props["SCALEX"]) == 0.8


def box_with_rows(tmp_path, first: dict, second: dict, props: str = ""):
    rows = window("PANEL", "A") + window("PANEL", "B")
    box = window("BOXLAYOUT", "BOX", 0, 0, 200, 100, rows + "<LINECOLUMNCOUNT>20</LINECOLUMNCOUNT>" + props)
    old, dialog = menu(tmp_path, box)
    root = shown(BOX={"s": 1, "k": {"B#1": second, "A#1": first}})  # the game held B before A
    return referenceplan2070.fills(sheet(root), old, dialog)


def orders(result) -> list:
    return [item.value for item in result.fills if item.prop == "ORDER"]


def test_a_box_layouts_order_is_written_only_where_the_readings_follow_the_boxs_own_direction(tmp_path):
    # a box puts its rows by the order, so a reordered box whose rows the readings show off its stack (or not at all)
    # would stand where the game has nothing: the order stays the file's
    down = {"s": 1, "d": [0, 10, 200, 40]}, {"s": 1, "d": [0, 50, 200, 80]}
    follows = box_with_rows(tmp_path / "a", down[1], down[0])  # B at 10, A at 50: down, as a box stacks by default
    assert orders(follows) == [["B#1", "A#1"]]
    unread = box_with_rows(tmp_path / "b", {"s": 1, "d": "~"}, down[0])
    assert orders(unread) == [] and unread.left_out["order"] == 1
    reversed_pair = box_with_rows(tmp_path / "c", down[0], down[1])  # B at 50 before A at 10: against a downward box
    assert orders(reversed_pair) == [] and reversed_pair.left_out["order"] == 1
    bottom_up = box_with_rows(tmp_path / "d", down[0], down[1], "<TOP_TO_BOTTOM>0</TOP_TO_BOTTOM>")
    assert orders(bottom_up) == [["B#1", "A#1"]]  # the same pair is right in a box that stacks up from the bottom
    right_to_left = {"s": 1, "d": [100, 0, 50, 20]}, {"s": 1, "d": [0, 0, 50, 20]}
    row_box = "<LINE_ORDER>0</LINE_ORDER><LEFT_TO_RIGHT>0</LEFT_TO_RIGHT>"
    assert orders(box_with_rows(tmp_path / "e", right_to_left[1], right_to_left[0], row_box)) == [["B#1", "A#1"]]
    assert orders(box_with_rows(tmp_path / "f", right_to_left[1], right_to_left[0], "<LINE_ORDER>0</LINE_ORDER>")) == []


def test_a_row_the_readings_hold_all_zero_is_not_drawn_and_shows_no_order(tmp_path):
    undrawn = box_with_rows(tmp_path / "a", {"s": 1, "d": [0, 0, 0, 0]}, {"s": 1, "d": [0, 10, 200, 40]})
    assert orders(undrawn) == [] and undrawn.left_out["order"] == 1  # one drawn row: nothing to compare
    same_place = box_with_rows(tmp_path / "b", {"s": 1, "d": [0, 50, 10, 10]}, {"s": 1, "d": [0, 50, 10, 10]})
    assert orders(same_place) == [] and same_place.left_out["order"] == 1  # strictly: the same place is no step


def test_a_shown_row_that_reads_all_zero_still_holds_its_place_in_the_line(tmp_path):
    def three(name: str, first: list, last: list):
        rows = window("PANEL", "A") + window("PANEL", "B") + window("PANEL", "C")
        props = "<LINE_ORDER>0</LINE_ORDER><LINECOLUMNCOUNT>2</LINECOLUMNCOUNT>"
        old, dialog = menu(tmp_path / name, window("BOXLAYOUT", "BOX", 0, 0, 200, 100, rows + props))
        kids = {"C#1": {"s": 1, "d": first}, "A#1": {"s": 1, "d": [0, 0, 0, 0]}, "B#1": {"s": 1, "d": last}}
        return referenceplan2070.fills(sheet(shown(BOX={"s": 1, "k": kids})), old, dialog)

    # C, A, B in the game: with two to a line B starts the next line, so it must stand below C (A is not drawn)
    assert orders(three("a", [0, 0, 50, 20], [0, 50, 50, 20])) == [["C#1", "A#1", "B#1"]]
    beside = three("b", [0, 0, 50, 20], [60, 0, 50, 20])
    assert orders(beside) == [] and beside.left_out["order"] == 1

"""One test per rule an edit must meet before anything is written."""

import pytest
from tests.guiold.guiwritefakes import (
    BOX_UID,
    COMPONENT_UID,
    DIALOG_FILE,
    MENU,
    OK_UID,
    TEMPLATE_FILE,
    TEXT_ID,
    TITLE_UID,
    install,
    label,
    new_dialog,
)

from annotoolbox.guiold import guiedit2070 as edits
from annotoolbox.guiold.guicheck2070 import check_edit


@pytest.fixture
def old(tmp_path):
    return install(tmp_path)


def _reasons(edit, old) -> str:
    return "; ".join(str(problem) for problem in check_edit(edit, old))


def _change(uid=BOX_UID, props=None, path="TEST/BOX", file=DIALOG_FILE):
    return edits.SGuiEdit(changes=[edits.SChange(file, uid, props or {"ALPHA": "1"}, path)])


def test_an_edit_that_meets_every_rule_has_no_problem(old):
    edit = edits.SGuiEdit(
        [edits.SChange(DIALOG_FILE, BOX_UID, {"TOOLTIP": "x", "BACKGROUND": "(invalid)"}, "TEST/BOX")],
        [edits.SAddition(DIALOG_FILE, BOX_UID, label("NEW", 1000), after=OK_UID)],
        [edits.SHiding(DIALOG_FILE, OK_UID, "TEST/BOX/OK")],
        [new_dialog("mine", 2000)],
    )
    assert check_edit(edit, old) == []


def test_an_edit_naming_a_uid_that_does_not_exist_is_refused(old):
    assert "has no widget with UNIQUEID 4242" in _reasons(_change(uid=4242, path=None), old)
    assert "UNIQUEID 4242" in _reasons(edits.SGuiEdit(hidden=[edits.SHiding(DIALOG_FILE, 4242)]), old)


def test_an_edit_naming_a_file_the_game_lacks_is_refused(old):
    assert "has no dialog or template" in _reasons(_change(file=MENU + "none.dlg"), old)


def test_a_path_that_no_longer_matches_is_reported_not_applied(old):
    assert "is TEST/BOX, not TEST/OTHER" in _reasons(_change(path="TEST/OTHER"), old)


def test_a_widget_cannot_be_hidden_in_a_template_and_a_template_has_no_children(old):
    template_uid = 300
    assert "not a widget" in _reasons(edits.SGuiEdit(hidden=[edits.SHiding(TEMPLATE_FILE, template_uid)]), old)
    addition = edits.SAddition(TEMPLATE_FILE, template_uid, label("NEW", 1000))
    assert "has no children" in _reasons(edits.SGuiEdit(additions=[addition]), old)


def test_an_added_widget_may_not_reuse_an_id_of_the_game_or_of_the_edit(old):
    taken = edits.SGuiEdit(additions=[edits.SAddition(DIALOG_FILE, BOX_UID, label("NEW", OK_UID))])
    assert f"UNIQUEID {OK_UID} is used in {DIALOG_FILE}" in _reasons(taken, old)
    twice = edits.SGuiEdit(additions=[edits.SAddition(DIALOG_FILE, BOX_UID, label(name, 1000)) for name in ("A", "B")])
    assert "used twice in the edit" in _reasons(twice, old)


def _with_slot(slot):
    widget = label("NEW", 1000)
    widget.events = (edits.SEventSpec("Click", "x", slot),)
    return edits.SGuiEdit(additions=[edits.SAddition(DIALOG_FILE, BOX_UID, widget, after=OK_UID)])


def test_an_event_with_a_script_and_no_slot_is_an_error(old):
    problems = [str(p) for p in check_edit(_with_slot(""), old)]
    assert len(problems) == 1 and "has a script and no slot: it would not run" in problems[0]
    assert "New_Click" in problems[0]  # the name it suggests, in the shipped style
    assert check_edit(_with_slot("New_Click"), old) == []


def test_a_slot_is_an_identifier_and_unique_in_its_dialog(old):
    assert any("is not an identifier" in str(p) for p in check_edit(_with_slot("New Click"), old))
    assert any("slot Ok_Click is used twice" in str(p) for p in check_edit(_with_slot("Ok_Click"), old))  # the game's
    twice = edits.SGuiEdit(
        additions=[edits.SAddition(DIALOG_FILE, BOX_UID, label(name, 1000 + n)) for n, name in enumerate(("A", "B"))]
    )
    assert check_edit(twice, old) == []
    for addition in twice.additions:
        addition.widget.events = (edits.SEventSpec("Click", "x", "Same_Click"),)
    assert any("slot Same_Click is used twice" in str(p) for p in check_edit(twice, old))


def test_an_added_widget_needs_a_free_name_among_its_siblings(old):
    same = edits.SGuiEdit(additions=[edits.SAddition(DIALOG_FILE, BOX_UID, label("OK", 1000))])
    assert "already has a child named OK" in _reasons(same, old)
    inner = label("X", 1000)
    inner.children = (label("Y", 1001), label("Y", 1002))
    assert "two children are named Y" in _reasons(
        edits.SGuiEdit(additions=[edits.SAddition(DIALOG_FILE, BOX_UID, inner)]), old
    )


def test_the_sibling_an_addition_follows_must_be_a_child_of_its_parent(old):
    item = edits.SAddition(DIALOG_FILE, BOX_UID, label("NEW", 1000), after=BOX_UID)
    assert "is not a child of BOX" in _reasons(edits.SGuiEdit(additions=[item]), old)


def test_only_widget_kinds_are_added(old):
    for kind in ("FRAME", "TEMPLATE", "NOPE"):
        widget = label("NEW", 1000)
        widget.kind = kind
        assert "not a widget kind to add" in _reasons(
            edits.SGuiEdit(additions=[edits.SAddition(DIALOG_FILE, BOX_UID, widget)]), old
        )


def test_a_text_id_that_does_not_exist_is_refused_and_one_that_does_is_taken(old):
    assert "text id 999 does not exist" in _reasons(_change(props={"TEXTSETTING": {"TEXTGUID": "999"}}), old)
    assert (
        check_edit(
            _change(uid=TITLE_UID, props={"TEXTSETTING": {"TEXTGUID": str(TEXT_ID)}}, path="TEST/BOX/TITLE"), old
        )
        == []
    )
    assert check_edit(_change(props={"TEXTSETTING": {"TEXTGUID": "-1"}}), old) == []


def test_a_background_and_a_component_that_do_not_exist_are_refused(old):
    assert "background gone.bkg does not exist" in _reasons(_change(props={"BACKGROUND": "gone.bkg"}), old)
    assert "component 5 is not in __custom_windows" in _reasons(_change(props={"STRUCTTEMPLATEREF": "5"}), old)
    assert check_edit(_change(props={"STRUCTTEMPLATEREF": str(COMPONENT_UID)}), old) == []


def test_a_template_the_widget_names_must_exist(old):
    widget = label("NEW", 1000)
    widget.templates = ("GONE",)
    assert "template GONE is not in the game" in _reasons(
        edits.SGuiEdit(additions=[edits.SAddition(DIALOG_FILE, BOX_UID, widget)]), old
    )
    new_template = edits.SNewFile(MENU + "mine_template.tpl", edits.SWidgetSpec("TEMPLATE", "MINE_TEMPLATE", 3000))
    widget.templates = ("MINE_TEMPLATE",)  # a template of the same edit counts
    assert (
        check_edit(
            edits.SGuiEdit(additions=[edits.SAddition(DIALOG_FILE, BOX_UID, widget)], new_files=[new_template]), old
        )
        == []
    )


def test_a_new_dialog_may_not_clash_with_a_dialog_or_a_file_of_the_game(old):
    clash = new_dialog("mine", 2000)
    clash.widget.path_id = "TEST"
    assert "the game has a dialog named TEST" in _reasons(edits.SGuiEdit(new_files=[clash]), old)
    again = new_dialog("test", 2000)
    assert "already has" in _reasons(edits.SGuiEdit(new_files=[again]), old)


def test_a_new_dialog_names_a_pool_group_the_game_has(old):
    assert "pool group None is not one of Default, Game" in _reasons(
        edits.SGuiEdit(new_files=[new_dialog("mine", 2000, None)]), old
    )
    assert "pool group 'Nope'" in _reasons(edits.SGuiEdit(new_files=[new_dialog("mine", 2000, "Nope")]), old)


def test_a_new_file_has_its_name_its_place_and_its_shape(old):
    wrong_name = new_dialog("mine", 2000)
    wrong_name.widget.path_id = "OTHER"
    assert "is not the file name mine" in _reasons(edits.SGuiEdit(new_files=[wrong_name]), old)
    elsewhere = new_dialog("mine", 2000)
    elsewhere.file = "data/config/gui/sub/mine.dlg"
    assert "directly in" in _reasons(edits.SGuiEdit(new_files=[elsewhere]), old)
    for escaping in ("..\\mine.dlg", "C:mine.dlg", "mine..dlg"):  # one name, no folder part on Windows either
        leaving = new_dialog("mine", 2000)
        leaving.file = MENU + escaping
        assert "directly in" in _reasons(edits.SGuiEdit(new_files=[leaving]), old), escaping
    not_frame = new_dialog("mine", 2000)
    not_frame.widget.kind = "PANEL"
    assert "a dialog is a FRAME" in _reasons(edits.SGuiEdit(new_files=[not_frame]), old)
    twice = edits.SGuiEdit(new_files=[new_dialog("mine", 2000), new_dialog("mine", 2100)])
    assert "mine.dlg is written twice" in _reasons(twice, old)


def test_a_new_template_is_a_bare_template_with_a_free_name(old):
    taken = edits.SNewFile(MENU + "button.tpl", edits.SWidgetSpec("TEMPLATE", "BUTTON", 3000))
    reasons = _reasons(edits.SGuiEdit(new_files=[taken]), old)
    assert "already has" in reasons and "has a template named BUTTON" in reasons
    heavy = edits.SNewFile(
        MENU + "fresh.tpl", edits.SWidgetSpec("PANEL", "FRESH", 3000, children=(label("A", 3001),)), "Game"
    )
    reasons = _reasons(edits.SGuiEdit(new_files=[heavy]), old)
    assert "without children" in reasons and "no pool group" in reasons


def test_a_change_to_a_new_file_belongs_in_its_widget(old):
    new = new_dialog("mine", 2000)
    edit = edits.SGuiEdit(hidden=[edits.SHiding(new.file, 2001)], new_files=[new])
    assert "is a new file of this edit" in _reasons(edit, old)

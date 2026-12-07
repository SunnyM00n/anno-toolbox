"""The writer changes only what the edit touches, writes new dialogs in the game's style, and refuses before writing."""

import json

import pytest
from tests.guiold.guiwritefakes import (
    BOX_UID,
    DIALOG,
    DIALOG_FILE,
    MENU,
    OK_UID,
    PLAIN_FILE,
    TEMPLATE_FILE,
    TITLE_UID,
    install,
    label,
    new_dialog,
)

from annotoolbox.guiold import guiedit2070 as edits
from annotoolbox.guiold import guifolder2070
from annotoolbox.guiold.gui2070 import parse_widget_file
from annotoolbox.guiold.guifolder2070 import EDIT_FILE, REPORT_FILE, template_users, write_to_folder
from annotoolbox.guiold.guiverify2070 import verify
from annotoolbox.guiold.guiwrite2070 import CGuiRefused, SComposed, compose
from annotoolbox.guiold.poolgroups2070 import POOLGROUPS, read_pools


@pytest.fixture
def old(tmp_path):
    return install(tmp_path / "game")


def _written(edit, old, file=DIALOG_FILE) -> str:
    return compose(edit, old).files[file].decode()


def test_a_changed_property_replaces_only_its_text(old):
    edit = edits.SGuiEdit(changes=[edits.SChange(DIALOG_FILE, BOX_UID, {"EXTENT": {"LEFT": "55"}}, "TEST/BOX")])
    assert _written(edit, old) == DIALOG.replace("<LEFT>10<", "<LEFT>55<")


def test_a_new_property_is_inserted_before_the_events_and_the_widgets(old):
    edit = edits.SGuiEdit(changes=[edits.SChange(DIALOG_FILE, OK_UID, {"ALPHA": "0.5"})])
    assert _written(edit, old) == DIALOG.replace("      <EVENTLIST>", "      <ALPHA>0.5</ALPHA>\r\n      <EVENTLIST>")


def test_a_new_field_of_a_group_goes_into_the_group(old):
    edit = edits.SGuiEdit(changes=[edits.SChange(DIALOG_FILE, BOX_UID, {"EXTENT": {"TOP": "7"}})])
    assert _written(edit, old) == DIALOG.replace(
        "      <LEFT>10</LEFT>\r\n", "      <LEFT>10</LEFT>\r\n      <TOP>7</TOP>\r\n"
    )


def test_a_group_may_be_written_into_an_empty_element_of_the_file(old):
    edit = edits.SGuiEdit(changes=[edits.SChange(DIALOG_FILE, BOX_UID, {"BACKGROUND": {"STATE": "1"}})])
    assert "    <BACKGROUND>\r\n      <STATE>1</STATE>\r\n    </BACKGROUND>" in _written(edit, old)


def test_a_value_equal_to_the_games_leaves_the_file_unwritten(old):
    edit = edits.SGuiEdit(changes=[edits.SChange(DIALOG_FILE, BOX_UID, {"EXTENT": {"LEFT": "10"}})])
    assert compose(edit, old).files == {}


def test_a_hidden_widget_has_visible_zero_and_stays_in_the_file(old):
    edit = edits.SGuiEdit(hidden=[edits.SHiding(DIALOG_FILE, TITLE_UID, "TEST/BOX/TITLE")])
    written = _written(edit, old)
    assert written == DIALOG.replace(
        "      </TEXTSETTING>\r\n", "      </TEXTSETTING>\r\n      <VISIBLE>0</VISIBLE>\r\n"
    )
    assert "TITLE" in written


def test_an_added_widget_is_a_block_after_its_sibling_with_lua_events(old):
    edit = edits.SGuiEdit(additions=[edits.SAddition(DIALOG_FILE, BOX_UID, label("NEW", 1000), after=OK_UID)])
    written = _written(edit, old)
    block = written[
        written.index("    <LABEL>\r\n      <PATHID>NEW") : written.index("    <LABEL>\r\n      <PATHID>TITLE")
    ]
    assert block.count("\n") == block.count("\r\n") == 18
    assert '<SCRIPT><![CDATA[print("a < b")\r\nend]]></SCRIPT>' in block
    assert (
        "<TYPE>Click</TYPE>\r\n          <SLOT>New_Click</SLOT>\r\n          <SCRIPTABLE/>" in block
    )  # TYPE, SLOT, SCRIPT
    assert written.replace(block, "") == DIALOG


def test_a_widget_added_with_no_sibling_named_is_the_last_child(old):
    edit = edits.SGuiEdit(additions=[edits.SAddition(DIALOG_FILE, BOX_UID, label("NEW", 1000))])
    assert _written(edit, old).endswith("    </LABEL>\r\n  </PANEL>\r\n</FRAME>")
    assert _written(edit, old).index("PATHID>NEW<") > _written(edit, old).index("PATHID>TITLE<")


def test_a_file_in_another_style_is_edited_in_its_own_style(old):
    edit = edits.SGuiEdit(
        changes=[edits.SChange(PLAIN_FILE, 201, {"ALPHA": "1"})],
        additions=[edits.SAddition(PLAIN_FILE, 200, label("NEW", 1000), after=201)],
    )
    written = compose(edit, old).files[PLAIN_FILE]
    assert written.startswith(b"\xef\xbb\xbf<FRAME>\n\t<PATHID>PLAIN") and written.endswith(b"</LABEL>\n</FRAME>\n")
    assert b"\r" not in written and b"\t\t<ALPHA>1</ALPHA>\n\t</LABEL>\n\t<LABEL>\n\t\t<PATHID>NEW" in written


def test_a_new_dialog_is_written_in_the_games_style_and_joins_its_pool_group(old):
    composed = compose(edits.SGuiEdit(new_files=[new_dialog("mine", 2000)]), old)
    data = composed.files[MENU + "mine.dlg"]
    assert (
        data.startswith(b"<FRAME>\r\n  <PATHID>MINE</PATHID>")
        and not data.endswith(b"\n")
        and b"\xef\xbb\xbf" not in data
    )
    assert composed.created == [MENU + "mine.dlg"] and composed.changed == [POOLGROUPS]
    assert read_pools(composed.files[POOLGROUPS]) == {"Default": ["TEST"], "Game": ["MINE"]}


def test_a_new_template_has_no_pool_entry_and_a_dialog_with_none_leaves_the_pools_unwritten(old):
    template = edits.SNewFile(
        MENU + "fresh.tpl", edits.SWidgetSpec("TEMPLATE", "FRESH", 3000, props={"LAYOUTMODEH": "1"})
    )
    composed = compose(edits.SGuiEdit(new_files=[template]), old)
    assert POOLGROUPS not in composed.files and composed.files[MENU + "fresh.tpl"].endswith(b"</TEMPLATE>")


def test_every_written_file_reads_back_as_the_edit_says(old):
    edit = edits.SGuiEdit(
        [edits.SChange(DIALOG_FILE, BOX_UID, {"EXTENT": {"LEFT": "55", "TOP": "1"}, "ALPHA": "0.5"})],
        [edits.SAddition(DIALOG_FILE, BOX_UID, label("NEW", 1000), after=OK_UID)],
        [edits.SHiding(DIALOG_FILE, TITLE_UID)],
        [new_dialog("mine", 2000)],
    )
    composed = compose(edit, old)
    assert verify(composed, edit, old) == []
    box = parse_widget_file(composed.files[DIALOG_FILE]).children[0]
    assert [child.path_id for child in box.children] == ["OK", "NEW", "TITLE"]
    assert box.children[1].events[0].script == 'print("a < b")\nend'


def test_a_file_that_does_not_read_back_as_the_edit_says_is_found(old):
    edit = edits.SGuiEdit(changes=[edits.SChange(DIALOG_FILE, BOX_UID, {"ALPHA": "1"})])
    composed = compose(edit, old)
    composed.files[DIALOG_FILE] = composed.files[DIALOG_FILE].replace(b"<ALPHA>1<", b"<ALPHA>2<")
    assert verify(composed, edit, old) == [f"{DIALOG_FILE}: reading it back does not give the edited tree"]
    composed.files[DIALOG_FILE] = b"<FRAME>"
    assert "cannot be read back" in verify(composed, edit, old)[0]


def test_a_broken_rule_refuses_the_edit_with_every_reason_and_writes_nothing(old, tmp_path):
    edit = edits.SGuiEdit(
        changes=[edits.SChange(DIALOG_FILE, 4242, {"ALPHA": "1"})],
        additions=[edits.SAddition(DIALOG_FILE, BOX_UID, label("NEW", OK_UID))],
    )
    out = tmp_path / "out"
    with pytest.raises(CGuiRefused) as refused:
        write_to_folder(edit, old, out)
    assert len(refused.value.problems) == 2 and "4242" in str(refused.value)
    assert not out.exists()


def test_a_file_that_would_land_outside_the_folder_refuses_and_writes_nothing(old, tmp_path, monkeypatch):
    out = tmp_path / "out"
    composed = SComposed(files={"../escape.dlg": b"x", DIALOG_FILE: b"y"}, created=["../escape.dlg"])
    monkeypatch.setattr(guifolder2070, "compose", lambda *_args: composed)
    monkeypatch.setattr(guifolder2070, "verify", lambda *_args: [])
    with pytest.raises(CGuiRefused, match=r"\.\./escape\.dlg would be written outside"):
        write_to_folder(edits.SGuiEdit(), old, out)
    assert not (tmp_path / "escape.dlg").exists() and not out.exists()


def test_a_property_that_cannot_be_placed_in_the_file_refuses_with_the_file(old):
    edit = edits.SGuiEdit(changes=[edits.SChange(DIALOG_FILE, BOX_UID, {"EXTENT": "5"})])
    with pytest.raises(CGuiRefused, match=r"test\.dlg: <EXTENT> holds elements"):
        compose(edit, old)


def test_writing_to_a_folder_gives_the_sources_the_edit_and_a_report(old, tmp_path):
    out = tmp_path / "out"
    edit = edits.SGuiEdit(
        changes=[
            edits.SChange(DIALOG_FILE, BOX_UID, {"EXTENT": {"LEFT": "55"}}),
            edits.SChange(TEMPLATE_FILE, 300, {"LAYOUTMODEH": "2"}),
        ],
        new_files=[new_dialog("mine", 2000)],
    )
    report = write_to_folder(edit, old, out)
    assert sorted(path.relative_to(out).as_posix() for path in out.rglob("*") if path.is_file()) == sorted(
        [DIALOG_FILE, TEMPLATE_FILE, MENU + "mine.dlg", POOLGROUPS, EDIT_FILE, REPORT_FILE]
    )
    assert (out / DIALOG_FILE).read_bytes() == DIALOG.replace("<LEFT>10<", "<LEFT>55<").encode()
    assert edits.read_edit((out / EDIT_FILE).read_text(encoding="utf-8")) == edit
    summary = json.loads((out / REPORT_FILE).read_text(encoding="utf-8"))
    assert summary["created"] == report.created == [MENU + "mine.dlg"]
    assert summary["template_users"] == {TEMPLATE_FILE: 1}  # the one button that names it
    assert not list(out.rglob("*.part"))


def test_the_widgets_a_changed_template_reaches_are_counted_through_template_chains(old):
    assert template_users(old, [TEMPLATE_FILE]) == {TEMPLATE_FILE: 1}

"""The edit file is read strictly: an unknown key, a wrong type or another version is refused, never dropped."""

import json

import pytest
from tests.guiold.guiwritefakes import DIALOG_FILE, OK_UID, label, new_dialog

from annotoolbox.guiold import guiedit2070 as edits


def _full() -> edits.SGuiEdit:
    return edits.SGuiEdit(
        [edits.SChange(DIALOG_FILE, 101, {"EXTENT": {"LEFT": "5"}}, "TEST/BOX")],
        [edits.SAddition(DIALOG_FILE, 101, label("NEW", 1000), after=OK_UID)],
        [edits.SHiding(DIALOG_FILE, OK_UID)],
        [new_dialog("mine", 2000)],
    )


def test_an_edit_written_and_read_again_is_the_same_edit():
    edit = _full()
    assert edits.read_edit(edits.render_edit(edit)) == edit


def test_the_files_of_an_edit_are_listed_once_in_order():
    assert _full().files() == [DIALOG_FILE, new_dialog("mine", 2000).file]
    assert edits.SGuiEdit().is_empty() and not _full().is_empty()


def test_numbers_in_properties_are_kept_as_text():
    text = json.dumps({"version": 1, "changes": [{"file": "f", "uid": 1, "set": {"ALPHA": 0.5, "ZORDER": 3}}]})
    assert edits.read_edit(text).changes[0].props == {"ALPHA": "0.5", "ZORDER": "3"}


def test_an_edit_file_of_the_earlier_shape_holding_its_number_under_version_is_carried():
    old = json.dumps({"version": 1, "hidden": [{"file": "f.dlg", "uid": 1}]})
    assert edits.read_edit(old).hidden == edits.read_edit(_edit_text()).hidden
    assert json.loads(edits.render_edit(edits.read_edit(old)))["format"] == 2


def _edit_text(**overrides) -> str:
    base = {"format": 2, "hidden": [{"file": "f.dlg", "uid": 1}]}
    return json.dumps({**base, **overrides})


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("{", "does not read"),
        ("[]", "does not read"),
        (_edit_text(format=9), "newer"),
        (_edit_text(game="anno1404"), "anno1404"),
        (_edit_text(extra=1), "unknown key extra"),
        (_edit_text(hidden={"file": "f"}), "a list is expected"),
        (_edit_text(hidden=[{"file": "f.dlg", "uid": 0}]), "UNIQUEID"),
        (_edit_text(hidden=[{"file": "f.dlg", "uid": True}]), "UNIQUEID"),
        (_edit_text(hidden=[{"file": "f.dlg", "uid": 2**31}]), "UNIQUEID"),
        (_edit_text(hidden=[{"file": "", "uid": 1}]), "text"),
        (_edit_text(changes=[{"file": "f", "uid": 1, "set": {"path_id": "x"}}]), "not a property name"),
        (_edit_text(changes=[{"file": "f", "uid": 1, "set": {"UNIQUEID": "9"}}]), "never changed"),
        (_edit_text(changes=[{"file": "f", "uid": 1, "set": {"TEMPLATE_REF_ID": "T"}}]), "never changed"),
        (_edit_text(changes=[{"file": "f", "uid": 1, "set": {"A": [1]}}]), "text or a number"),
    ],
)
def test_a_bad_edit_file_is_refused_with_its_reason(text, reason):
    with pytest.raises(edits.CGuiEditError, match=reason):
        edits.read_edit(text)


def test_an_event_of_an_added_widget_carries_its_lua_and_its_slot():
    widget = {
        "kind": "LABEL",
        "path_id": "N",
        "uid": 5,
        "events": [{"type": "Click", "slot": "N_Click", "script": "x"}],
    }
    text = _edit_text(additions=[{"file": "f", "parent": 1, "widget": widget}])
    event = edits.read_edit(text).additions[0].widget.events[0]
    assert (event.type, event.slot, event.script) == ("Click", "N_Click", "x")
    assert '"slot": "N_Click"' in edits.render_edit(edits.read_edit(text))
    widget["events"] = [{"type": "Click", "slot": 3, "script": "x"}]
    with pytest.raises(edits.CGuiEditError, match="slot: a text is expected"):
        edits.read_edit(_edit_text(additions=[{"file": "f", "parent": 1, "widget": widget}]))
    widget["events"] = [{"type": "Click"}]
    with pytest.raises(edits.CGuiEditError, match="missing key script"):
        edits.read_edit(_edit_text(additions=[{"file": "f", "parent": 1, "widget": widget}]))

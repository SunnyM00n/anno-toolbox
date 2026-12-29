"""The reference sheet's reader: a sheet by its dialogs and screen sizes, and the errors of a file that is none."""

from __future__ import annotations

import json

import pytest
from tests.guiold.referencefakes import sheet, shown

from annotoolbox.guiold import reference2070
from annotoolbox.guiold.reference2070 import CReferenceError


def test_a_dialog_gives_its_windows_by_name_path_and_how_many_readings_held_it():
    reference = sheet(shown(A={"s": 0}), readings=4)
    assert reference.tree("menu")["MENU#1"]["k"]["A#1"] == {"s": 0}
    assert reference.readings_of("Menu") == 4 and reference.readings_of("menu", "2560x1440") == 0
    assert reference.dialogs() == ["MENU"] and reference.dates == ["2026-12-21"] and reference.build == "3.0.8051.0"
    assert reference.tree("OTHER") == {} and reference.readings_of("OTHER") == 0


def test_a_screen_size_the_sheet_lacks_takes_its_first_and_a_repeated_one_points_at_the_first():
    reference = sheet(shown(), extra={})
    entry = reference.m_data["dialogs"]["MENU"]
    entry["sizes"]["2560x1440"] = {"same": "1920x1080"}
    assert reference.tree("MENU", "2560x1440") == reference.tree("MENU", "1920x1080") != {}
    assert reference.tree("MENU", "1280x720") == reference.tree("MENU")


def test_the_main_size_is_where_most_readings_were_taken_and_a_tie_keeps_the_default_size():
    reference = sheet(shown(), readings=1)
    reference.m_data["dialogs"]["MENU"]["readings"]["2560x1440"] = 22
    assert reference.main_size("menu") == "2560x1440"
    reference.m_data["dialogs"]["MENU"]["readings"]["2560x1440"] = 1
    assert reference.main_size("MENU") == "1920x1080"
    assert reference.main_size("OTHER") == "1920x1080"
    reference.m_data["dialogs"]["MENU"]["readings"].clear()  # a dialog without a reading
    assert reference.main_size("MENU") == "1920x1080"


@pytest.mark.parametrize(
    "text",
    [
        "",
        "{",
        "[]",
        "null",
        json.dumps({"format": 2, "dialogs": {}}),
        json.dumps({"format": 1}),
        json.dumps({"format": 1, "dialogs": []}),
        json.dumps({"format": 1, "dialogs": {"A": []}}),
        json.dumps({"format": 1, "dialogs": {"A": {"sizes": {}}}}),
    ],
)
def test_a_text_that_is_no_sheet_raises_the_sheets_own_error(text):
    with pytest.raises(CReferenceError):
        reference2070.parse(text)


def test_a_file_that_cannot_be_read_raises_the_sheets_own_error(tmp_path):
    with pytest.raises(CReferenceError):
        reference2070.read(tmp_path / "missing.json")
    (tmp_path / "bad.json").write_bytes(b"\xff\xfe\x00")
    with pytest.raises(CReferenceError):
        reference2070.read(tmp_path / "bad.json")


def test_the_shipped_sheet_is_a_sheet():
    reference = reference2070.shipped()
    assert reference is not None and reference.dialogs() and reference.dates


def test_a_dialog_is_held_by_any_reading_and_its_sizes_come_default_first():
    reference = sheet(shown(), readings=1)
    reference.m_data["dialogs"]["MENU"]["readings"]["1280x720"] = 4
    reference.m_data["dialogs"]["MENU"]["readings"]["2560x1440"] = 2
    assert reference.holds("menu") and not reference.holds("ELSEWHERE")
    assert reference.sizes_of("MENU") == ["1920x1080", "1280x720", "2560x1440"]
    assert reference.sizes_of("ELSEWHERE") == []

"""What installed mods do to each other (modloader/modconflicts.py)."""

from __future__ import annotations

from annotoolbox.modloader import modconflicts
from annotoolbox.modloader.mods import CMod


def mod(root, mod_id, guids=(), incompatible=()):
    folder = root / mod_id
    folder.mkdir(parents=True)
    assets = "".join(
        f"<Asset><Template>T</Template><Values><Standard><GUID>{g}</GUID><Name>n{g}</Name></Standard></Values></Asset>"
        for g in guids
    )
    ops = f'<ModOp Type="add" GUID="1" Path="/Values/Assets">{assets}</ModOp>' if guids else ""
    (folder / "assets.xml").write_text(f"<ModOps>{ops}</ModOps>", encoding="utf-8", newline="\n")
    info = f'{{"ModID": "{mod_id}", "Category": "Test", "ModName": {{"English": "{mod_id}"}}, "Version": "1"}}'
    (folder / "modinfo.json").write_text(info, encoding="utf-8", newline="\n")
    return CMod(m_folder=folder, m_info={}, m_mod_id=mod_id, m_incompatible=list(incompatible))


def test_the_assets_of_a_mod_are_the_ones_its_adding_operations_bring(tmp_path):
    assert modconflicts.assets_of(mod(tmp_path, "a", [10, 11]).m_folder) == {10: ("T", "n10"), 11: ("T", "n11")}


def test_a_guid_two_mods_add_is_one_row_naming_both_in_load_order(tmp_path):
    first, second, third = mod(tmp_path, "a", [10, 11]), mod(tmp_path, "b", [11, 12]), mod(tmp_path, "c", [20])
    (row,) = modconflicts.find_conflicts([first, second, third])
    assert row.code == "C01" and row.mods == ("a", "b") and "11" in row.message


def test_many_shared_guids_are_counted_and_the_list_is_cut(tmp_path):
    a, b = mod(tmp_path, "a", range(1, 8)), mod(tmp_path, "b", range(1, 8))
    (row,) = modconflicts.find_conflicts([a, b])
    assert "7 GUID(s)" in row.message and "and 4 more" in row.message


def test_a_guid_the_game_has_is_named_only_when_the_games_guids_are_given(tmp_path):
    only = mod(tmp_path, "a", [10, 11])
    assert modconflicts.find_conflicts([only]) == []
    (row,) = modconflicts.find_conflicts([only], {11: "T"})
    assert row.code == "C02" and row.mods == ("a",) and "11" in row.message


def test_an_enabled_mod_listing_another_enabled_one_as_incompatible_is_named(tmp_path):
    a, b = mod(tmp_path, "a", incompatible=["B"]), mod(tmp_path, "b")
    (row,) = modconflicts.find_conflicts([a, b])
    assert row.code == "C03" and row.mods == ("a", "b") and "incompatible" in row.line()
    assert modconflicts.find_conflicts([a]) == []  # the other is not enabled


def test_a_file_that_is_not_xml_adds_nothing_and_no_mods_give_no_rows(tmp_path):
    broken = mod(tmp_path, "a", [10])
    (broken.m_folder / "bad.xml").write_text("<ModOps", encoding="utf-8", newline="\n")
    assert list(modconflicts.assets_of(broken.m_folder)) == [10]
    assert modconflicts.find_conflicts([]) == []


def test_the_silent_drops_come_with_the_id_of_the_mod_that_has_them(tmp_path):
    bad = mod(tmp_path, "bad")
    (bad.m_folder / "bad.xml").write_text("<ModOps", encoding="utf-8", newline="\n")
    rows = modconflicts.silent_drops([bad, mod(tmp_path, "fine")])
    broken = [mod_id for mod_id, finding in rows if "bad.xml" in finding.where]
    assert broken and set(broken) == {"bad"}

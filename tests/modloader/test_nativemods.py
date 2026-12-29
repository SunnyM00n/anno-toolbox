"""The one rule for the branches folder (modloader/nativemods)."""

from annotoolbox.modloader import nativemods


def test_the_branches_folder_lies_beside_the_mods_folder_the_settings_name(tmp_path):
    mods = tmp_path / "docs" / "mods"
    assert nativemods.branches_folder(str(mods), tmp_path / "user") == tmp_path / "docs" / "branches"
    assert nativemods.branches_folder(mods, tmp_path / "user") == tmp_path / "docs" / "branches"


def test_without_a_mods_folder_it_lies_in_the_games_user_folder(tmp_path):
    user = tmp_path / "user"
    assert nativemods.branches_folder("", user) == user / "branches"
    assert nativemods.branches_folder("  ", user) == user / "branches"

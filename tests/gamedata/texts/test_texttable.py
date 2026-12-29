"""The shared helpers of a game's text table (gamedata/texts/texttable) and of a project's change set file."""

from pathlib import Path
from types import SimpleNamespace

from annotoolbox.gamedata.assets.changeset import change_set_path
from annotoolbox.gamedata.texts import texttable


def test_a_language_folder_name_becomes_a_title():
    assert texttable.language_title("german_formal") == "German Formal"
    assert texttable.language_title("english") == "English"


def test_the_change_set_lies_beside_the_projects_asset_edits_named_after_its_game(tmp_path):
    project = SimpleNamespace(asset_edits=tmp_path / "edits", game="anno117")
    assert change_set_path(project) == Path(tmp_path / "edits" / "anno117.json")

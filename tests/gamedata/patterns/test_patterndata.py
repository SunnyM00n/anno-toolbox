import json
import re
from pathlib import Path

import pytest

from annotoolbox.gamedata.patterns import patterndata

MOD = Path(patterndata.__file__).parent
GAMES = ("117", "2070", "1800", "2205")
MODULE_GAME = {  # the folders of kinds and systems of each game's sheet
    "game117/kinds": "117",
    "game117/systems": "117",
    "game2070/kinds": "2070",
    "game2070/systems": "2070",
    "game1800/kinds": "1800",
    "game1800/systems": "1800",
    "game2205/kinds": "2205",
    "game2205/systems": "2205",
}


def _other_games(game: str) -> re.Pattern:
    return re.compile(r"\b(?:" + "|".join(other for other in GAMES if other != game) + r")\b")


def test_the_folders_of_each_game_hold_its_kinds_and_its_systems():
    assert patterndata.kinds_dir("1800") == patterndata.DATA_DIR / "1800" / "kinds"
    assert patterndata.systems_dir("2205") == patterndata.DATA_DIR / "2205" / "systems"
    for game in GAMES:
        assert list(patterndata.kinds_dir(game).glob("*.json")) and list(patterndata.systems_dir(game).glob("*.json"))


def test_the_pattern_error_is_a_value_error():
    assert issubclass(patterndata.CPatternError, ValueError)


@pytest.mark.parametrize("folder", sorted(MODULE_GAME))
def test_the_kind_and_system_modules_of_a_game_name_no_other_game(folder):
    other = _other_games(MODULE_GAME[folder])
    for path in sorted((MOD / folder).glob("*.py")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            assert not other.search(line), f"{path.name}:{number}: {line.strip()[:90]}"


@pytest.mark.parametrize("game", GAMES)
def test_the_stored_systems_of_a_game_state_no_comparison_with_another_game(game):
    other = _other_games(game)
    for path in sorted(patterndata.systems_dir(game).glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for text in (data["summary"], *data["facts"]):
            assert not other.search(text), f"{path.name}: {text[:90]}"


@pytest.mark.parametrize("game", GAMES)
def test_the_stored_files_point_at_no_document_and_hold_no_build_label_of_an_executable(game):
    for path in sorted(patterndata.DATA_DIR.joinpath(game).glob("*/*.json")):
        head = json.loads(path.read_text(encoding="utf-8"))
        assert "docs" not in head and not str(head["game_build"]).startswith("exe "), path.name


class _Tree:
    def __init__(self, files):
        self.files = files

    def exists(self, rel):
        return rel in self.files

    def read_text(self, rel):
        if rel not in self.files:
            raise OSError(rel)
        return self.files[rel]


def test_a_file_that_does_not_parse_or_read_is_a_pattern_error_for_every_game():
    tree = _Tree({"a.xml": "<broken"})
    for rel in ("a.xml", "none.xml"):
        with pytest.raises(patterndata.CPatternError, match="is not readable"):
            patterndata.parse_file(tree, rel)


def test_the_templates_of_several_files_merge_and_a_missing_file_is_skipped():
    one = "<Templates><Group><Template><Name>A</Name><Properties><Z/><B/></Properties></Template></Group></Templates>"
    tree = _Tree({"t1.xml": one})
    blocks = patterndata.read_templates(tree, ("t0.xml", "t1.xml"))
    assert list(blocks) == ["A"] and blocks["A"] == sorted(blocks["A"])


def test_the_games_share_one_sheet_builder_and_one_system_finder():
    from annotoolbox.gamedata.patterns.game1800 import pattern1800
    from annotoolbox.gamedata.patterns.game2070 import pattern2070
    from annotoolbox.gamedata.patterns.game2205 import pattern2205, patternsystem2205
    from annotoolbox.gamedata.patterns.game2205 import systems as patternsystems2205

    sheet = pattern2070.build_sheet([], {}, {}, "build 1")
    assert sheet.game_build == "build 1" and sheet.index == {}
    assert not hasattr(pattern1800, "_parse") and not hasattr(pattern2205, "_parse")
    assert [s.name for s in patternsystem2205.discover()] == sorted(s.name for s in patternsystem2205.discover())
    assert patternsystems2205.__name__.endswith("game2205.systems")

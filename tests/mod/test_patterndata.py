import json
import re
from pathlib import Path

import pytest

from annotoolbox.mod import patterndata

MOD = Path(patterndata.__file__).parent
GAMES = ("117", "2070", "1800", "2205")
MODULE_GAME = {  # the folders of kinds and systems of each game's sheet
    "patternkinds": "117",
    "patternsystems": "117",
    "assetkinds2070": "2070",
    "patternsystems2070": "2070",
    "assetkinds1800": "1800",
    "patternsystems1800": "1800",
    "assetkinds2205": "2205",
    "patternsystems2205": "2205",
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

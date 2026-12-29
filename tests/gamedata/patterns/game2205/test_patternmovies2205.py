"""The screens of 2205's movies as words (patternmovies2205): the controller's table, the words of a screen, the movies a
system's patterns find, and a release movie or a movie that does not read."""

from __future__ import annotations

import pytest
from tests.gamedata.patterns.game2205.patternmoviefakes import FakeUi, screens_ui

from annotoolbox.formats import feuread as F
from annotoolbox.gamedata.patterns import patterndata
from annotoolbox.gamedata.patterns.game2205 import patternmovies2205

CONTROLLER = "MenuController"  # the fake code's class; the game's is components::MenuController


def test_the_controllers_table_names_the_screen_classes_of_each_movie_file():
    assert patternmovies2205.screen_table(screens_ui(), CONTROLLER) == {"screen.feu": ["Screen"]}


def test_a_movie_the_controller_does_not_list_has_no_screens_and_a_listed_one_has_its_class_and_data_fields():
    found = patternmovies2205.read_screens(screens_ui(), controller=CONTROLLER)
    assert found == {"screen": frozenset({"Screen", "label"})}  # the library movie is not in the table


def test_a_movie_that_does_not_read_goes_to_the_callback_and_is_left_out():
    problems = []
    ui = screens_ui(screen=F.CFeuError("damaged"))
    found = patternmovies2205.read_screens(ui, lambda path, error: problems.append(path), CONTROLLER)
    assert found == {} and problems == ["data/ui/screen.feu"]
    assert patternmovies2205.read_screens(ui, controller=CONTROLLER) == {}  # no callback: the same, silently


def test_a_release_movie_that_does_not_read_or_has_no_controller_raises_the_patterns_error():
    with pytest.raises(patterndata.CPatternError, match="ui_release"):
        patternmovies2205.screen_table(screens_ui(ui_release=F.CFeuError("damaged")))
    assert patternmovies2205.screen_table(screens_ui()) == {}  # the game's controller is not in the fake's code
    with pytest.raises(patterndata.CPatternError, match="ui_release"):
        patternmovies2205.screen_table(FakeUi({}))  # no release movie at all


SCREENS = {"voting": frozenset({"Voting", "Title"}), "tip": frozenset({"InfoTip", "TitleText"}), "bar": frozenset()}


def test_a_pattern_matches_a_whole_word_and_the_movies_come_back_sorted():
    assert patternmovies2205.movies_of(("Voting",), SCREENS) == ["voting"]
    assert patternmovies2205.movies_of(("Title",), SCREENS) == ["voting"]  # TitleText is another word
    assert patternmovies2205.movies_of(("Voting", "Info.*"), SCREENS) == ["tip", "voting"]
    assert patternmovies2205.movies_of((), SCREENS) == [] and patternmovies2205.movies_of(("Nope",), {}) == []


def test_a_pattern_that_is_no_regular_expression_raises_the_patterns_error():
    with pytest.raises(patterndata.CPatternError, match="regular expression"):
        patternmovies2205.movies_of(("(open",), SCREENS)

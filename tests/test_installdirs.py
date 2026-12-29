"""tests/installdirs.py (``pytest --installs``) with a faked discovery: no real install is looked for."""

from __future__ import annotations

import os
from types import SimpleNamespace

import pytest
from tests import installdirs
from tests.fakes import INSTALL_VARS, installed

from annotoolbox.othergames import installs, linuxfinder
from annotoolbox.suite import settings


def test_every_game_has_a_variable():
    assert set(INSTALL_VARS) == set(installs.GAMES)


def test_found_games_fill_unset_variables_and_set_ones_win():
    environ = {"ANNO117_DIR": "mine", "ANNO2070_DIR": ""}
    found = {"mods": "documents", "anno117": "other", "anno2070": "classic", "anno1800": "", "anno1404": "old"}
    lines = installdirs.fill(environ, lambda: found)
    assert environ == {"ANNO117_DIR": "mine", "ANNO2070_DIR": "classic", "ANNO1404_DIR": "old"}
    assert "anno117: mine (from ANNO117_DIR in the environment)" in lines
    assert "anno2070: classic (found on this machine, set as ANNO2070_DIR)" in lines
    assert "anno1800: not found, its tests skip (ANNO1800_DIR names a folder)" in lines
    assert len(lines) == len(INSTALL_VARS)


def test_the_toolbox_discovery_maps_each_folder_to_its_game(tmp_path, monkeypatch):
    folders = []
    for key, game in installs.GAMES.items():
        folder = tmp_path / f"folder-{len(folders)}"  # the folder's name says nothing: the files tell the game
        for name in (game.exes[0], *game.needs):
            path = folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"")
        folders.append((key, folder))
    monkeypatch.setattr(linuxfinder, "applies", lambda: False)
    monkeypatch.setattr(settings, "candidates", lambda: [folder for _, folder in reversed(folders)])
    environ: dict[str, str] = {}
    installdirs.fill(environ, settings.detect)
    assert environ == {INSTALL_VARS[key]: str(folder) for key, folder in folders}


def test_a_test_that_skips_for_want_of_an_install_is_one_that_needs_it():
    def item(*reasons: str):
        marks = [SimpleNamespace(kwargs={"reason": reason}) for reason in reasons]
        return SimpleNamespace(iter_markers=lambda name: marks if name == "skipif" else [])

    assert installdirs.is_install_test(item("needs an Anno 2070 install (ANNO2070_DIR)"))
    assert installdirs.is_install_test(item("no texconv", "needs the Installed game"))
    assert not installdirs.is_install_test(item("needs numpy")) and not installdirs.is_install_test(item())


def test_an_inline_skip_or_a_read_of_an_install_variable_marks_the_test():
    def skips_inline():
        pytest.skip("needs ANNO1404_DIR")

    def reads_the_variable():
        return os.environ.get("ANNO2205_DIR")

    def asks_for_the_game():
        return installed("anno117") or pytest.skip("not there")

    def skips_for_something_else():
        pytest.skip("no OpenGL context")

    def marked(function):
        return installdirs.is_install_test(SimpleNamespace(function=function, iter_markers=lambda name: []))

    assert marked(skips_inline) and marked(reads_the_variable) and marked(asks_for_the_game)
    assert not marked(skips_for_something_else)


def _item(function=None, *fixtures):
    defs = {f.__name__: [SimpleNamespace(func=f)] for f in fixtures}
    return SimpleNamespace(
        function=function, iter_markers=lambda name: [], _fixtureinfo=SimpleNamespace(name2fixturedefs=defs)
    )


def test_only_the_games_own_variables_mark_a_test_not_other_folder_variables():
    def reads_the_registry_folder():
        return os.environ.get("ANNO_GUID_REGISTRY_DIR"), os.environ.get("ANNO_TOOLBOX_GAME_DIR")

    assert not installdirs.is_install_test(_item(reads_the_registry_folder))


def test_a_fixture_that_reads_an_install_variable_marks_the_tests_that_ask_for_it():
    def game():
        return os.environ.get(INSTALL_VARS["anno117"]) or pytest.skip("needs it")

    def test_body():
        return 1

    assert installdirs.is_install_test(_item(test_body, game))
    assert not installdirs.is_install_test(_item(test_body))


def _helper_that_skips():
    return installed("anno117") or pytest.skip("needs it")


def test_a_helper_of_the_same_module_that_asks_for_an_install_marks_its_callers():
    def test_body():
        return _helper_that_skips()

    def other():
        return 1

    assert installdirs.is_install_test(_item(test_body)) and not installdirs.is_install_test(_item(other))


def test_a_skip_that_names_an_install_is_told_from_one_that_names_a_package():
    assert installdirs.skip_names_an_install("Skipped: needs ANNO117_DIR")
    assert installdirs.skip_names_an_install("needs the 2070 install")
    assert not installdirs.skip_names_an_install("Skipped: needs PySide6 (an optional install)")
    assert installdirs.skip_names_an_install("needs an installed Anno 1800 on Windows")
    assert not installdirs.skip_names_an_install("texconv is not installed")
    assert not installdirs.skip_names_an_install("no FXC in the install")


def test_the_option_is_off_unless_asked_for(request):
    assert request.config.getoption("installs") in (False, True)  # registered; a ValueError when it is not

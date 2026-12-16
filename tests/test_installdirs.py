"""tests/installdirs.py (``pytest --installs``) with a faked discovery: no real install is looked for."""

from __future__ import annotations

from types import SimpleNamespace

from tests import installdirs
from tests.fakes import INSTALL_VARS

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


def test_the_option_is_off_unless_asked_for(request):
    assert request.config.getoption("installs") in (False, True)  # registered; a ValueError when it is not

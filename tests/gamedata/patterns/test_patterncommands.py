import argparse

import pytest

from annotoolbox.gamedata.patterns import patterncommands, patterndata


def _run(*argv: str) -> int:
    parser = argparse.ArgumentParser()
    patterncommands.register(parser.add_subparsers(dest="command", required=True))
    args = parser.parse_args(["patterns", *argv])
    return args.func(args)


@pytest.mark.parametrize("game", patterncommands.GAMES)
def test_show_lists_the_stored_kinds_and_systems_of_one_game(game, capsys):
    assert _run(game, "show") == 0
    lines = capsys.readouterr().out.splitlines()
    assert any(line.startswith("kind") for line in lines) and any(line.startswith("system") for line in lines)
    assert not any("no stored file" in line for line in lines)


def test_show_limits_to_one_system_and_names_a_missing_one(capsys):
    assert _run("1800", "show", "--system", "heat") == 0
    assert len(capsys.readouterr().out.splitlines()) == 1
    assert _run("1800", "show", "--system", "nothing") == 1
    assert "no system or area 'nothing'" in capsys.readouterr().out


def test_update_and_check_need_an_install(capsys, monkeypatch):
    monkeypatch.delenv("ANNO2205_DIR", raising=False)
    assert _run("2205", "check") == 1
    assert "ANNO2205_DIR" in capsys.readouterr().out


def test_check_exits_1_on_drift_and_0_when_clean(capsys, monkeypatch):
    monkeypatch.setattr(patterncommands, "work", lambda *args: ["pattern x: drifted"])
    assert _run("1800", "check", "--src", "x") == 1
    assert "drifted" in capsys.readouterr().out
    monkeypatch.setattr(patterncommands, "work", lambda *args: [])
    assert _run("1800", "check", "--src", "x") == 0
    assert "match" in capsys.readouterr().out
    assert _run("1800", "update", "--src", "x") == 0


def test_the_error_of_a_pattern_file_is_printed_not_raised(capsys, monkeypatch):
    def fail(*args):
        raise patterndata.CPatternError("broken")

    monkeypatch.setattr(patterncommands, "work", fail)
    assert _run("117", "update", "--src", "x") == 1
    assert "broken" in capsys.readouterr().out

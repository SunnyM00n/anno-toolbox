"""What the mod manager's window used to decide itself, now without a window: the status line, the project install's
refusal and job, the banner's look and the run of a profile change (modloader/modsummary, projectinstall, profileguard)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from tests.modmgr.modmgrfakes import make_mods_folder

from annotoolbox.modloader import modsummary, profileguard
from annotoolbox.modloader.profiles import CProfileError
from annotoolbox.modmgr import manager, projectinstall


@pytest.fixture
def mods_manager(tmp_path):
    return manager.CModManager("anno117", make_mods_folder(tmp_path), lister=lambda: set())


def test_the_status_line_names_the_profile_the_mods_and_the_folder(mods_manager):
    plan = mods_manager.plan("default")
    active = modsummary.summary_line(mods_manager, "default", plan, True)
    other = modsummary.summary_line(mods_manager, "default", plan, False)
    none = modsummary.summary_line(mods_manager, "", plan, False)
    assert str(mods_manager.m_mods_dir) in active
    assert active != other and other != none
    assert (
        "default" in active and "default" in other and "default" not in none.replace(str(mods_manager.m_mods_dir), "")
    )


def test_a_project_of_another_game_is_refused(tmp_path):
    assert projectinstall.check_game("anno117", "anno117") is None
    refusal = projectinstall.check_game("anno1800", "anno117")
    assert isinstance(refusal, ValueError) and "anno1800" in str(refusal) and "anno117" in str(refusal)


def test_the_install_job_hands_the_project_and_the_folder_to_the_suite(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(
        projectinstall.project, "install", lambda proj, mods, log: seen.append((proj, mods)) or tmp_path / "out"
    )
    marker = SimpleNamespace()
    job = projectinstall.install_job(marker, tmp_path)
    assert seen == []  # nothing runs before the window starts it
    assert job() == tmp_path / "out" and seen == [(marker, tmp_path)]


def test_the_banner_is_dropped_for_another_game_or_a_failed_look():
    assert profileguard.guard_text(True, "The game runs.") == "The game runs."
    assert profileguard.guard_text(True, "") == ""
    assert profileguard.guard_text(False, "The game runs.") is None
    assert profileguard.guard_text(True, OSError("no")) is None


def test_a_change_returns_its_notice_or_the_error_it_met():
    assert profileguard.run_change(lambda name: f"on {name}", "default") == ("on default", None)
    assert profileguard.run_change(lambda name: None, "default") == ("", None)  # type: ignore[arg-type,return-value]

    def refused(_name):
        raise CProfileError("bad")

    notice, error = profileguard.run_change(refused, "default")
    assert notice == "" and isinstance(error, CProfileError)
    notice, error = profileguard.run_change(lambda _n: (_ for _ in ()).throw(PermissionError("held")), "default")
    assert isinstance(error, OSError)
    with pytest.raises(KeyError):  # anything else is a bug, not a refusal
        profileguard.run_change(lambda _n: {}["x"], "default")

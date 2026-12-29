"""``tests/rootguard.py``: what a test left in a top folder, without the tools' own caches."""

from tests import rootguard


def test_files_and_folders_a_test_added_are_named_and_the_tools_caches_are_not(tmp_path):
    (tmp_path / "kept.txt").write_text("x", encoding="utf-8")
    before = rootguard.snapshot(tmp_path)
    assert rootguard.left(tmp_path, before) == []
    (tmp_path / "asset-edits").mkdir()
    (tmp_path / "asset-cache").mkdir()
    (tmp_path / ".pytest_cache").mkdir()
    (tmp_path / ".coverage.host.1234.XyZ").write_text("x", encoding="utf-8")  # a parallel run's coverage data
    (tmp_path / "pytest-of-someone").mkdir()
    assert rootguard.left(tmp_path, before) == ["asset-cache", "asset-edits"]


def test_a_test_runs_in_its_own_folder_so_a_relative_path_never_reaches_the_checkout(tmp_path):
    import os
    from pathlib import Path

    assert Path.cwd().resolve() == tmp_path.resolve()
    Path("asset-cache").mkdir()  # what code under test does with an empty workspace
    assert (tmp_path / "asset-cache").is_dir() and not os.path.samefile(Path.cwd(), Path(__file__).parents[1])


def test_shell_redirect_junk_is_no_leftover(tmp_path):
    before = rootguard.snapshot(tmp_path)
    (tmp_path / "$null").write_text("", encoding="utf-8")
    (tmp_path / "nullable").write_text("", encoding="utf-8")  # only the bare name is junk
    assert rootguard.left(tmp_path, before, pause_s=0) == ["nullable"]
    assert rootguard.is_tool_file("NUL") and rootguard.is_tool_file("nul")  # a device name cannot be made on Windows


def test_a_name_gone_after_the_pause_is_no_leftover(tmp_path, monkeypatch):
    before = rootguard.snapshot(tmp_path)
    (tmp_path / "other-process.tmp").write_text("x", encoding="utf-8")
    (tmp_path / "kept").mkdir()
    monkeypatch.setattr(rootguard.time, "sleep", lambda _s: (tmp_path / "other-process.tmp").unlink())
    assert rootguard.left(tmp_path, before) == ["kept"]


def test_a_lock_file_under_data_is_no_change(tmp_path):
    (tmp_path / "data").mkdir()
    before = rootguard.data_snapshot(tmp_path)
    (tmp_path / "data" / "keys.lock").write_text("", encoding="utf-8")
    assert rootguard.data_changed(tmp_path, before) == []


def test_a_registry_file_that_changed_in_content_is_named(tmp_path):
    guids = tmp_path / "data" / "guids"
    guids.mkdir(parents=True)
    (guids / "a.json").write_text("{1}", encoding="utf-8")
    before = rootguard.guid_digest(tmp_path)
    assert rootguard.guid_changes(tmp_path, before) == []
    (guids / "a.json").write_text("{2}", encoding="utf-8")  # the same size
    (guids / "b.json").write_text("{}", encoding="utf-8")
    assert rootguard.guid_changes(tmp_path, before) == ["a.json", "b.json"]
    assert rootguard.guid_digest(tmp_path / "none") == {}


def test_a_name_removed_during_the_test_is_no_leftover(tmp_path):
    (tmp_path / "gone.txt").write_text("x", encoding="utf-8")
    before = rootguard.snapshot(tmp_path)
    (tmp_path / "gone.txt").unlink()
    assert rootguard.left(tmp_path, before) == []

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


def test_a_name_removed_during_the_test_is_no_leftover(tmp_path):
    (tmp_path / "gone.txt").write_text("x", encoding="utf-8")
    before = rootguard.snapshot(tmp_path)
    (tmp_path / "gone.txt").unlink()
    assert rootguard.left(tmp_path, before) == []

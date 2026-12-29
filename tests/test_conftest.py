"""The run-wide plugin functions of tests/conftest.py: a test file that cannot import an optional package is skipped, not an
error that ends the run, and the workers of a parallel run keep the tests of one group together."""

from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace

import pytest


def _conftest(config):
    here = Path(__file__).with_name("conftest.py")
    return next(p for p in config.pluginmanager.get_plugins() if Path(getattr(p, "__file__", None) or ".") == here)


def _collected(request, error: str) -> pytest.CollectReport:
    """The report pytest's collection function makes of a test file whose import failed with ``error``."""
    collector = request.node.getparent(pytest.Module)
    hook = _conftest(request.config).pytest_make_collect_report(collector)
    next(hook)
    with pytest.raises(StopIteration) as done:
        hook.send(pytest.CollectReport(collector.nodeid, "failed", f"E   {error}", []))
    return done.value.value


@pytest.mark.parametrize("package", ["PySide6", "shiboken6", "numpy"])
def test_a_file_that_needs_a_missing_optional_package_is_skipped(request, package):
    report = _collected(request, f"ModuleNotFoundError: No module named '{package}'")
    assert report.outcome == "skipped" and f"needs {package}" in report.longrepr[2]


def test_a_file_that_needs_any_other_missing_module_still_fails(request):
    report = _collected(request, "ModuleNotFoundError: No module named 'annotoolbox.gone'")
    assert report.outcome == "failed"


def _config(dist: str, workerinput: dict | None = None) -> SimpleNamespace:
    config = SimpleNamespace(
        option=SimpleNamespace(dist=dist, loadgroup=False),
        addinivalue_line=lambda *_: None,
        pluginmanager=SimpleNamespace(register=lambda *_: None),
    )
    config.getvalue = lambda name: getattr(config.option, name)
    if workerinput is not None:
        config.workerinput = workerinput
    return config


def test_a_parallel_runs_workers_learn_that_it_schedules_by_group(request):
    conftest = _conftest(request.config)
    controller = _config("load")
    conftest.pytest_configure(controller)
    node = SimpleNamespace(config=controller, workerinput={})
    conftest.pytest_configure_node(node)
    worker = _config("no", node.workerinput)  # a worker reads the mode from the command line
    conftest.pytest_configure(worker)
    assert controller.option.dist == "loadgroup" and worker.option.loadgroup


def test_the_shared_shader_cache_is_one_folder_for_the_run_and_the_private_cache_is_not(
    shared_shader_cache, tmp_path_factory, request
):
    assert os.environ["ANNO2070_CACHE"] == str(shared_shader_cache) and shared_shader_cache.is_dir()
    assert shared_shader_cache.name == "shared-shader-cache"
    assert "isolated-" not in str(shared_shader_cache)


def test_the_private_cache_of_an_ordinary_test_is_its_own():
    assert "isolated-" in os.environ["ANNO2070_CACHE"]


def _torn_down(request, folder: Path, *, failed: bool = False, error: BaseException | None = None) -> None:
    """Run the conftest's teardown function over a test item whose ``tmp_path`` is ``folder``."""
    conftest = _conftest(request.config)
    item = SimpleNamespace(stash=pytest.Stash())
    item.stash[conftest._TEST_FOLDER] = folder
    if failed:
        item.stash[conftest._KEEP_FOLDER] = True
    hook = conftest.pytest_runtest_teardown(item, None)
    next(hook)
    try:
        hook.throw(error) if error else hook.send(None)
    except StopIteration:
        pass
    except BaseException as raised:
        assert raised is error


def test_the_shipped_catalog_is_read_once_and_each_caller_gets_a_copy(monkeypatch):
    from annotoolbox.infra import i18n

    first = i18n.load_catalog("en")
    monkeypatch.setattr(i18n.json, "loads", lambda text: pytest.fail("the shipped file was read again"))
    second = i18n.load_catalog("en")
    assert second == first and second is not first
    second["common.nothing"] = "changed"
    assert "common.nothing" not in i18n.load_catalog("en")


def test_a_catalog_of_another_folder_or_with_an_override_is_read_for_real(tmp_path, monkeypatch):
    import json

    from annotoolbox.infra import i18n

    shipped = i18n.load_catalog("en")
    shipped_dir = i18n.LANG_DIR
    (tmp_path / "en.json").write_text(json.dumps({"a": {"a.one": "other"}}), encoding="utf-8")
    monkeypatch.setattr(i18n, "LANG_DIR", tmp_path)
    assert i18n.load_catalog("en") == {"a.one": "other"}
    monkeypatch.setattr(i18n, "LANG_DIR", shipped_dir)
    override = tmp_path / "override"
    override.mkdir()
    (override / "en.json").write_text(json.dumps({"a": {"a.two": "mine"}}), encoding="utf-8")
    monkeypatch.setenv(i18n.OVERRIDE_ENV, str(override))
    assert i18n.load_catalog("en") == {**shipped, "a.two": "mine"}


def _folder(tmp_path: Path) -> Path:
    folder = tmp_path / "a-tests-folder"
    (folder / "inner").mkdir(parents=True)
    (folder / "inner" / "file.txt").write_text("x", encoding="utf-8")
    return folder


def test_the_folder_of_a_passed_test_is_removed_once_it_is_torn_down(request, tmp_path):
    folder = _folder(tmp_path)
    _torn_down(request, folder)
    assert not folder.exists()


@pytest.mark.parametrize("how", ["failed", "teardown error"])
def test_the_folder_of_a_failed_test_stays_for_the_look_at_it(request, tmp_path, how):
    folder = _folder(tmp_path)
    _torn_down(request, folder, failed=how == "failed", error=OSError("held") if how != "failed" else None)
    assert (folder / "inner" / "file.txt").is_file()


def test_a_test_that_replaces_rmtree_still_has_its_private_folders_removed(request, tmp_path, monkeypatch):
    import shutil

    def refuse(path, *args, **kwargs):
        raise AssertionError("the test's own rmtree is not the one that removes its folders")

    folder = _folder(tmp_path)
    monkeypatch.setattr(shutil, "rmtree", refuse)
    _torn_down(request, folder)
    assert not folder.exists()

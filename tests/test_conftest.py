"""The run-wide plugin functions of tests/conftest.py: a test file that cannot import an optional package is skipped, not an
error that ends the run, and the workers of a parallel run keep the tests of one group together."""

from __future__ import annotations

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

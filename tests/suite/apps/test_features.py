"""The extension points (suite/apps/features): a point asked from two threads at once waits for the extensions to be
registered whole."""

from __future__ import annotations

import threading
import time
import types

import pytest

from annotoolbox.suite.apps import features


def test_a_point_asked_while_another_thread_registers_waits_for_the_whole_registration(monkeypatch):
    def register() -> None:
        features.register("checks", "first", 1)
        time.sleep(0.2)  # the extensions' modules being imported
        features.register("checks", "second", 2)

    monkeypatch.setattr(features, "_g_points", {})
    monkeypatch.setattr(features, "_g_loaded", [])
    monkeypatch.setattr(features, "module", lambda name: types.SimpleNamespace(register=register))
    found: list[dict] = []
    worker = threading.Thread(target=lambda: found.append(features.extensions("checks")))
    worker.start()
    time.sleep(0.05)
    found.append(features.extensions("checks"))
    worker.join()
    assert found == [{"first": 1, "second": 2}] * 2


def _failing_register(monkeypatch, error: Exception) -> None:
    def register() -> None:
        features.register("checks", "before", 1)
        raise error

    monkeypatch.setattr(features, "_g_points", {})
    monkeypatch.setattr(features, "_g_loaded", [])
    monkeypatch.setattr(features, "_g_failure", [])
    monkeypatch.setattr(features, "module", lambda name: types.SimpleNamespace(register=register))


def test_an_extension_package_that_fails_to_import_is_recorded_and_what_it_registered_stays(monkeypatch):
    _failing_register(monkeypatch, ImportError("no module named 'gadget'"))
    assert features.extensions("checks") == {"before": 1}  # no exception for the caller, every later call alike
    assert features.extensions("checks") == {"before": 1}
    assert features.failure() == "ImportError: no module named 'gadget'"


def test_a_clean_load_has_no_failure(monkeypatch):
    monkeypatch.setattr(features, "_g_points", {})
    monkeypatch.setattr(features, "_g_loaded", [])
    monkeypatch.setattr(features, "_g_failure", [])
    monkeypatch.setattr(features, "module", lambda name: None)  # this edition carries no extensions
    features.extensions("checks")
    assert features.failure() == ""


def test_a_project_build_names_the_extensions_that_did_not_load(monkeypatch, tmp_path):
    from annotoolbox.suite.project import buildparts, project

    _failing_register(monkeypatch, SyntaxError("bad line"))
    assert buildparts._extensions_part() == []  # nothing asked for the extensions yet: nothing lost
    features.extensions("checks")
    folder = project.CProject(folder=tmp_path / "p", mod_id="m")
    parts = buildparts._extensions_part()
    assert [part.key for part in parts] == ["unloaded:extensions"]
    assert parts[0].has_work(folder)  # it always stops the build
    with pytest.raises(ValueError, match="SyntaxError: bad line") as stopped:
        parts[0].render(folder, None, print)
    assert "wasn't built" in str(stopped.value)
    monkeypatch.setattr(features, "_g_failure", [])
    assert buildparts._extensions_part() == []


def test_a_library_that_is_not_installed_is_not_an_extension_failure(monkeypatch):
    _failing_register(monkeypatch, ModuleNotFoundError("No module named 'numpy'", name="numpy"))
    with pytest.raises(ModuleNotFoundError):
        features.extensions("checks")  # as before: the caller's own rule for a missing library
    assert features.failure() == ""
    _failing_register(monkeypatch, ModuleNotFoundError("No module named 'x'", name=features.ROOT + ".gone"))
    features.extensions("checks")
    assert features.failure().startswith("ModuleNotFoundError")  # a module of our own package is a failure

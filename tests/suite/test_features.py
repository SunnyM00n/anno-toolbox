"""The extension points (suite/features): a point asked from two threads at once waits for the extensions to be
registered whole."""

from __future__ import annotations

import threading
import time
import types

from annotoolbox.suite import features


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

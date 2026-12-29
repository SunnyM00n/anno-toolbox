"""The bus (``suite.apps.appbus``): providers, queries, the contract checks on both sides and the built-in provider."""

from __future__ import annotations

import pytest

from annotoolbox.suite.apps import appbus


@pytest.fixture(autouse=True)
def clean_bus():
    appbus.reset()
    appbus.g_has_loaded_builtin = True  # these tests register their own providers
    yield
    appbus.reset()


def test_a_query_reaches_its_provider_and_returns_the_answer():
    appbus.provide("asset.files", lambda payload: {"files": [payload["game"] + ".xml"]}, "assets")
    assert appbus.query("asset.files@1", {"game": "anno117"}) == {"files": ["anno117.xml"]}
    assert appbus.is_provided("asset.files")


def test_a_query_nobody_provides_is_an_error():
    with pytest.raises(appbus.CServiceError, match="nobody provides asset.files@1.0"):
        appbus.query("asset.files", {"game": "anno117"})


@pytest.mark.parametrize("name", ["no.such_service", "settings.changed", "file.view"])
def test_only_a_catalogued_query_can_be_asked_or_provided(name):
    with pytest.raises(appbus.CServiceError, match="not a catalogued query"):
        appbus.query(name, {})
    with pytest.raises(appbus.CServiceError, match="not a catalogued query"):
        appbus.provide(name, lambda payload: payload, "x")


def test_a_request_that_breaks_the_contract_names_the_provider_and_the_field():
    appbus.provide("asset.files", lambda payload: {"files": []}, "assets")
    with pytest.raises(appbus.CServiceError, match=r"request to assets: field 'game' is not str"):
        appbus.query("asset.files", {"game": 5})


def test_an_answer_that_breaks_the_contract_is_refused():
    appbus.provide("asset.files", lambda payload: {"files": "not a list"}, "assets")
    with pytest.raises(appbus.CServiceError, match=r"answer of assets: field 'files' is not str\[\]"):
        appbus.query("asset.files", {"game": "anno117"})


def test_withdrawing_an_owner_removes_what_it_provides():
    appbus.provide("asset.files", lambda payload: {"files": []}, "assets")
    appbus.provide("island.files", lambda payload: {"files": []}, "islands")
    appbus.withdraw("assets")
    assert not appbus.is_provided("asset.files")
    assert appbus.is_provided("island.files")


def test_the_built_in_providers_load_on_the_first_query(monkeypatch):
    from annotoolbox.islandkit import islandfiles

    seen = []

    class FakeReport:
        configs = {"b.cfg", "a.cfg"}

        def lines(self):
            return ["report"]

    def fake_check(game, folder, scratch, count, progress):
        seen.append((game, str(folder), count))
        progress("an island")
        return FakeReport()

    monkeypatch.setattr(islandfiles, "check_islands", fake_check)
    appbus.reset()
    answer = appbus.query("island.check_files", {"game": "anno1800", "folder": "install", "count": 2})
    assert answer == {"configs": ["a.cfg", "b.cfg"], "lines": ["report"]}
    assert seen == [("anno1800", "install", 2)]

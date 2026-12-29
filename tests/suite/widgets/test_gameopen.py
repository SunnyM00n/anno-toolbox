"""``suite.widgets.gameopen``: which tree a window gets, with and without the settings' higher-resolution textures."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from annotoolbox.sources import gametree
from annotoolbox.suite.background import CBackground
from annotoolbox.suite.settings import CSettings
from annotoolbox.suite.widgets import gameopen


class FakeStatusWindow:
    def statusBar(self):
        return self

    def showMessage(self, _text: str) -> None:
        pass


@pytest.mark.parametrize(
    "reads_textures,setting,wanted",
    [(True, "textures", "textures"), (True, "", None), (False, "textures", None)],
)
def test_only_a_view_that_asks_reads_the_replaced_textures(
    qt, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reads_textures, setting, wanted
):
    asked = []
    monkeypatch.setattr(gametree, "open_game", lambda _key, _folder, _cache, texture_intake=None: asked.append(texture_intake))  # fmt: skip
    settings = CSettings(workspace=str(tmp_path), anno2070=str(tmp_path), texture_intake=setting)
    assert gameopen.open_installed(
        FakeStatusWindow(),
        settings,
        "anno2070",
        CBackground(None),
        then=lambda _tree: None,
        is_waiting=True,
        does_read_textures=reads_textures,
    )
    assert asked == [Path(wanted) if wanted else None]


def test_the_setting_is_saved_and_read_back(tmp_path: Path):
    path = tmp_path / "settings.json"
    CSettings(texture_intake="D:/textures", last_game_scan="2026-12-05", mods="m").save(path)
    assert CSettings.load(path).texture_intake == "D:/textures" and CSettings().texture_intake == ""

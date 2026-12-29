"""Every way a UI editor window gets game data hands the shell the interface-size source (``window.m_scaling``): a window
as it is built (the standalone run and the Toolbox's app factory build it so), a game opened on it, and the game_opened call
on its own. Without it the size menu stays empty and says nothing."""

from __future__ import annotations

from types import SimpleNamespace

from PySide6.QtWidgets import QMenu
from tests.uiedit.uieditfakes import settle_window

from annotoolbox.infra.i18n import tr
from annotoolbox.suite.apps import apps
from annotoolbox.suite.settings import CSettings
from annotoolbox.uiedit import gamedataview, sizepresets
from annotoolbox.uiengine import gamedata, scalingpresets

SIX = ("MonitorSmall", "MonitorMedium", "MonitorBig", "TelevisionSmall", "TelevisionMedium", "TelevisionBig")


def _data() -> SimpleNamespace:
    items = "".join(f"<{name}><Value>{1 + number / 10}</Value></{name}>" for number, name in enumerate(SIX))
    asset = (
        "<Asset><Template>UIConfigScaling</Template><Values><Standard><GUID>50286</GUID></Standard>"
        f"<UIConfigScaling><Scalings>{items}</Scalings></UIConfigScaling></Values></Asset>"
    )
    return SimpleNamespace(m_assets=gamedata.CAssets.from_xml({50286: asset}))


def _size_names(window) -> list[str]:
    return [
        action.text().split("  ")[0].split(" ", 1)[1] for action in window.size_menu.actions() if "  " in action.text()
    ]


def test_a_window_as_it_is_built_has_the_source_and_its_menu_says_to_open_a_game(qt, tmp_path):
    from annotoolbox.uiedit.uiwindow import CUiWindow

    window = CUiWindow(CSettings(workspace=str(tmp_path / "ws"), project=str(tmp_path / "proj")))
    assert window.m_scaling is scalingpresets
    assert window.size_menu.actions()[0].text() == tr("ui.size_no_game")
    window.close()


def test_the_suites_app_factory_builds_a_window_with_the_source(qt, tmp_path):
    shell = SimpleNamespace(m_settings=CSettings(workspace=str(tmp_path / "ws")), m_settings_path=tmp_path / "s.json")
    window = apps._ui_phoenix(shell)
    assert window.m_scaling is scalingpresets
    window.close()


def test_a_game_opened_on_the_window_lists_the_six_presets_once_its_data_is_there(window):
    assert window.m_scaling is scalingpresets and isinstance(window.size_menu, QMenu)
    window.game_data = _data()
    sizepresets.game_data_arrived(window)
    assert _size_names(window) == list(SIX)


def test_game_opened_on_its_own_hands_the_source_over_again_and_drops_the_old_games_data(window):
    del window.m_scaling
    window.game_data = _data()
    gamedataview.game_opened(window, window.game)
    settle_window(window)
    assert window.m_scaling is scalingpresets

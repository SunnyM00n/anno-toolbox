"""``uiedit/previewmenus``: View > Sample values for variables is off by default, is kept in the settings and lays the
preview out again."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QMenu
from tests.sources.sourcesfakes import fake_mod

from annotoolbox.infra.i18n import tr
from annotoolbox.uiedit import phoenixdraw, previewmenus, sizepresets
from annotoolbox.uiengine import gamedata, scalingpresets


def test_the_variables_switch_is_off_by_default_kept_and_applied(qt):
    views: list = []
    window = SimpleNamespace(
        settings=SimpleNamespace(apps={}),
        m_source=phoenixdraw.registered(),
        preview=SimpleNamespace(set_backend=lambda _backend: None, drawn_by=SimpleNamespace(connect=lambda _f: None)),
        m_ctx=object(),
        _set_view=lambda **values: views.append(values),
    )
    menu = QMenu()
    previewmenus.install(window, menu)
    action = window.sample_variables_action
    assert not action.isChecked() and previewmenus.kept_variables(window) == "written"
    assert "&" in action.text()  # an access key
    action.trigger()
    assert views[-1] == {"variables": "sample"} and previewmenus.kept_variables(window) == "sample"
    action.trigger()
    assert views[-1] == {"variables": "written"} and previewmenus.kept_variables(window) == "written"


SIX = (("MonitorSmall", "0.88"), ("MonitorMedium", "1"), ("MonitorBig", "1.125"), ("TelevisionSmall", "1.25"),
       ("TelevisionMedium", "1.375"), ("TelevisionBig", "1.5"))  # fmt: skip


def _scaling_asset() -> str:
    items = "".join(f"<{name}><Value>{value}</Value></{name}>" for name, value in SIX)
    return (
        "<Asset><Template>UIConfigScaling</Template><Values><Standard><GUID>50286</GUID></Standard>"
        f"<UIConfigScaling><Scalings>{items}</Scalings></UIConfigScaling></Values></Asset>"
    )


def _window(views: list, with_game: bool = True):
    data = SimpleNamespace(m_assets=gamedata.CAssets.from_xml({50286: _scaling_asset()})) if with_game else None
    return SimpleNamespace(
        settings=SimpleNamespace(apps={}),
        m_source=phoenixdraw.registered(),
        preview=SimpleNamespace(set_backend=lambda _backend: None, drawn_by=SimpleNamespace(connect=lambda _f: None)),
        m_ctx=SimpleNamespace(m_ui_scaling=1.0, m_variables="written"),
        _set_view=lambda **values: views.append(values),
        game_data=data,
        m_scaling=scalingpresets,  # what the caller that opens a game hands the shell
    )


def test_the_interface_size_is_one_of_the_games_presets_kept_and_applied(qt):
    views: list = []
    window = _window(views)
    assert previewmenus.kept_interface_size(window) == 1.0
    previewmenus.set_interface_size(window, 1.125)
    assert views[-1] == {"ui_scaling": 1.125} and previewmenus.kept_interface_size(window) == 1.125
    assert previewmenus.kept(window)["interface_preset"] == "MonitorBig"
    window.m_source = SimpleNamespace(apply_shape=lambda ctx, shape: None, shapes=window.m_source.shapes)
    previewmenus.apply_kept(window)
    assert window.m_ctx.m_ui_scaling == 1.125  # a new context takes the kept size
    previewmenus.kept(window).pop("interface_preset")
    previewmenus.kept(window)["interface_size"] = 3.0  # not a preset of the game: the default
    assert previewmenus.kept_interface_size(window) == 1.0


def test_the_menu_lists_the_six_presets_by_name_from_the_asset_and_says_a_size_cannot_be_added(qt):
    window = _window([])
    window.size_menu = QMenu()
    sizepresets.refill(window)
    actions = [action.text() for action in window.size_menu.actions() if action.text()]
    names = [name for name, _value in SIX]
    assert [text.split("  ")[0].split(" ", 1)[1] for text in actions[: len(SIX)]] == names
    assert tr("ui.size_cannot_add") in actions
    last = [action for action in window.size_menu.actions() if action.text().endswith("150 %")][0]
    assert last.toolTip() == tr("ui.size_not_in_menu")


def test_a_shell_that_was_handed_no_engine_part_offers_no_sizes():
    window = _window([])
    del window.m_scaling
    assert sizepresets.presets(window) == [] and sizepresets.factors(window) == []


def test_without_the_game_the_menu_says_to_open_one_and_offers_no_size(qt):
    window = _window([], with_game=False)
    window.size_menu = QMenu()
    sizepresets.refill(window)
    assert window.size_menu.actions()[0].text() == tr("ui.size_no_game")
    assert previewmenus.kept_interface_size(window) == 1.0


def test_a_mods_modop_changes_the_factor_the_menu_shows_and_the_kept_preset_follows_it(qt, tmp_path):
    views: list = []
    window = _window(views)
    window.size_menu = QMenu()
    previewmenus.set_interface_size(window, 1.125)
    op = (
        '<ModOp Type="merge" GUID="50286" Path="/Values/UIConfigScaling/Scalings/MonitorBig"><Value>1.2</Value></ModOp>'
    )
    folder = fake_mod(tmp_path, "sizes", {"data/base/config/export/assets.xml": f"<ModOps>{op}</ModOps>"})
    previewmenus.kept(window)["size_mods"] = [str(folder)]
    sizepresets.game_data_arrived(window)
    assert views[-1] == {"ui_scaling": 1.2} and previewmenus.kept_interface_size(window) == 1.2
    changed = [action.text() for action in window.size_menu.actions() if "MonitorBig" in action.text()]
    assert changed == ["&3 MonitorBig  120 %" + tr("ui.size_changed", base="112.5", mods="sizes")]

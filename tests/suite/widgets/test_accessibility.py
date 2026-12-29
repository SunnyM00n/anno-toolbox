"""The Toolbox's accessibility pieces, offscreen: the interface-size setting (the application's font, at once and
at the next start) and the accessible names of the custom views and the sign-only buttons."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtGui import QGuiApplication

from annotoolbox.suite.look import theme
from annotoolbox.suite.settings import CSettings
from annotoolbox.suite.shell import settingsdialog
from annotoolbox.suite.widgets import inspectorkit


@pytest.fixture
def base_font(qt):
    """The application's font as it was, put back afterwards (the size is a setting of the whole application)."""
    font, base, percent = QGuiApplication.font(), theme._g_base_pt, theme._g_percent
    yield font
    QGuiApplication.setFont(font)
    theme._g_base_pt, theme._g_percent = base, percent
    theme.winui.set_scale(percent / 100.0)


def test_the_interface_size_scales_the_applications_font_from_its_start_size(base_font):
    theme._g_base_pt = None
    start = base_font.pointSizeF()
    if start <= 0:
        pytest.skip("the platform's font is sized in pixels")
    assert theme.apply_size(100) == pytest.approx(start)
    assert theme.apply_size(150) == pytest.approx(start * 1.5)
    assert QGuiApplication.font().pointSizeF() == pytest.approx(start * 1.5)
    assert theme.apply_size(90) == pytest.approx(start * 0.9)  # of the start size, not of the size before
    assert theme.apply_size(7) == pytest.approx(start)  # no size the setting offers: as the system's
    assert 100 in theme.SIZES and list(theme.SIZES) == sorted(theme.SIZES)


def test_settings_offers_the_interface_size_and_applies_it_at_once(base_font, tmp_path):
    theme._g_base_pt = None
    start = base_font.pointSizeF()
    settings = CSettings(workspace=str(tmp_path), interface_size=115)
    dialog = settingsdialog.CSettingsDialog(settings)
    assert [dialog.m_size.itemData(index) for index in range(dialog.m_size.count())] == list(theme.SIZES)
    assert dialog.m_size.currentData() == 115 and dialog.values()["interface_size"] == 115
    dialog.m_size.setCurrentIndex(dialog.m_size.findData(130))
    values = dialog.values()
    assert values["interface_size"] == 130 and isinstance(values["interface_size"], int)
    settingsdialog.applied({"interface_size": values["interface_size"]})
    if start > 0:
        assert QGuiApplication.font().pointSizeF() == pytest.approx(start * 1.3)
    odd = settingsdialog.CSettingsDialog(CSettings(workspace=str(tmp_path), interface_size=42))
    assert odd.m_size.currentIndex() == 0  # a kept value that is no size offered: the first entry, nothing raised


def test_the_size_is_kept_in_the_settings_file(tmp_path):
    path = tmp_path / "settings.json"
    CSettings(workspace=str(tmp_path), interface_size=130).save(path)
    assert CSettings.load(path).interface_size == 130
    assert CSettings(workspace=str(tmp_path)).interface_size == 100


def test_the_custom_views_and_sign_only_buttons_have_accessible_names(qt):
    from PySide6.QtWidgets import QTreeWidget

    from annotoolbox.mapedit.mapview import CMapView
    from annotoolbox.uiedit import phoenixdraw
    from annotoolbox.uiedit.doctabs import CDocTabs
    from annotoolbox.uiedit.graphview import CBindingGraph
    from annotoolbox.uiedit.preview import CPreview
    from annotoolbox.uiedit.timeline import CKeyCanvas

    for view in (CPreview(phoenixdraw.registered()), CBindingGraph(), CKeyCanvas(), CMapView(), CDocTabs()):
        assert view.accessibleName(), type(view).__name__
    assert (
        CPreview(phoenixdraw.registered()).accessibleDescription() and CMapView().accessibleDescription()
    )  # their keys, said
    tree = QTreeWidget()
    chooser = inspectorkit._CChosen(tree, lambda: None)
    assert chooser.m_button.accessibleName() and chooser.m_button.toolTip()  # the button shows only a sign

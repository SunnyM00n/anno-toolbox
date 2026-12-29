"""The WinUI 3 look's materials (``suite/look/glass.py``) against a stand-in for the window manager: when a window or a
pop-up is dressed, what is asked of the system, and the fallbacks (not wanted, no support, transparency off, a refusal,
a window made already). What the materials look like is seen only on a real Windows 11 screen."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QLabel, QMainWindow, QMenu

from annotoolbox.suite.look import glass, theme

TRANSLUCENT = Qt.WidgetAttribute.WA_TranslucentBackground


class FakeDwm:
    """The window manager's two calls recorded; an attribute of ``refused`` answers with an error code."""

    def __init__(self, refused: tuple[int, ...] = ()) -> None:
        self.m_calls: list[tuple[object, int]] = []
        self.m_refused = set(refused)

    def set_attribute(self, hwnd: int, attribute: int, value: int) -> int:
        self.m_calls.append((attribute, value))
        return 0x80070057 if attribute in self.m_refused else 0

    def extend_frame(self, hwnd: int) -> int:
        self.m_calls.append(("frame", -1))
        return 0


@pytest.fixture
def wanted(qt):
    glass.want(True)
    yield
    glass.want(False)


def test_a_backdrop_needs_real_windows_of_windows_11_22h2_and_transparency_on():
    assert glass.available("windows", glass.FIRST_BUILD, True)
    assert not glass.available("windows", glass.FIRST_BUILD - 1, True)  # Windows 10 and the first Windows 11
    assert not glass.available("windows", glass.FIRST_BUILD, False)  # Windows' transparency effects are off
    assert not glass.available("offscreen", glass.FIRST_BUILD, True)  # no window of the system to dress
    assert not glass.available("xcb", 0, True)  # another system


def test_the_tests_platform_never_shows_a_backdrop(wanted):
    window = QMainWindow()
    assert not glass.available() and not glass.dress(window, True)
    assert not window.testAttribute(TRANSLUCENT) and window.property(glass.PROPERTY) is None


def test_a_wanted_backdrop_dresses_a_new_window(wanted):
    window, dwm = QMainWindow(), FakeDwm()
    assert glass.dress(window, True, dwm, is_available=True)
    assert glass.shows(window) and window.testAttribute(TRANSLUCENT)
    assert dwm.m_calls == [
        (glass.DWMWA_USE_IMMERSIVE_DARK_MODE, 1),
        (glass.DWMWA_WINDOW_CORNER_PREFERENCE, glass.DWMWCP_ROUND),
        ("frame", -1),
        (glass.DWMWA_SYSTEMBACKDROP_TYPE, glass.DWMSBT_MAINWINDOW),
    ]
    again = FakeDwm()
    assert glass.dress(window, False, again, is_available=True)  # dressed already: it only follows the scheme
    assert again.m_calls == [(glass.DWMWA_USE_IMMERSIVE_DARK_MODE, 0)]


def test_a_backdrop_that_is_not_wanted_leaves_the_window_alone(qt):
    window, dwm = QMainWindow(), FakeDwm()
    assert not glass.wanted() and not glass.dress(window, True, dwm, is_available=True)
    assert dwm.m_calls == [] and not window.testAttribute(TRANSLUCENT)


def test_a_system_without_the_backdrop_leaves_the_window_opaque(wanted):
    window, dwm = QDialog(), FakeDwm()
    assert not glass.dress(window, True, dwm, is_available=False)  # an older Windows, or transparency turned off
    assert dwm.m_calls == [] and not window.testAttribute(TRANSLUCENT) and not glass.refused(window)


def test_a_window_made_already_keeps_its_opaque_background(wanted):
    window, dwm = QMainWindow(), FakeDwm()
    window.winId()  # its native window exists: the translucent background was decided then
    assert not glass.dress(window, True, dwm, is_available=True)
    assert dwm.m_calls == [] and not window.testAttribute(TRANSLUCENT)


def test_a_refused_backdrop_makes_the_window_fill_its_background(wanted, monkeypatch):
    window, dwm = QMainWindow(), FakeDwm(refused=(glass.DWMWA_SYSTEMBACKDROP_TYPE,))
    assert not glass.dress(window, False, dwm, is_available=True)
    assert glass.refused(window) and not glass.shows(window)
    assert not glass.dress(window, False, dwm, is_available=True)  # not asked a second time
    assert [call for call in dwm.m_calls if call[0] == glass.DWMWA_SYSTEMBACKDROP_TYPE] == [
        (glass.DWMWA_SYSTEMBACKDROP_TYPE, glass.DWMSBT_MAINWINDOW)
    ]
    monkeypatch.setattr(theme, "_g_look", theme.WINUI3)
    monkeypatch.setattr(theme, "_g_is_plain", False)
    monkeypatch.setattr(theme, "_g_winui", theme.winui_colors("light"))
    sheet = theme.stylesheet()
    assert f'QMainWindow[glass="refused"] {{ background: {theme.colors()["bg"]}; }}' in sheet


def test_nothing_is_laid_over_the_backdrop():
    """The material shows as the system draws it: no tint of the Toolbox's, the window paints nothing there."""
    assert not hasattr(glass, "TINT_ALPHA")


def test_acrylic_is_asked_for_only_when_a_person_turned_it_on(qt):
    menu, dwm = QMenu(), FakeDwm()
    glass.want(True)  # the window backdrop alone
    assert not glass.acrylic_wanted() and not glass.dress_flyout(menu, True, dwm, is_available=True)
    assert dwm.m_calls == [] and not menu.testAttribute(TRANSLUCENT) and menu.property(glass.PROPERTY) is None
    glass.want(False)


def test_a_pop_up_is_given_acrylic_once_and_a_refusal_keeps_it_opaque(qt):
    glass.want(True, has_acrylic=True)
    menu, dwm = QMenu(), FakeDwm()
    assert glass.dress_flyout(menu, True, dwm, is_available=True) and glass.shows(menu)
    assert menu.testAttribute(TRANSLUCENT)
    assert dwm.m_calls == [
        (glass.DWMWA_USE_IMMERSIVE_DARK_MODE, 1),
        (glass.DWMWA_SYSTEMBACKDROP_TYPE, glass.DWMSBT_TRANSIENTWINDOW),
        ("frame", -1),
    ]
    assert glass.dress_flyout(menu, True, dwm, is_available=True) and len(dwm.m_calls) == 3  # not asked again
    refused, no = QMenu(), FakeDwm(refused=(glass.DWMWA_SYSTEMBACKDROP_TYPE,))
    assert not glass.dress_flyout(refused, False, no, is_available=True)
    assert glass.refused(refused) and not refused.testAttribute(TRANSLUCENT)  # its opaque background is back
    without = QMenu()
    assert not glass.dress_flyout(without, True, FakeDwm(), is_available=False)  # a system without the material
    assert without.property(glass.PROPERTY) is None and not without.testAttribute(TRANSLUCENT)
    glass.want(False)
    assert not glass.acrylic_wanted()


def test_a_dressed_window_still_draws_its_opaque_parts(wanted):
    """Offscreen the window has no backdrop behind it; what can be checked is that the window alone is translucent
    and a child that fills its own background (a view, a field, the content layer) is drawn as before."""
    window = QMainWindow()
    inner = QLabel("opaque")
    inner.setAutoFillBackground(True)
    window.setCentralWidget(inner)
    assert glass.dress(window, True, FakeDwm(), is_available=True)
    window.resize(200, 120)
    window.show()
    image = inner.grab().toImage()
    assert image.pixelColor(2, 2).alpha() == 255 and inner.property(glass.PROPERTY) is None
    window.close()

"""The Windows 11 look's window backdrop: Mica behind a top-level window, rounded corners and a title bar in the
window's scheme, asked of the desktop window manager (stdlib ``ctypes``; Windows 11 22H2 and later only).

``want(is_on)`` is the setting; ``dress(widget, is_dark)`` gives a top-level window that has no native window yet a
translucent background and the backdrop and returns whether it shows one; ``shows(widget)`` and ``refused(widget)``
say how the window's style sheet must paint (``theme.apply``). Without the backdrop (an older Windows, another
system, Windows' transparency effects off, a refusal) the window stays opaque. docs/start/suite.md, "Look".
"""

from __future__ import annotations

import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication

PROPERTY = "glass"  # a dressed window's dynamic property: ``ON`` or ``REFUSED`` (its style sheet reads it)
ON, REFUSED = "on", "refused"
# The window manager's attributes and values (dwmapi.h, Windows 11 SDK).
DWMWA_USE_IMMERSIVE_DARK_MODE, DWMWA_WINDOW_CORNER_PREFERENCE, DWMWA_SYSTEMBACKDROP_TYPE = 20, 33, 38
DWMWCP_ROUND = 2
DWMSBT_MAINWINDOW = 2  # Mica
FIRST_BUILD = 22621  # Windows 11 22H2: the first build that knows DWMWA_SYSTEMBACKDROP_TYPE
PLATFORM = "windows"  # Qt's platform whose window ids are the system's window handles
TINT_ALPHA = 0.7  # the window colour laid over the backdrop [I]: text keeps 4.5 : 1 over a black or white one
PERSONALIZE = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"

_g_wanted = False


class CDwm:
    """The window manager's two calls, each returning its result code (0: done)."""

    def set_attribute(self, hwnd: int, attribute: int, value: int) -> int:
        import ctypes  # Windows only: the window manager's library

        number = ctypes.c_int(value)
        return int(
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                ctypes.c_void_p(hwnd), ctypes.c_uint(attribute), ctypes.byref(number), ctypes.sizeof(number)
            )
        )

    def extend_frame(self, hwnd: int) -> int:
        """The frame drawn over the whole client area (margins of -1), which is where a backdrop shows."""
        import ctypes  # Windows only

        margins = (ctypes.c_int * 4)(-1, -1, -1, -1)
        return int(ctypes.windll.dwmapi.DwmExtendFrameIntoClientArea(ctypes.c_void_p(hwnd), ctypes.byref(margins)))


def transparency_enabled() -> bool:
    """Windows' setting "Transparency effects" (on where it was never set); False off Windows."""
    try:
        import winreg  # Windows only
    except ImportError:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, PERSONALIZE) as key:
            return bool(winreg.QueryValueEx(key, "EnableTransparency")[0])
    except OSError:
        return True


def windows_build() -> int:
    """The build number of this Windows, 0 on another system."""
    return sys.getwindowsversion().build if sys.platform == "win32" else 0


def available(platform: str | None = None, build: int | None = None, has_transparency: bool | None = None) -> bool:
    """Whether this run can show a backdrop: Qt draws real windows of Windows 11 22H2 or later and the person left
    Windows' transparency effects on. The arguments stand in for what is asked of the system (a test's)."""
    platform = QGuiApplication.platformName() if platform is None else platform
    if platform != PLATFORM or (windows_build() if build is None else build) < FIRST_BUILD:
        return False
    return transparency_enabled() if has_transparency is None else has_transparency


def want(is_on: bool) -> None:
    """The setting: the backdrop is asked for from the next window on."""
    global _g_wanted
    _g_wanted = bool(is_on)


def wanted() -> bool:
    return _g_wanted


def shows(widget) -> bool:
    """Whether the window was given a backdrop: its background is then a tint, not a fill."""
    return widget.property(PROPERTY) == ON


def refused(widget) -> bool:
    """Whether the window was made translucent and then refused its backdrop: it must fill its own background."""
    return widget.property(PROPERTY) == REFUSED


def dress(widget, is_dark: bool, dwm: CDwm | None = None, is_available: bool | None = None) -> bool:
    """Give the top-level ``widget`` the backdrop when it is wanted and the system has it; returns whether it shows
    one. A window already dressed only follows the scheme; one that has its native window already is left opaque
    (the translucent background is decided when that is made: the look shows at the next start). ``dwm`` and
    ``is_available`` stand in for the system (a test's)."""
    if not _g_wanted or not (available() if is_available is None else is_available):
        return shows(widget)
    dwm = dwm or CDwm()
    if shows(widget):
        dwm.set_attribute(int(widget.winId()), DWMWA_USE_IMMERSIVE_DARK_MODE, int(is_dark))
        return True
    if refused(widget) or widget.testAttribute(Qt.WidgetAttribute.WA_WState_Created):
        return False
    widget.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
    hwnd = int(widget.winId())
    dwm.set_attribute(hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE, int(is_dark))
    dwm.set_attribute(hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, DWMWCP_ROUND)
    is_done = dwm.extend_frame(hwnd) == 0 and dwm.set_attribute(hwnd, DWMWA_SYSTEMBACKDROP_TYPE, DWMSBT_MAINWINDOW) == 0
    widget.setProperty(PROPERTY, ON if is_done else REFUSED)
    return is_done

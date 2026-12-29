"""The WinUI 3 look's materials, asked of the desktop window manager (stdlib ``ctypes``; Windows 11 22H2 and later):
Mica behind a top-level window with rounded corners and a title bar in the window's scheme, and, as a trial that is
off unless asked for, Acrylic behind a menu, a combo box's list and a tool tip.

``want(is_on, has_acrylic)`` is the setting; ``dress(widget, is_dark)`` gives a top-level window that has no native
window yet a translucent background and the backdrop and returns whether it shows one, ``dress_flyout`` a pop-up;
``shows`` and ``refused`` say how the window must paint (``theme.apply``). Without the backdrop the window stays
opaque; nothing of the Toolbox's is laid over Mica. docs/start/suite.md, "Look".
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
DWMSBT_TRANSIENTWINDOW = 3  # Acrylic, the backdrop of a window that comes and goes
FIRST_BUILD = 22621  # Windows 11 22H2: the first build that knows DWMWA_SYSTEMBACKDROP_TYPE
PLATFORM = "windows"  # Qt's platform whose window ids are the system's window handles
PERSONALIZE = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"

_g_wanted = False
_g_acrylic = False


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


def want(is_on: bool, has_acrylic: bool = False) -> None:
    """The settings: the backdrop is asked for from the next window on, Acrylic from the next pop-up on."""
    global _g_wanted, _g_acrylic
    _g_wanted, _g_acrylic = bool(is_on), bool(has_acrylic)


def wanted() -> bool:
    return _g_wanted


def acrylic_wanted() -> bool:
    return _g_acrylic


def shows(widget) -> bool:
    """Whether the window was given a backdrop: it then paints nothing itself where the backdrop is to show."""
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


def dress_flyout(widget, is_dark: bool, dwm: CDwm | None = None, is_available: bool | None = None) -> bool:
    """Give the pop-up ``widget`` (a menu, a combo box's list, a tool tip) Acrylic when it is asked for and the
    system has it; returns whether it shows it. Asked once per pop-up; a refusal gives its opaque background back.
    Not seen on a real screen: the setting is off unless a person turns it on (docs/ux-design.md, G.7)."""
    if not _g_acrylic or not (available() if is_available is None else is_available):
        return False
    if widget.property(PROPERTY) is not None:
        return shows(widget)
    dwm = dwm or CDwm()
    widget.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
    hwnd = int(widget.winId())
    dwm.set_attribute(hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE, int(is_dark))
    asked = dwm.set_attribute(hwnd, DWMWA_SYSTEMBACKDROP_TYPE, DWMSBT_TRANSIENTWINDOW)
    is_done = dwm.extend_frame(hwnd) == 0 and asked == 0
    if not is_done:
        widget.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
    widget.setProperty(PROPERTY, ON if is_done else REFUSED)
    return is_done

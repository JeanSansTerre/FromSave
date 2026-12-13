"""Make the Windows title bars dark so they blend in with the rest of the app."""
import ctypes
import sys

from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QWidget

# Window Manager attributes (dwmapi.h). The colour ones need Windows 11; on Windows 10 only
# the dark mode switch applies, which still turns the bar dark.
_USE_IMMERSIVE_DARK_MODE = 20
_BORDER_COLOR = 34
_CAPTION_COLOR = 35
_TEXT_COLOR = 36


def _colorref(hex_color: str) -> int:
    """'#rrggbb' -> the 0x00BBGGRR number Windows expects."""
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return (b << 16) | (g << 8) | r


def style_title_bar(widget: QWidget) -> None:
    """Dark title bar in the app's colours. Does nothing off Windows or on old versions."""
    if sys.platform != "win32":
        return
    try:
        hwnd = int(widget.winId())
        set_attr = ctypes.windll.dwmapi.DwmSetWindowAttribute

        def apply(attr: int, value: int) -> None:
            data = ctypes.c_int(value)
            set_attr(ctypes.c_void_p(hwnd), attr, ctypes.byref(data), ctypes.sizeof(data))

        apply(_USE_IMMERSIVE_DARK_MODE, 1)
        apply(_CAPTION_COLOR, _colorref("#16161a"))
        apply(_BORDER_COLOR, _colorref("#2a2a32"))
        apply(_TEXT_COLOR, _colorref("#d4cfc8"))
    except Exception:  # cosmetic only: never let it stop a window from opening
        pass


class TitleBarStyler(QObject):
    """Application-wide filter: styles every window (main, settings, pop-ups) as it opens."""

    def eventFilter(self, obj, event) -> bool:
        if event.type() == QEvent.Type.Show and isinstance(obj, QWidget) and obj.isWindow():
            style_title_bar(obj)
        return False

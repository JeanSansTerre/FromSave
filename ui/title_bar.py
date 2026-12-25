"""Make the Windows title bars dark so they blend in with the rest of the app."""
import ctypes
import sys

from PySide6.QtCore import QEvent, QObject, QTimer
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


_icon_handles: dict = {}  # loaded once and kept alive for the whole run


def set_native_icon(widget: QWidget, ico_path: str) -> None:
    """Hand Windows the window icon directly (taskbar, Alt-Tab, title bar).

    Qt normally does this, but now and then the taskbar button keeps a placeholder icon when
    Windows reads it before Qt has finished; setting it ourselves removes that race."""
    if sys.platform != "win32":
        return
    try:
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        user32.LoadImageW.restype = wintypes.HANDLE
        user32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
                                      ctypes.c_int, ctypes.c_int, wintypes.UINT]
        user32.SendMessageW.restype = ctypes.c_ssize_t
        user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM,
                                        wintypes.LPARAM]
        hwnd = int(widget.winId())
        # (WM_SETICON size flag, GetSystemMetrics width index, height index)
        for which, cx_idx, cy_idx in ((1, 11, 12), (0, 49, 50)):
            cx, cy = user32.GetSystemMetrics(cx_idx), user32.GetSystemMetrics(cy_idx)
            key = (ico_path, cx, cy)
            if key not in _icon_handles:
                # 0x10 = LR_LOADFROMFILE, 1 = IMAGE_ICON
                _icon_handles[key] = user32.LoadImageW(None, ico_path, 1, cx, cy, 0x10)
            handle = _icon_handles[key]
            if handle:
                user32.SendMessageW(hwnd, 0x0080, which, handle)  # WM_SETICON
    except Exception:  # cosmetic only
        pass


class TitleBarStyler(QObject):
    """Application-wide filter: styles every window (main, settings, pop-ups) as it opens."""

    def __init__(self, parent=None, ico_path: str = "") -> None:
        super().__init__(parent)
        self._ico_path = ico_path

    def eventFilter(self, obj, event) -> bool:
        if event.type() == QEvent.Type.Show and isinstance(obj, QWidget) and obj.isWindow():
            style_title_bar(obj)
            if self._ico_path:
                set_native_icon(obj, self._ico_path)
                # Once more after start-up settles, in case Windows read the icon too early.
                QTimer.singleShot(
                    700, lambda w=obj: set_native_icon(w, self._ico_path) if w.isVisible() else None
                )
        return False

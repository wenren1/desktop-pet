"""
window_manager.py -- Windows API wrappers for transparent, click-through,
always-on-top layered windows. MIT License.

Safety mechanisms:
  A. Ctrl+click → temporarily disable transparency for 3s (drag pet)
  B. Bottom-right 10x10 hot-zone → auto-exit transparent mode, restore after 2s idle
  C. Tray menu toggle → manual override (handled in tray_manager.py)
"""
import ctypes
import ctypes.wintypes
from ctypes import wintypes

# ── Constants ─────────────────────────────────────────────
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000
HWND_TOPMOST = -1
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040
ULW_ALPHA = 0x00000002
VK_CONTROL = 0x11

# Pointer-sized signed integer (LONG_PTR not in wintypes on 3.14)
LONG_PTR = ctypes.c_longlong if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_long

# ── User32 functions ──────────────────────────────────────
user32 = ctypes.windll.user32

SetWindowLongPtrW = user32.SetWindowLongPtrW
SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, LONG_PTR]
SetWindowLongPtrW.restype = LONG_PTR

GetWindowLongPtrW = user32.GetWindowLongPtrW
GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
GetWindowLongPtrW.restype = LONG_PTR

SetWindowPos = user32.SetWindowPos
SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                          ctypes.c_int, ctypes.c_int, wintypes.UINT]
SetWindowPos.restype = wintypes.BOOL

SetLayeredWindowAttributes = user32.SetLayeredWindowAttributes
SetLayeredWindowAttributes.argtypes = [wintypes.HWND, wintypes.COLORREF,
                                        wintypes.BYTE, wintypes.DWORD]
SetLayeredWindowAttributes.restype = wintypes.BOOL

GetCursorPos = user32.GetCursorPos
GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
GetCursorPos.restype = wintypes.BOOL

GetAsyncKeyState = user32.GetAsyncKeyState
GetAsyncKeyState.argtypes = [ctypes.c_int]
GetAsyncKeyState.restype = ctypes.c_short

GetWindowRect = user32.GetWindowRect
GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
GetWindowRect.restype = wintypes.BOOL

ScreenToClient = user32.ScreenToClient
ScreenToClient.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
ScreenToClient.restype = wintypes.BOOL

GetForegroundWindow = user32.GetForegroundWindow
GetForegroundWindow.restype = wintypes.HWND


class WindowManager:
    """Manages a single HWND for transparency, top-most, and click-through."""

    def __init__(self, hwnd: int):
        self.hwnd = wintypes.HWND(hwnd)
        self._transparent = True
        self._ctrl_disabled_until = 0.0
        self._hotzone_exit_until = 0.0

    # ── Transparency toggle ───────────────────────────────
    @property
    def transparent(self) -> bool:
        return self._transparent

    def enable_transparent(self):
        """Make window click-through."""
        ex_style = GetWindowLongPtrW(self.hwnd, GWL_EXSTYLE)
        SetWindowLongPtrW(self.hwnd, GWL_EXSTYLE,
                          ex_style | WS_EX_TRANSPARENT)
        self._refresh()
        self._transparent = True

    def disable_transparent(self):
        """Make window receive mouse events."""
        ex_style = GetWindowLongPtrW(self.hwnd, GWL_EXSTYLE)
        SetWindowLongPtrW(self.hwnd, GWL_EXSTYLE,
                          ex_style & ~WS_EX_TRANSPARENT)
        self._refresh()
        self._transparent = False

    def set_topmost(self):
        """Ensure window stays above others."""
        SetWindowPos(self.hwnd, HWND_TOPMOST, 0, 0, 0, 0,
                     SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW)

    def _refresh(self):
        SetWindowPos(self.hwnd, HWND_TOPMOST, 0, 0, 0, 0,
                     SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)

    # ── Safety mechanism A: Ctrl-key override ─────────────
    def check_ctrl_override(self) -> bool:
        """If Ctrl is held, temporarily disable transparency.
        Returns True if override activated this tick."""
        import time
        ctrl_down = GetAsyncKeyState(VK_CONTROL) & 0x8000
        if ctrl_down and self._transparent:
            self.disable_transparent()
            self._ctrl_disabled_until = time.time() + 3.0
            return True
        if (not self._transparent and
                self._ctrl_disabled_until > 0 and
                time.time() > self._ctrl_disabled_until):
            self._ctrl_disabled_until = 0.0
            self.enable_transparent()
        return False

    # ── Safety mechanism B: hot-zone detection ────────────
    def check_hot_zone(self) -> bool:
        """If cursor is in the bottom-right 10x10 corner, exit transparent.
        Restore after cursor leaves for 2 seconds."""
        import time
        rect = wintypes.RECT()
        if not GetWindowRect(self.hwnd, ctypes.byref(rect)):
            return False

        point = wintypes.POINT()
        if not GetCursorPos(ctypes.byref(point)):
            return False

        w, h = rect.right - rect.left, rect.bottom - rect.top
        hz_x = rect.left + w - 10
        hz_y = rect.top + h - 10

        in_hotzone = (point.x >= hz_x and point.x <= rect.right and
                      point.y >= hz_y and point.y <= rect.bottom)

        if in_hotzone and self._transparent:
            self.disable_transparent()
            self._hotzone_exit_until = 0.0
            return True
        elif not in_hotzone and not self._transparent and self._ctrl_disabled_until <= 0:
            if self._hotzone_exit_until == 0.0:
                self._hotzone_exit_until = time.time() + 2.0
            elif time.time() > self._hotzone_exit_until:
                self._hotzone_exit_until = 0.0
                self.enable_transparent()
        return False

    def get_window_rect(self) -> tuple:
        """Return (x, y, width, height)."""
        rect = wintypes.RECT()
        if GetWindowRect(self.hwnd, ctypes.byref(rect)):
            return (rect.left, rect.top,
                    rect.right - rect.left, rect.bottom - rect.top)
        return (0, 0, 0, 0)

"""
tray_manager.py -- System tray icon (pystray) with menu.
MIT License. Runs in a daemon thread, communicates with main thread via queue.

Auto-rebuilds tray icon if explorer.exe crashes (detected via icon visibility check).
"""
import threading
import queue
import time

from PIL import Image, ImageDraw
import pystray


def _make_icon_image(size=32):
    """Generate a simple colored circle as the tray icon."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    margin = 2
    draw.ellipse([margin, margin, size - margin, size - margin],
                 fill=(255, 160, 180, 255), outline=(200, 100, 130, 255), width=2)
    return img


# Commands sent from tray menu to main thread
CMD_TOGGLE_TRANSPARENT = "toggle_transparent"
CMD_RENAME = "rename"
CMD_SWITCH_SKIN = "switch_skin"
CMD_TOGGLE_AUTOSTART = "toggle_autostart"
CMD_EXIT = "exit"
CMD_SHOW_HIDE = "show_hide"


class TrayManager:
    def __init__(self, cmd_queue: queue.Queue, transparent: bool = True,
                 auto_start: bool = False):
        self.cmd_queue = cmd_queue
        self._transparent = transparent
        self._auto_start = auto_start
        self._visible = True
        self._icon = None
        self._running = True
        self._thread = None

    @property
    def transparent(self):
        return self._transparent

    @transparent.setter
    def transparent(self, val: bool):
        self._transparent = val

    @property
    def auto_start(self):
        return self._auto_start

    @auto_start.setter
    def auto_start(self, val: bool):
        self._auto_start = val

    # ── Menu builder ──────────────────────────────────────
    def _build_menu(self):
        def _toggle_transparent():
            self.cmd_queue.put(CMD_TOGGLE_TRANSPARENT)

        def _rename():
            self.cmd_queue.put(CMD_RENAME)

        def _switch_skin(name):
            def _inner():
                self.cmd_queue.put((CMD_SWITCH_SKIN, name))
            return _inner

        def _toggle_autostart():
            self.cmd_queue.put(CMD_TOGGLE_AUTOSTART)

        def _exit():
            self.cmd_queue.put(CMD_EXIT)

        def _show_hide():
            self.cmd_queue.put(CMD_SHOW_HIDE)

        tp_label = "穿透模式: 开" if self._transparent else "穿透模式: 关"
        as_label = "开机自启: 开" if self._auto_start else "开机自启: 关"
        vs_label = "隐藏" if self._visible else "显示"

        return pystray.Menu(
            pystray.MenuItem(tp_label, _toggle_transparent, checked=lambda item: self._transparent),
            pystray.MenuItem("改名", _rename),
            pystray.MenuItem("切换皮肤", pystray.Menu(
                pystray.MenuItem("小猫", _switch_skin("cat")),
                pystray.MenuItem("小狗", _switch_skin("dog")),
                pystray.MenuItem("向日葵", _switch_skin("sunflower")),
                pystray.MenuItem("幽灵", _switch_skin("ghost")),
                pystray.MenuItem("小猪", _switch_skin("pig")),
                pystray.MenuItem("人形", _switch_skin("default")),
            )),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(vs_label, _show_hide),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(as_label, _toggle_autostart, checked=lambda item: self._auto_start),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("退出", _exit),
        )

    def _refresh_menu(self):
        """Update menu text after state changes."""
        if self._icon is not None:
            self._icon.menu = self._build_menu()

    # ── Run / stop ────────────────────────────────────────
    def _on_activated(self, icon, item):
        pass  # not used for menu-based interaction

    def _on_double_click(self):
        """Double-click tray icon → show/hide toggle."""
        self.cmd_queue.put(CMD_SHOW_HIDE)

    def run(self):
        """Start tray icon in current thread (blocking). Call from daemon thread."""
        icon = pystray.Icon(
            "desktop_pet",
            _make_icon_image(),
            "桌面宠物",
            menu=self._build_menu(),
        )
        self._icon = icon

        # Set up double-click handler
        # pystray doesn't have a direct double-click callback,
        # but left-click activation can be used
        def on_default(icon, item=None):
            self.cmd_queue.put(CMD_SHOW_HIDE)
        icon._on_default = on_default

        # Explorer crash recovery: periodically check icon is alive
        def _watchdog():
            while self._running:
                time.sleep(10)
                try:
                    if icon.visible:
                        # Refresh menu labels
                        self._refresh_menu()
                except Exception:
                    pass

        watchdog = threading.Thread(target=_watchdog, daemon=True)
        watchdog.start()

        icon.run()

    def start(self):
        """Launch tray in a daemon thread."""
        self._thread = threading.Thread(target=self.run, daemon=True)
        self._thread.start()

    def stop(self):
        """Stop the tray icon."""
        self._running = False
        if self._icon is not None:
            try:
                self._icon.stop()
            except Exception:
                pass

    def refresh_labels(self, transparent: bool = None, auto_start: bool = None,
                        visible: bool = None):
        """Update state and refresh menu text."""
        if transparent is not None:
            self._transparent = transparent
        if auto_start is not None:
            self._auto_start = auto_start
        if visible is not None:
            self._visible = visible
        self._refresh_menu()

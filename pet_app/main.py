"""
main.py -- Desktop Pet entry point.
Integrates QApplication + PetEngine + WindowManager + TrayManager.
MIT License.
"""
import sys
import random
import time
import queue

from PySide6.QtWidgets import (QApplication, QWidget, QMenu,
                                QInputDialog)
from PySide6.QtCore import Qt, QTimer, QPoint, QRect
from PySide6.QtGui import QPainter, QFont, QColor, QPen

from pet_engine import PetEngine, PetState
from window_manager import WindowManager
from tray_manager import (TrayManager,
                          CMD_TOGGLE_TRANSPARENT, CMD_RENAME,
                          CMD_SWITCH_SKIN, CMD_TOGGLE_AUTOSTART,
                          CMD_EXIT, CMD_SHOW_HIDE)
from config_manager import (load_config, save_config,
                            set_auto_start, get_auto_start)

PET_W, PET_H = 128, 170
NAME_ZONE_H = 24
SNAP_DURATION_OPTIONS = [15, 30, 45, 60, 75, 90, 105, 120, 135, 150, 165, 180]
SNAP_MAX_MINUTES = 180


def _fmt_minutes(m: int) -> str:
    if m < 60:
        return f"{m}分钟"
    h = m // 60
    r = m % 60
    if r == 0:
        return f"{h}小时"
    return f"{h}小时{r}分钟"


class DesktopPet(QWidget):
    def __init__(self, config: dict, cmd_queue: queue.Queue):
        super().__init__()
        self.config = config
        self.cmd_queue = cmd_queue
        self.tray = None

        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_Hover)
        self.setFocusPolicy(Qt.NoFocus)
        self.setMouseTracking(True)
        self.setFixedSize(PET_W, PET_H)

        x = config.get("window_x", 800)
        y = config.get("window_y", 400)
        self.move(x, y)

        self.engine = PetEngine()
        self.win_mgr = None

        # Status
        self.mood = 80
        self.hunger = 20
        self.thirst = 20

        # Drag
        self._dragging = False
        self._drag_offset = QPoint()

        # Roam
        self._roam_target = None
        self._idle_time = 0.0
        self._roam_idle_threshold = 6.0
        self._speed = 60.0

        # Name visibility
        self._name_visible = True
        self._name_hide_timer = QTimer(self)
        self._name_hide_timer.setSingleShot(True)
        self._name_hide_timer.timeout.connect(self._hide_name)
        if config.get("name_auto_hide", True):
            self._reset_name_timer()

        # Edge snap
        self._snap_target = None
        self._snap_stay_until = 0.0
        self._snap_duration = config.get("snap_duration_minutes", 15) * 60
        self._snap_timer = QTimer(self)
        self._snap_timer.timeout.connect(self._trigger_edge_snap)
        self._schedule_next_snap()

        # Game loop
        fps = config.get("fps", 30)
        self._dt = 1.0 / fps if fps > 0 else 1.0 / 30

        self._tick_timer = QTimer(self)
        self._tick_timer.timeout.connect(self._tick)
        self._tick_timer.start(int(self._dt * 1000))

        self._cmd_timer = QTimer(self)
        self._cmd_timer.timeout.connect(self._poll_commands)
        self._cmd_timer.start(100)

        self._status_timer = QTimer(self)
        self._status_timer.timeout.connect(self._decay_status)
        self._status_timer.start(15000)

        self.show()

    def showEvent(self, event):
        super().showEvent(event)
        if self.win_mgr is None:
            self.win_mgr = WindowManager(int(self.winId()))
            self.win_mgr.set_topmost()
            if self.config.get("transparent_mode", True):
                self.win_mgr.enable_transparent()
            else:
                self.win_mgr.disable_transparent()

    # ── Name visibility ────────────────────────────────────
    def _reset_name_timer(self):
        dur = self.config.get("name_show_duration", 4.0)
        self._name_hide_timer.start(int(dur * 1000))

    def _hide_name(self):
        self._name_visible = False
        self.update()

    def _show_name_temp(self):
        self._name_visible = True
        if self.config.get("name_auto_hide", True):
            if self._name_hide_timer.isActive():
                self._name_hide_timer.stop()
            self._reset_name_timer()
        self.update()

    def enterEvent(self, event):
        self._show_name_temp()

    def leaveEvent(self, event):
        if self.config.get("name_auto_hide", True):
            self._reset_name_timer()

    # ── Edge snap ──────────────────────────────────────────
    def _schedule_next_snap(self):
        if not self.config.get("edge_snap_enabled", True):
            return
        if self._snap_target is not None:
            return
        lo = self.config.get("edge_snap_min_interval", 20)
        hi = self.config.get("edge_snap_max_interval", 90)
        delay = random.randint(lo, hi)
        self._snap_timer.start(delay * 1000)

    def _trigger_edge_snap(self):
        self._snap_timer.stop()
        if self._dragging or self.engine.state == PetState.WALK:
            self._schedule_next_snap()
            return
        if self.win_mgr and not self.win_mgr.transparent:
            self._schedule_next_snap()
            return

        self._do_snap()

    def _do_snap(self):
        screen = QApplication.primaryScreen().availableGeometry()
        cx, cy = self.x(), self.y()

        edges = {
            "left": QPoint(screen.left(), cy),
            "right": QPoint(screen.right() - PET_W, cy),
            "top": QPoint(cx, screen.top()),
            "bottom": QPoint(cx, screen.bottom() - PET_H),
        }
        nearest = min(edges, key=lambda e:
            abs(cx - edges[e].x()) + abs(cy - edges[e].y()))
        target = edges[nearest]

        self._snap_target = target
        self._roam_target = QPoint(target)
        self.engine.set_state(PetState.WALK)
        self.engine.walk_target_x = target.x()
        self.engine.walk_target_y = target.y()
        self._snap_stay_until = time.time() + self._snap_duration

    def set_snap_duration_minutes(self, minutes: int):
        minutes = max(15, min(minutes, SNAP_MAX_MINUTES))
        minutes = (minutes // 15) * 15
        self._snap_duration = minutes * 60
        self.config["snap_duration_minutes"] = minutes
        if self._snap_target is not None:
            self._snap_stay_until = time.time() + self._snap_duration
        save_config(self.config)

    @property
    def is_snapped(self):
        return self._snap_target is not None

    # ── Main tick ──────────────────────────────────────────
    def _tick(self):
        if self.win_mgr:
            self.win_mgr.check_ctrl_override()
            self.win_mgr.check_hot_zone()

        self.engine.update_animation(self._dt)

        if self._snap_target is not None and time.time() > self._snap_stay_until:
            self._snap_target = None
            self._roam_target = None
            self.engine.set_state(PetState.IDLE)
            self._schedule_next_snap()

        self._update_roam(self._dt)
        self.update()

    # ── Auto-roam ──────────────────────────────────────────
    def _update_roam(self, dt):
        if self.engine.state not in (PetState.IDLE, PetState.WALK):
            self._idle_time = 0.0
            self._roam_target = None
            return

        if self._dragging:
            self._roam_target = None
            return

        target = self._snap_target or self._roam_target

        if target is None:
            self._idle_time += dt
            if self._idle_time > self._roam_idle_threshold:
                screen = QApplication.primaryScreen().availableGeometry()
                m = 50
                tx = random.randint(m, screen.width() - PET_W - m)
                ty = random.randint(m, screen.height() - PET_H - m)
                self._roam_target = QPoint(tx, ty)
                self.engine.set_state(PetState.WALK)
                self.engine.walk_target_x = tx
                self.engine.walk_target_y = ty
        else:
            self._idle_time = 0.0
            cx, cy = self.x(), self.y()
            tx, ty = target.x(), target.y()
            dx, dy = tx - cx, ty - cy
            dist = (dx * dx + dy * dy) ** 0.5
            if dist < 4.0:
                self.move(tx, ty)
                if self._snap_target is not None:
                    self._roam_target = None
                    self.engine.set_state(PetState.IDLE)
                else:
                    self._roam_target = None
                    self.engine.set_state(PetState.IDLE)
            else:
                step = min(self._speed * dt, dist)
                self.move(int(cx + dx / dist * step),
                          int(cy + dy / dist * step))

    # ── Status decay ───────────────────────────────────────
    def _decay_status(self):
        self.mood = max(0, self.mood - 3)
        self.hunger = min(100, self.hunger + 2)
        self.thirst = min(100, self.thirst + 2)
        tip = (f"{self.engine.pet_name}\n"
               f"心情: {self.mood}  饱腹: {100 - self.hunger}  饮水: {100 - self.thirst}")
        if self._snap_target is not None:
            remaining = max(0, int(self._snap_stay_until - time.time()))
            m = remaining // 60
            s = remaining % 60
            tip += f"\n[吸附中] 剩余 {m}分{s}秒"
        self.setToolTip(tip)

    # ── Tray commands ──────────────────────────────────────
    def _poll_commands(self):
        try:
            while True:
                cmd = self.cmd_queue.get_nowait()
                self._handle_command(cmd)
        except queue.Empty:
            pass

    def _handle_command(self, cmd):
        if cmd == CMD_TOGGLE_TRANSPARENT:
            if self.win_mgr:
                if self.win_mgr.transparent:
                    self.win_mgr.disable_transparent()
                else:
                    self.win_mgr.enable_transparent()
                self.config["transparent_mode"] = self.win_mgr.transparent
                self._sync_tray()
                save_config(self.config)

        elif cmd == CMD_RENAME:
            name, ok = QInputDialog.getText(
                self, "改名", "给宠物取个新名字：",
                text=self.engine.pet_name)
            if ok and name.strip():
                self.engine.rename(name.strip())
                self.config["pet_name"] = name.strip()
                self._show_name_temp()
                self._sync_tray()
                save_config(self.config)

        elif isinstance(cmd, tuple) and cmd[0] == CMD_SWITCH_SKIN:
            self.engine.switch_skin(cmd[1])
            self.config["skin_name"] = cmd[1]
            self._sync_tray()
            save_config(self.config)

        elif cmd == CMD_TOGGLE_AUTOSTART:
            current = get_auto_start()
            ok = set_auto_start(not current)
            if ok:
                self.config["auto_start"] = not current
                self._sync_tray()
                save_config(self.config)

        elif cmd == CMD_SHOW_HIDE:
            if self.isVisible():
                self.hide()
            else:
                self.show()
                self._show_name_temp()
                if self.win_mgr:
                    self.win_mgr.set_topmost()

        elif cmd == CMD_EXIT:
            self._quit()

    def _sync_tray(self):
        if self.tray:
            self.tray.refresh_labels(
                transparent=self.win_mgr.transparent if self.win_mgr else True,
                auto_start=get_auto_start())

    # ── Paint ──────────────────────────────────────────────
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Name label
        show_name = self._name_visible or not self.config.get("name_auto_hide", True)
        self.engine.render_name(painter, PET_W, show_name)

        # Pet body below name zone
        painter.save()
        painter.translate(0, NAME_ZONE_H)
        self.engine.render_pet(painter, PET_W, PET_W)
        painter.restore()

        # Status bars
        painter.save()
        painter.translate(0, NAME_ZONE_H)
        self._draw_status_bars(painter)
        painter.restore()

        # Snap indicator
        if self._snap_target is not None:
            self._draw_snap_indicator(painter)

    def _draw_snap_indicator(self, painter: QPainter):
        remaining = max(0, int(self._snap_stay_until - time.time()))
        m = remaining // 60
        s = remaining % 60
        text = f"吸附 {m}:{s:02d}"
        font = QFont("Microsoft YaHei", 8)
        painter.setFont(font)
        fm = painter.fontMetrics()
        tw = fm.horizontalAdvance(text) + 8
        th = fm.height() + 4
        tx = (PET_W - tw) // 2
        ty = NAME_ZONE_H + PET_W - th - 6
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(0, 0, 0, 130))
        painter.drawRoundedRect(QRect(tx, ty, tw, th), 4, 4)
        painter.setPen(QPen(QColor(255, 255, 200)))
        painter.drawText(QRect(tx, ty, tw, th), Qt.AlignCenter, text)

    def _draw_status_bars(self, painter: QPainter):
        bar_x = PET_W - 10
        bar_w = 6
        bar_h_max = 56
        bar_y = 14

        def _bar(value, color, y_off):
            h = int(bar_h_max * value / 100)
            y = bar_y + y_off + (bar_h_max - h)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(0, 0, 0, 100))
            painter.drawRoundedRect(bar_x - 1, bar_y + y_off - 1,
                                    bar_w + 2, bar_h_max + 2, 2, 2)
            painter.setBrush(color)
            painter.drawRoundedRect(bar_x, y, bar_w, h, 2, 2)

        _bar(self.mood, QColor(100, 220, 100), 0)
        _bar(100 - self.hunger, QColor(255, 180, 60), bar_h_max + 4)
        _bar(100 - self.thirst, QColor(80, 180, 255), (bar_h_max + 4) * 2)

    # ── Mouse events ───────────────────────────────────────
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._show_name_temp()
            if self.win_mgr and not self.win_mgr.transparent:
                self._dragging = True
                self._drag_offset = event.globalPosition().toPoint() - self.pos()
                self.engine.set_state(PetState.CLICK, 1.5)
                self._roam_target = None
                self._snap_target = None
                self._snap_timer.stop()
                self.mood = min(100, self.mood + 5)
            else:
                self.engine.set_state(PetState.CLICK, 1.0)
                self.mood = min(100, self.mood + 3)
        elif event.button() == Qt.RightButton:
            self._show_context_menu(event.globalPosition().toPoint())

    def mouseMoveEvent(self, event):
        if self._dragging:
            new_pos = event.globalPosition().toPoint() - self._drag_offset
            self.move(new_pos)
            self._roam_target = None
            self._snap_target = None

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.LeftButton or not self._dragging:
            return
        self._dragging = False
        self.config["window_x"] = self.x()
        self.config["window_y"] = self.y()

        # Check if dragged to screen edge → snap
        snap_dist = self.config.get("edge_snap_distance", 40)
        screen = QApplication.primaryScreen().availableGeometry()
        cx, cy = self.x(), self.y()
        near_left = cx <= screen.left() + snap_dist
        near_right = cx + PET_W >= screen.right() - snap_dist
        near_top = cy <= screen.top() + snap_dist
        near_bottom = cy + PET_H >= screen.bottom() - snap_dist

        if near_left or near_right or near_top or near_bottom:
            self._do_snap()
        else:
            save_config(self.config)
            self._schedule_next_snap()

    # ── Right-click context menu ───────────────────────────
    def _show_context_menu(self, pos):
        menu = QMenu(self)
        menu.setFont(QFont("Microsoft YaHei", 9))

        tp_on = self.win_mgr and self.win_mgr.transparent
        tp_action = menu.addAction("关闭穿透模式" if tp_on else "开启穿透模式")

        menu.addSeparator()

        feed = menu.addAction(f"喂食  (饱腹: {100 - self.hunger})")
        drink = menu.addAction(f"喝水  (饮水: {100 - self.thirst})")
        play = menu.addAction(f"玩耍  (心情: {self.mood})")

        menu.addSeparator()

        rename_action = menu.addAction("改名")

        skin_menu = menu.addMenu("切换皮肤")
        current_skin = self.engine.skin_name
        for sk in ("cat", "ghost", "pig", "default"):
            label = f"{sk}"
            if sk == current_skin:
                label += " ✓"
            skin_menu.addAction(label)

        menu.addSeparator()

        # Snap duration submenu
        snap_menu = menu.addMenu("吸附时间")
        current_dur = self.config.get("snap_duration_minutes", 15)
        for opt in SNAP_DURATION_OPTIONS:
            label = _fmt_minutes(opt)
            if opt == current_dur:
                label += " ✓"
            snap_menu.addAction(label)

        name_hide = self.config.get("name_auto_hide", True)
        name_toggle = menu.addAction("名字显隐: 自动隐藏" if name_hide else "名字显隐: 始终显示")

        menu.addSeparator()

        hide_action = menu.addAction("隐藏")
        exit_action = menu.addAction("退出")

        action = menu.exec(pos)
        if action is None:
            return

        if action == tp_action:
            self._handle_command(CMD_TOGGLE_TRANSPARENT)
        elif action == feed:
            self.hunger = max(0, self.hunger - 35)
            self.mood = min(100, self.mood + 15)
            self.engine.set_state(PetState.SPECIAL, 1.5)
            self._show_name_temp()
        elif action == drink:
            self.thirst = max(0, self.thirst - 35)
            self.mood = min(100, self.mood + 15)
            self.engine.set_state(PetState.SPECIAL, 1.5)
            self._show_name_temp()
        elif action == play:
            self.mood = min(100, self.mood + 25)
            self.engine.set_state(PetState.SPECIAL, 2.0)
            self._show_name_temp()
        elif action == rename_action:
            self._handle_command(CMD_RENAME)
        elif action == name_toggle:
            new_state = not self.config.get("name_auto_hide", True)
            self.config["name_auto_hide"] = new_state
            if new_state:
                self._reset_name_timer()
            else:
                self._name_hide_timer.stop()
                self._name_visible = True
                self.update()
            save_config(self.config)
        elif action == hide_action:
            self._handle_command(CMD_SHOW_HIDE)
        elif action == exit_action:
            self._handle_command(CMD_EXIT)
        elif action and action.text().rstrip(" ✓") in ("cat", "ghost", "pig", "default"):
            skin = action.text().rstrip(" ✓")
            self._handle_command((CMD_SWITCH_SKIN, skin))
        else:
            # Check snap duration options
            for opt in SNAP_DURATION_OPTIONS:
                if action and action.text().rstrip(" ✓") == _fmt_minutes(opt):
                    self.set_snap_duration_minutes(opt)
                    return

    # ── Quit ───────────────────────────────────────────────
    def _quit(self):
        self.config["window_x"] = self.x()
        self.config["window_y"] = self.y()
        if self.win_mgr:
            self.config["transparent_mode"] = self.win_mgr.transparent
        save_config(self.config)
        if self.tray:
            self.tray.stop()
        QApplication.quit()

    def closeEvent(self, event):
        self._quit()
        event.accept()


def main():
    config = load_config()
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    cmd_queue = queue.Queue()
    pet = DesktopPet(config, cmd_queue)

    tray = TrayManager(
        cmd_queue,
        transparent=config.get("transparent_mode", True),
        auto_start=get_auto_start())
    pet.tray = tray
    tray.start()

    exit_code = app.exec()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()

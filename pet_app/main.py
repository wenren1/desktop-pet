"""
main.py -- Desktop Pet entry point.
Integrates QApplication + PetEngine + WindowManager + TrayManager.
MIT License.
"""
import sys
import random
import time
import math
import queue

from PySide6.QtWidgets import (QApplication, QWidget, QMenu,
                                QInputDialog)
from PySide6.QtCore import Qt, QTimer, QPoint, QRect
from PySide6.QtGui import QPainter, QFont, QColor, QPen, QBrush, QFontMetrics

from pet_engine import PetEngine, PetState
from window_manager import WindowManager
from tray_manager import (TrayManager,
                          CMD_TOGGLE_TRANSPARENT, CMD_RENAME,
                          CMD_SWITCH_SKIN, CMD_TOGGLE_AUTOSTART,
                          CMD_EXIT, CMD_SHOW_HIDE)
from config_manager import (load_config, save_config,
                            set_auto_start, get_auto_start)
from dialogue_data import DIALOGUES
from dialogue_bubble import show_dialogue, cleanup_dialogue

PET_W, PET_H = 128, 170
DIALOGUE_COOLDOWN = 3.0

# Hardcoded line pairs: {first_line: (followup_line, followup_trigger)}
DIALOGUE_PAIRS = {
    "我是男人，你是我的宝贝吗？(◕‿◕✿)": (
        "是的话，还不快给我点吃的喝的，我要哦西啦！！(๑´ڡ`๑)♡", "hungry"
    ),
}
NAME_ZONE_H = 24
SNAP_DURATION_OPTIONS = [15, 30, 45, 60, 75, 90, 105, 120, 135, 150, 165, 180]
SNAP_MAX_MINUTES = 180
CALLBACK_SIZE = 60


def _fmt_minutes(m: int) -> str:
    if m < 60:
        return f"{m}分钟"
    h = m // 60
    r = m % 60
    if r == 0:
        return f"{h}小时"
    return f"{h}小时{r}分钟"


def _closest_edge(x, y, w, h, screen):
    """Return (edge_name, target_x, target_y) for the nearest screen edge."""
    edges = {
        "left":   (screen.left(), y),
        "right":  (screen.right() - w, y),
        "top":    (x, screen.top()),
        "bottom": (x, screen.bottom() - h),
    }
    name = min(edges, key=lambda e:
        abs(x - edges[e][0]) + abs(y - edges[e][1]))
    return name, edges[name][0], edges[name][1]


class CallbackWidget(QWidget):
    """Semi-transparent indicator at screen edge to restore hidden pet."""

    def __init__(self, owner, x, y, pet_name):
        super().__init__()
        self._owner = owner
        self._pet_name = pet_name
        self._hovered = False
        self._pulse = 0.0
        self._wm = None
        self._init_x = x
        self._init_y = y

        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_Hover)
        self.setMouseTracking(True)
        self.setFixedSize(CALLBACK_SIZE, CALLBACK_SIZE)
        self.move(x, y)

        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._on_pulse)
        self._anim_timer.start(60)

        self.setToolTip(f"点击唤回 {pet_name}")

        self.show()

    def showEvent(self, event):
        super().showEvent(event)
        if self._wm is None:
            self._wm = WindowManager(int(self.winId()))
            self._wm.set_topmost()
            self._wm.disable_transparent()

    def _on_pulse(self):
        self._pulse += 0.08
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        alpha = int(140 + 80 * math.sin(self._pulse)) if self._hovered else int(60 + 40 * math.sin(self._pulse))
        alpha = max(40, min(255, alpha))
        body = QColor(255, 160, 180, alpha)
        border = QColor(255, 255, 255, min(255, alpha + 60))

        p.setBrush(body)
        p.setPen(QPen(border, 2))
        p.drawEllipse(4, 4, CALLBACK_SIZE - 8, CALLBACK_SIZE - 8)

        p.setPen(QPen(QColor(255, 255, 255, alpha), 2))
        mid = CALLBACK_SIZE // 2
        p.drawLine(mid, 8, mid, CALLBACK_SIZE - 12)
        p.drawLine(mid - 4, mid - 2, mid, 8)
        p.drawLine(mid + 4, mid - 2, mid, 8)
        p.end()

    def enterEvent(self, event):
        self._hovered = True
        self.update()

    def leaveEvent(self, event):
        self._hovered = False
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._owner.show_pet()

    def cleanup(self):
        self._anim_timer.stop()
        self.hide()
        self.deleteLater()


class ParticleEffect(QWidget):
    """Animated particles floating up from the pet — overlay above pet."""

    def __init__(self, parent, emoji: str, color: QColor, count: int = 5):
        super().__init__()
        self._parent = parent
        self._life = 0.0
        self._emoji = emoji

        pp = parent.pos()
        pw = parent.width()
        ph = parent.height()
        w, h = 100, 90
        px = pp.x() + pw // 2 - w // 2
        py = pp.y() - h + 10

        from PySide6.QtWidgets import QApplication
        screen = QApplication.primaryScreen().availableGeometry()
        if py < screen.top():
            py = pp.y() + ph // 2 - h // 2
        px = max(screen.left(), min(screen.right() - w, px))

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(w, h)
        self.move(px, py)

        self._particles = []
        for _ in range(count):
            self._particles.append({
                'x': random.uniform(15, w - 15),
                'y': random.uniform(h - 25, h - 5),
                'vx': random.uniform(-20, 20),
                'vy': random.uniform(-50, -25),
                'size': random.uniform(14, 22),
                'life': 0.0,
                'max_life': random.uniform(0.7, 1.2),
            })

        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._tick)
        self._anim_timer.start(30)
        self.show()

    def showEvent(self, event):
        super().showEvent(event)
        wm = WindowManager(int(self.winId()))
        wm.set_topmost()
        wm.disable_transparent()

    def _tick(self):
        self._life += 0.03
        all_dead = True
        for p in self._particles:
            p['x'] += p['vx'] * 0.03
            p['y'] += p['vy'] * 0.03
            p['vy'] += 2
            p['life'] += 0.03
            if p['life'] < p['max_life']:
                all_dead = False
        if all_dead or self._life > 1.5:
            self._anim_timer.stop()
            self.hide()
            self.deleteLater()
            return
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        for pt in self._particles:
            t = pt['life'] / pt['max_life'] if pt['max_life'] > 0 else 1
            if t >= 1:
                continue
            alpha = max(0.0, 1.0 - t)
            sz = int(pt['size'] * (1.0 + t * 0.3))
            p.setOpacity(alpha)
            p.setFont(QFont("Segoe UI Emoji", sz))
            p.setPen(Qt.white)
            p.drawText(QRectF(pt['x'] - sz, pt['y'] - sz, sz * 2, sz * 2),
                       Qt.AlignCenter, self._emoji)
        p.end()

    def cleanup(self):
        self._anim_timer.stop()
        self.hide()
        self.deleteLater()


class RecoveryPopup(QWidget):
    """Floating emoji + value above the pet — auto-sizes to content."""

    def __init__(self, parent, emoji: str, text: str):
        super().__init__()
        self._parent = parent
        self._opacity = 0.0
        self._life = 0.0
        self._emoji = emoji
        self._text = text
        self._wm = None

        # Measure text for auto-width
        fm = QFontMetrics(QFont("Microsoft YaHei", 9))
        tw = fm.horizontalAdvance(text) + 32  # 24 for emoji + padding
        w = max(60, min(160, tw))
        h = 30

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(w, h)

        # Position above pet head
        pp = parent.pos()
        pw = parent.width()
        px = pp.x() + pw // 2 - w // 2
        py = pp.y() - h - 6
        from PySide6.QtWidgets import QApplication
        screen = QApplication.primaryScreen().availableGeometry()
        if py < screen.top():
            py = pp.y() + parent.height() + 6
        px = max(screen.left() + 4, min(screen.right() - w - 4, px))
        self.move(px, py)

        self._fade_timer = QTimer(self)
        self._fade_timer.timeout.connect(self._tick)
        self._fade_timer.start(50)

        self.show()

    def showEvent(self, event):
        super().showEvent(event)
        if self._wm is None:
            self._wm = WindowManager(int(self.winId()))
            self._wm.set_topmost()
            self._wm.disable_transparent()

    def _tick(self):
        self._life += 0.05
        if self._life < 0.25:
            self._opacity = min(1.0, self._life / 0.25)
        elif self._life < 0.9:
            self._opacity = 1.0
        else:
            self._opacity = max(0.0, 1.0 - (self._life - 0.9) / 0.6)
        if self._life > 1.6:
            self._fade_timer.stop()
            self.hide()
            self.deleteLater()
            return
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(self._opacity)
        w, h = self.width(), self.height()

        # Background pill
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 160))
        p.drawRoundedRect(QRect(0, 0, w, h), 12, 12)

        # Emoji
        p.setFont(QFont("Segoe UI Emoji", 14))
        p.setPen(Qt.white)
        p.drawText(QRect(4, 0, 22, h), Qt.AlignCenter, self._emoji)

        # Text
        p.setFont(QFont("Microsoft YaHei", 9))
        p.setPen(QColor(255, 255, 255))
        p.drawText(QRect(26, 0, w - 30, h), Qt.AlignLeft | Qt.AlignVCenter, self._text)

        p.end()

    def cleanup(self):
        self._fade_timer.stop()
        self.hide()
        self.deleteLater()


class StatusPanel(QWidget):
    """Floating status panel — appears to the right of the pet."""

    def __init__(self, parent):
        super().__init__()
        self._parent = parent
        self._opacity = 0.0
        self._life = 0.0

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(128, 126)
        self._position()

        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._tick)
        self._anim_timer.start(40)

        self._wm = WindowManager(int(self.winId()))
        self._wm.set_topmost()
        self._wm.disable_transparent()

        self.show()

    def _position(self):
        pp = self._parent.pos()
        pw = self._parent.width()
        ph = self._parent.height()
        x = pp.x() + pw + 8
        y = pp.y() + (ph - self.height()) // 2
        from PySide6.QtWidgets import QApplication
        screen = QApplication.primaryScreen().availableGeometry()
        if x + self.width() > screen.right():
            x = pp.x() - self.width() - 8
        if y + self.height() > screen.bottom():
            y = screen.bottom() - self.height() - 4
        if y < screen.top():
            y = screen.top() + 4
        self.move(x, y)

    def refresh(self, name: str, satiety: int, hydration: int, mood: int, energy: int, bond: int):
        self._name = name
        self._satiety = satiety
        self._hydration = hydration
        self._mood = mood
        self._energy = energy
        self._bond = bond
        self.update()

    def _tick(self):
        self._life += 0.04
        if self._opacity < 1.0:
            self._opacity = min(1.0, self._opacity + 0.08)
        self._position()
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(self._opacity)

        w, h = self.width(), self.height()

        # Panel bg
        p.setPen(QPen(QColor(255, 255, 255, 30), 1))
        p.setBrush(QColor(16, 16, 22, 225))
        p.drawRoundedRect(QRect(0, 0, w, h), 10, 10)

        # Title
        title_font = QFont("Microsoft YaHei", 8)
        title_font.setBold(True)
        p.setFont(title_font)
        p.setPen(QColor(220, 220, 230))
        p.drawText(QRect(10, 6, w - 20, 16), Qt.AlignCenter, self._name)

        # Divider line
        p.setPen(QPen(QColor(255, 255, 255, 25), 1))
        p.drawLine(14, 24, w - 14, 24)

        items = [
            ("🍔", "饱腹", self._satiety, QColor(255, 150, 50)),
            ("💧", "饮水", self._hydration, QColor(50, 155, 235)),
            ("😊", "心情", self._mood, QColor(90, 200, 80)),
            ("⚡", "精力", self._energy, QColor(215, 170, 30)),
            ("💕", "亲密", self._bond, QColor(235, 95, 135)),
        ]

        bar_x = 52
        bar_w = w - bar_x - 14
        bar_h = 14
        gap = 5
        start_y = 30

        emoji_font = QFont("Segoe UI Emoji", 12)
        label_font = QFont("Microsoft YaHei", 8)
        pct_font = QFont("Microsoft YaHei", 7)

        for i, (emoji, label, val, base) in enumerate(items):
            y = start_y + i * (bar_h + gap)

            # Emoji
            p.setFont(emoji_font)
            p.setPen(Qt.white)
            p.drawText(QRect(8, y, 20, bar_h), Qt.AlignVCenter, emoji)

            # Label
            p.setFont(label_font)
            p.setPen(QColor(200, 200, 210))
            p.drawText(QRect(26, y, 24, bar_h), Qt.AlignVCenter, label)

            # Bar bg
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 15))
            p.drawRoundedRect(QRect(bar_x, y + 1, bar_w, bar_h - 2), 5, 5)

            # Bar color
            if val > 60:
                bar_color = base
            elif val > 30:
                t = (val - 30) / 30.0
                bar_color = QColor(
                    min(255, int(base.red() + (235 - base.red()) * (1 - t))),
                    min(255, int(base.green() * t + 190 * (1 - t))),
                    min(255, int(base.blue() * (1 - t))),
                )
            else:
                bar_color = QColor(235, 50, 40)

            # Bar fill
            fill_w = int(bar_w * val / 100)
            if fill_w > 0:
                p.setBrush(QBrush(bar_color))
                p.drawRoundedRect(QRect(bar_x, y + 1, fill_w, bar_h - 2), 5, 5)

            # Low value flash
            if val < 30:
                flash = int((time.time() * 3) % 2)
                if flash:
                    p.setBrush(QBrush(QColor(240, 50, 40)))
                    p.drawRoundedRect(QRect(bar_x, y + 1, fill_w, bar_h - 2), 5, 5)

            # Value text
            p.setFont(pct_font)
            p.setPen(QColor(255, 255, 255, 230))
            p.drawText(QRect(bar_x, y, bar_w, bar_h), Qt.AlignCenter, f"{val}%")

        p.end()

    def cleanup(self):
        self._anim_timer.stop()
        self.hide()
        self.deleteLater()


class DesktopPet(QWidget):
    def __init__(self, config: dict, cmd_queue: queue.Queue):
        super().__init__()
        self.config = config
        self.cmd_queue = cmd_queue
        self.tray = None
        self._callback = None
        self._dialogue = None
        self._status_panel = None
        self._last_interaction = time.time()
        self._last_dialogue = 0.0
        self._greeted = False
        self._recent_lines = []
        self._recent_max = 8
        self._multi_turn_queue = []
        self._multi_turn_timer = QTimer(self)
        self._multi_turn_timer.setSingleShot(True)
        self._multi_turn_timer.timeout.connect(self._next_multi_turn)
        self._status_alerted = {"hungry": False, "thirsty": False, "low_mood": False}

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

        self.mood = 80
        self.hunger = 20
        self.thirst = 20
        self.energy = 80
        self.bond = 10

        self._status_auto_timer = QTimer(self)
        self._status_auto_timer.setSingleShot(True)
        self._status_auto_timer.timeout.connect(self._hide_status_panel)

        self._popups = []
        self._passive_last = {}
        self._click_streak = 0
        self._last_click_time = 0.0
        self._petting_used_today = False
        self._consecutive_days = config.get("consecutive_days", 0)
        self._prev_bond_stage = self._bond_stage

        self._dragging = False
        self._drag_offset = QPoint()

        self._roam_target = None
        self._idle_time = 0.0
        self._roam_idle_threshold = 6.0
        self._speed = 60.0
        self._roam_start = None
        self._roam_elapsed = 0.0
        self._roam_total_time = 0.0

        self._name_visible = True
        self._name_hide_timer = QTimer(self)
        self._name_hide_timer.setSingleShot(True)
        self._name_hide_timer.timeout.connect(self._hide_name)
        if config.get("name_auto_hide", True):
            self._reset_name_timer()

        self._snap_target = None
        self._snap_stay_until = 0.0
        self._snap_duration = config.get("snap_duration_minutes", 15) * 60
        self._snap_timer = QTimer(self)
        self._snap_timer.timeout.connect(self._trigger_edge_snap)
        self._schedule_next_snap()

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
        self._show_status_panel()

    def leaveEvent(self, event):
        if self.config.get("name_auto_hide", True):
            self._reset_name_timer()
        self._status_auto_timer.start(800)

    def _hide_status_panel(self):
        if self._status_panel:
            self._status_panel.cleanup()
            self._status_panel = None

    def _show_status_panel(self):
        self._status_auto_timer.stop()
        if self._status_panel is None:
            self._status_panel = StatusPanel(self)
        self._status_panel.refresh(
            self.engine.pet_name,
            100 - self.hunger, 100 - self.thirst,
            self.mood, self.energy, self.bond
        )

    def _auto_show_low_stats(self):
        vals = [100 - self.hunger, 100 - self.thirst, self.mood, self.energy]
        if any(v < 30 for v in vals):
            self._show_status_panel()
            self._status_auto_timer.start(5000)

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
        _, tx, ty = _closest_edge(cx, cy, PET_W, PET_H, screen)
        self._snap_target = QPoint(tx, ty)
        self._roam_target = QPoint(tx, ty)
        self.engine.set_state(PetState.WALK)
        self.engine.walk_target_x = tx
        self.engine.walk_target_y = ty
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

    # ── Callback widget management ─────────────────────────
    def _show_callback(self):
        if self._callback is not None:
            return
        screen = QApplication.primaryScreen().availableGeometry()
        cx, cy = self.x(), self.y()
        edge, tx, ty = _closest_edge(cx, cy, CALLBACK_SIZE, CALLBACK_SIZE, screen)
        # Clamp along edge
        if edge in ("left", "right"):
            ty = max(screen.top(), min(screen.bottom() - CALLBACK_SIZE, cy))
        else:
            tx = max(screen.left(), min(screen.right() - CALLBACK_SIZE, cx))
        self._callback = CallbackWidget(self, tx, ty, self.engine.pet_name)

    def _hide_callback(self):
        if self._callback is not None:
            self._callback.cleanup()
            self._callback = None

    def show_pet(self):
        """Called by CallbackWidget click to restore pet."""
        self._hide_callback()
        self.show()
        self._show_name_temp()
        if self.win_mgr:
            self.win_mgr.set_topmost()
        self._sync_tray()
        self._say("callback")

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

        self._dialogue_check()
        self._update_roam(self._dt)
        self.update()

    # ── Auto-roam ──────────────────────────────────────────
    @staticmethod
    def _ease_in_out_quad(t: float) -> float:
        return t * t * (3 - 2 * t)

    # ── Behavior modifiers ──────────────────────────────────
    @property
    def _effective_speed(self):
        """Base speed adjusted by stats."""
        s = 60.0
        if 100 - self.hunger < 25:
            s *= 0.6
        if 100 - self.hunger < 10:
            s *= 0.5
        if self.energy < 25:
            s *= 0.7
        if self.mood > 80 and 100 - self.hunger > 50:
            s *= 1.3
        return s

    @property
    def _bond_stage(self) -> str:
        if self.bond >= 100:
            return "灵魂伴侣"
        elif self.bond >= 75:
            return "挚爱"
        elif self.bond >= 50:
            return "密友"
        elif self.bond >= 25:
            return "朋友"
        return "初识"

    def _update_roam(self, dt):
        if self.engine.state not in (PetState.IDLE, PetState.WALK):
            self._idle_time = 0.0
            self._roam_target = None
            self._roam_start = None
            return

        if self._dragging:
            self._roam_target = None
            self._roam_start = None
            return

        # Don't roam when starving
        if 100 - self.hunger < 10:
            return

        speed = self._effective_speed
        target = self._snap_target or self._roam_target

        if target is None:
            self._idle_time += dt
            if self._idle_time > self._roam_idle_threshold:
                screen = QApplication.primaryScreen().availableGeometry()
                m = 50
                tx = random.randint(m, screen.width() - PET_W - m)
                ty = random.randint(m, screen.height() - PET_H - m)
                self._roam_target = QPoint(tx, ty)
                self._roam_start = QPoint(self.x(), self.y())
                dx = tx - self._roam_start.x()
                dy = ty - self._roam_start.y()
                self._roam_elapsed = 0.0
                self._roam_total_time = max(0.5, (dx * dx + dy * dy) ** 0.5 / speed)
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
                self._roam_start = None
                if self._snap_target is not None:
                    self._roam_target = None
                    self.engine.set_state(PetState.IDLE)
                else:
                    self._roam_target = None
                    self.engine.set_state(PetState.IDLE)
            else:
                # Eased movement
                if self._roam_start is None:
                    self._roam_start = QPoint(cx, cy)
                    self._roam_elapsed = 0.0
                    self._roam_total_time = max(0.3, dist / speed)

                self._roam_elapsed += dt
                raw_t = min(1.0, self._roam_elapsed / self._roam_total_time)
                t = self._ease_in_out_quad(raw_t)

                start = self._roam_start
                nx = int(start.x() + (tx - start.x()) * t)
                ny = int(start.y() + (ty - start.y()) * t)
                self.move(nx, ny)

    # ── Status decay ───────────────────────────────────────
    def _decay_status(self):
        r = 1.0
        in_snap = self._snap_target is not None
        hidden = not self.isVisible()

        if in_snap:
            r = 0.5
            self.mood = min(100, self.mood + 1)
            self.energy = min(100, self.energy + 1)
            self._notify_passive("😊", "心情 +1", "mood")
            self._notify_passive("⚡", "精力 +1", "energy")
        elif hidden:
            self.energy = min(100, self.energy + 3)
            self._notify_passive("⚡", "精力 +3", "energy")
            r = 0.8

        self.mood = max(0, self.mood - round(1 * r)) if not in_snap else self.mood
        self.hunger = min(100, self.hunger + round(1 * r))
        self.thirst = min(100, self.thirst + round(1 * r))
        if not in_snap and not hidden:
            self.energy = max(0, self.energy - round(1 * r))

        # Nap when energy hits 0
        if self.energy == 0 and not getattr(self, '_napping', False):
            self._napping = True
            self.engine.set_state(PetState.IDLE)
            QTimer.singleShot(30000, self._wake_from_nap)

        tip = (f"{self.engine.pet_name}\n"
               f"🍔饱腹:{100-self.hunger}% 💧饮水:{100-self.thirst}%\n"
               f"😊心情:{self.mood} ⚡精力:{self.energy} 💕亲密:{self.bond} ({self._bond_stage})")
        if in_snap:
            remaining = max(0, int(self._snap_stay_until - time.time()))
            tip += f"\n[吸附中] 剩余 {remaining // 60}分{remaining % 60}秒"
        self.setToolTip(tip)
        self._auto_show_low_stats()

    def _wake_from_nap(self):
        self._napping = False
        self.energy = min(100, self.energy + 20)
        self.mood = min(100, self.mood + 5)
        self._notify_recovery("⚡", "精力 +20", 0)
        self._notify_recovery("😊", "心情 +5", 1800)
        self._say("greeting")

    def _notify_passive(self, emoji: str, text: str, key: str):
        """Throttled passive recovery notification — max once per 90s per stat."""
        now = time.time()
        if now - self._passive_last.get(key, 0) > 90:
            self._passive_last[key] = now
            self._notify_recovery(emoji, text, 0)

    def _notify_recovery(self, emoji: str, text: str, delay_ms: int = 0):
        """Show a floating recovery notification above the pet after a delay."""
        QTimer.singleShot(delay_ms, lambda: self._do_show_recovery(emoji, text))

    def _do_show_recovery(self, emoji: str, text: str):
        # Clean up dead popups safely
        alive = []
        for p in self._popups:
            try:
                if p.isVisible():
                    alive.append(p)
            except RuntimeError:
                pass
        self._popups = alive
        popup = RecoveryPopup(self, emoji, text)
        self._popups.append(popup)

        # Reset daily petting flag
        today = time.strftime("%Y-%m-%d")
        if getattr(self, '_petting_date', '') != today:
            self._petting_date = today
            self._petting_used_today = False

    # ── Dialogue system ────────────────────────────────────
    def _say(self, trigger: str, multi_turn: bool = True):
        """Show a random dialogue line for the current skin + trigger.
        Uses memory to avoid repeating recent lines.
        Supports multi-turn: some triggers queue a 2nd/3rd line."""
        now = time.time()
        if now - self._last_dialogue < DIALOGUE_COOLDOWN:
            return
        skin = self.engine.skin_name
        skin_key = skin if skin in DIALOGUES else "default"
        entries = [e for e in DIALOGUES.get(skin_key, []) if e["trigger"] == trigger]
        if not entries:
            entries = [e for e in DIALOGUES.get("default", []) if e["trigger"] == trigger]
        if not entries:
            return
        available = [l for l in entries[0]["lines"] if l not in self._recent_lines]
        if not available:
            available = entries[0]["lines"]
        text = random.choice(available)
        self._recent_lines.append(text)
        if len(self._recent_lines) > self._recent_max:
            self._recent_lines.pop(0)
        self._last_dialogue = now
        if self._dialogue is not None:
            cleanup_dialogue(self._dialogue)
            self._dialogue = None
        self._dialogue = show_dialogue(self, self.engine.pet_name, text, skin_key, trigger)
        self._last_interaction = now

        # Multi-turn: paired lines or random follow-ups
        if multi_turn:
            follow_text = None
            follow_trigger = trigger

            # Check hardcoded pairs first
            if text in DIALOGUE_PAIRS:
                follow_text, follow_trigger = DIALOGUE_PAIRS[text]

            # Random follow-up for emotional triggers
            elif trigger in ("late_night", "idle_low_mood", "callback", "morning",
                             "low_mood_specific", "greeting"):
                follow_text = self._pick_followup(skin_key, trigger, text)
                follow_trigger = trigger

            if follow_text:
                self._multi_turn_queue = [(follow_trigger, follow_text, False)]
                self._multi_turn_timer.start(2000)

    def _next_multi_turn(self):
        if self._multi_turn_queue:
            trigger, text, _ = self._multi_turn_queue.pop(0)
            if self._dialogue is not None:
                cleanup_dialogue(self._dialogue)
                self._dialogue = None
            self._dialogue = show_dialogue(self, self.engine.pet_name, text,
                                           self.engine.skin_name, trigger)
            self._last_interaction = time.time()

    def _pick_followup(self, skin_key: str, trigger: str, used_line: str):
        entries = [e for e in DIALOGUES.get(skin_key, []) if e["trigger"] == trigger]
        if not entries:
            return None
        candidates = [l for l in entries[0]["lines"] if l != used_line and l not in self._recent_lines]
        if not candidates:
            candidates = [l for l in entries[0]["lines"] if l != used_line]
        return random.choice(candidates) if candidates else None

    def _dialogue_check(self):
        """Periodic check for time-based and status-based dialogue triggers."""
        now = time.time()
        hour = time.localtime().tm_hour
        elapsed = now - self._last_interaction

        # Greeting on first launch + daily bonus
        if not self._greeted and elapsed > 2.0:
            self._greeted = True
            today = time.strftime("%Y-%m-%d")
            last = self.config.get("last_online_date", "")
            if today != last:
                # Consecutive days: +1 if yesterday, else reset to 1
                yesterday = time.strftime("%Y-%m-%d", time.localtime(time.time() - 86400))
                if last == yesterday:
                    self._consecutive_days += 1
                else:
                    self._consecutive_days = 1
                self.config["consecutive_days"] = self._consecutive_days

                base_bond = 5
                extra = ""
                if self._consecutive_days == 3:
                    base_bond += 5
                    extra = " (连续3天!)"
                elif self._consecutive_days >= 7 and self._consecutive_days % 7 == 0:
                    base_bond += 8
                    extra = f" (连续{self._consecutive_days}天!🎉)"

                self.mood = min(100, self.mood + 10)
                self.bond = min(100, self.bond + base_bond)
                self.energy = min(100, self.energy + 10)
                self._notify_recovery("😊", "心情 +10", 0)
                self._notify_recovery("⚡", "精力 +10", 1800)
                self._notify_recovery("💕", f"亲密 +{base_bond}{extra}", 3600)
                self.config["last_online_date"] = today
                save_config(self.config)
            self._say("greeting")
            return

        # Time-of-day triggers (fire once per window)
        if 6 <= hour <= 9:
            if random.random() < 0.0002:
                self._say("morning")
        elif 11 <= hour <= 13:
            if random.random() < 0.0002:
                self._say("noon")
        elif 18 <= hour <= 20:
            if random.random() < 0.0002:
                self._say("evening")

        # Late night check
        if hour >= 23 or hour <= 5:
            if random.random() < 0.0003:
                self._say("late_night")

        # Remind rest after 30 min no interaction
        if elapsed > 1800 and random.random() < 0.0006 * mood_mult:
            self._say("remind_rest")

        # Long idle after 10 min
        if elapsed > 600 and random.random() < 0.0004 * mood_mult:
            self._say("long_idle")

        # Dialogue probability boost when low mood
        mood_mult = 3.0 if self.mood < 30 else 1.0

        # Low mood
        if self.mood < 40 and random.random() < 0.0005 * mood_mult:
            self._say("idle_low_mood")

        # Status-based triggers (fire once per threshold crossing, reset after feeding)
        if self.hunger > 70 and not self._status_alerted["hungry"]:
            self._status_alerted["hungry"] = True
            self._say("hungry")
        elif self.hunger <= 30:
            self._status_alerted["hungry"] = False

        if self.thirst > 70 and not self._status_alerted["thirsty"]:
            self._status_alerted["thirsty"] = True
            self._say("thirsty")
        elif self.thirst <= 30:
            self._status_alerted["thirsty"] = False

        if self.mood < 20 and not self._status_alerted["low_mood"]:
            self._status_alerted["low_mood"] = True
            self._say("low_mood_specific")
        elif self.mood >= 40:
            self._status_alerted["low_mood"] = False

        # Bond stage milestone
        current_stage = self._bond_stage
        if current_stage != self._prev_bond_stage:
            self._prev_bond_stage = current_stage
            self._say("bond_stage", multi_turn=False)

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
                self._show_callback()
            else:
                self._hide_callback()
                self.show()
                self._show_name_temp()
                if self.win_mgr:
                    self.win_mgr.set_topmost()
            self._sync_tray()

        elif cmd == CMD_EXIT:
            self._quit()

    def _sync_tray(self):
        if self.tray:
            self.tray.refresh_labels(
                transparent=self.win_mgr.transparent if self.win_mgr else True,
                auto_start=get_auto_start(),
                visible=self.isVisible())

    # ── Paint ──────────────────────────────────────────────
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        show_name = self._name_visible or not self.config.get("name_auto_hide", True)
        self.engine.render_name(painter, PET_W, show_name)

        painter.save()
        painter.translate(0, NAME_ZONE_H)
        self.engine.render_pet(painter, PET_W, PET_W)
        painter.restore()

        if self._snap_target is not None:
            self._draw_snap_indicator(painter)

    def _draw_snap_indicator(self, painter: QPainter):
        remaining = max(0, int(self._snap_stay_until - time.time()))
        text = f"吸附 {remaining // 60}:{remaining % 60:02d}"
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
            # Click streak: 3 clicks within 30s = 摸摸头 bonus
            now = time.time()
            if now - self._last_click_time < 30:
                self._click_streak += 1
            else:
                self._click_streak = 1
            self._last_click_time = now
            if self._click_streak >= 3 and not self._petting_used_today:
                self.bond = min(100, self.bond + 3)
                self.mood = min(100, self.mood + 8)
                self._notify_recovery("💕", "摸摸头 +3", 0)
                self._petting_used_today = True
                self._click_streak = 0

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
            self._say("click")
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
        for sk in ("cat", "dog", "sunflower", "ghost", "pig", "default"):
            label = f"{sk}"
            if sk == current_skin:
                label += " ✓"
            skin_menu.addAction(label)

        menu.addSeparator()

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
            self.bond = min(100, self.bond + 3)
            self._notify_recovery("🍔", "饱腹 +35%", 0)
            self._notify_recovery("😊", "心情 +15", 1800)
            self._notify_recovery("💕", "亲密 +3", 3600)
            self.engine.set_state(PetState.SPECIAL, 1.5)
            self._show_name_temp()
            self._say("feeding")
        elif action == drink:
            self.thirst = max(0, self.thirst - 35)
            self.mood = min(100, self.mood + 15)
            self.bond = min(100, self.bond + 2)
            ParticleEffect(self, "💧", QColor(50, 155, 235), count=5)
            self._notify_recovery("💧", "饮水 +35%", 0)
            self._notify_recovery("😊", "心情 +15", 1800)
            self._notify_recovery("💕", "亲密 +2", 3600)
            self.engine.set_state(PetState.SPECIAL, 1.5)
            self._show_name_temp()
            self._say("feeding")
        elif action == play:
            self.mood = min(100, self.mood + 25)
            self.energy = max(0, self.energy - 15)
            self.bond = min(100, self.bond + 5)
            self._notify_recovery("😊", "心情 +25", 0)
            self._notify_recovery("💕", "亲密 +5", 1800)
            self.engine.set_state(PetState.SPECIAL, 2.0)
            self._show_name_temp()
            self._say("feeding")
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
            QTimer.singleShot(100, lambda: self._handle_command(CMD_SHOW_HIDE))
        elif action == exit_action:
            self._handle_command(CMD_EXIT)
        elif action and action.text().rstrip(" ✓") in ("cat", "dog", "sunflower", "ghost", "pig", "default"):
            skin = action.text().rstrip(" ✓")
            self._handle_command((CMD_SWITCH_SKIN, skin))
        else:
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
        self._hide_callback()
        if self._dialogue is not None:
            cleanup_dialogue(self._dialogue)
        if self._status_panel is not None:
            self._status_panel.cleanup()
            self._status_panel = None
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

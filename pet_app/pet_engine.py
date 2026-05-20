"""
pet_engine.py -- Animation state machine, sprite rendering, fallback drawing.
MIT License. Uses PySide6 QPainter for all rendering.

Graceful degradation: if skins/<name>/*.png is missing or corrupt, draw
geometric fallback using QPainter primitives.
"""
import os
import math
import time
import random

from PySide6.QtGui import QImage, QPainter, QColor, QPen, QBrush, QFont
from PySide6.QtCore import Qt, QPoint, QRect

from config_manager import load_config

SKINS_DIR = os.path.join(os.path.dirname(__file__), "skins")
FRAME_W, FRAME_H = 128, 128

# State → sprite sheet filename
STATE_SHEET = {"idle": "idle.png", "walk": "walk.png",
               "click": "click.png", "special": "special.png"}

# Frame counts per state (standard layout)
FRAME_COUNTS = {"idle": 8, "walk": 6, "click": 4, "special": 4}

# Animation speed: frame_interval multiplier per state (>1 = slower)
ANIM_SPEED = {"idle": 3.0, "walk": 2.0, "click": 1.5, "special": 1.5}


class PetState:
    IDLE = "idle"
    WALK = "walk"
    CLICK = "click"
    SPECIAL = "special"


class PetEngine:
    def __init__(self):
        self.config = load_config()
        self.skin_name = self.config.get("skin_name", "pig")
        self.pet_name = self.config.get("pet_name", "小宠物")
        self.fps = self.config.get("fps", 30)

        self.state = PetState.IDLE
        self.frame = 0
        self.frame_timer = 0.0
        self.frame_interval = 1.0 / self.fps
        self._anim_position = 0.0
        self._frame_blend = 0.0

        # Walk target
        self.walk_target_x = 0
        self.walk_target_y = 0

        # Click / special effect timers
        self.state_timer = 0.0
        self.state_duration = 0.0

        # Breathing oscillation
        self._breath_timer = 0.0

        # Random blink
        self._blink = False
        self._blink_timer = 0.0
        self._blink_interval = random.uniform(3.0, 8.0)
        self._blink_duration = 0.12

        # State transition cross-fade
        self._prev_state = None
        self._transition_timer = 0.0
        self._transition_duration = 0.2
        self._transition_alpha = 0.0

        # Sprite cache: {skin_name: {state: QImage}}
        self._sheet_cache = {}
        self._sprites_loaded = False
        self._fallback = False

        self._load_sprites()

    # ── Sprite loading ────────────────────────────────────
    def _load_sprites(self):
        """Load sprite sheets for current skin. On failure, enable fallback."""
        skin_path = os.path.join(SKINS_DIR, self.skin_name)
        if not os.path.isdir(skin_path):
            self._fallback = True
            return

        sheets = {}
        for state, filename in STATE_SHEET.items():
            filepath = os.path.join(skin_path, filename)
            try:
                img = QImage(filepath)
                if img.isNull():
                    raise ValueError(f"Corrupt image: {filepath}")
                sheets[state] = img
            except Exception:
                self._fallback = True
                return

        self._sheet_cache[self.skin_name] = sheets
        self._sprites_loaded = True
        self._fallback = False

    def switch_skin(self, name: str):
        """Switch to another skin folder. Triggers reload."""
        self.skin_name = name
        self._sprites_loaded = False
        self._fallback = False
        if name in self._sheet_cache:
            self._sprites_loaded = True
        else:
            self._load_sprites()

    def rename(self, new_name: str):
        self.pet_name = new_name

    # ── State transitions ─────────────────────────────────
    def set_state(self, state: str, duration: float = 0.0):
        if self.state == state:
            return
        self._prev_state = self.state
        self.state = state
        self.frame = 0
        self.frame_timer = 0.0
        self._anim_position = 0.0
        self._frame_blend = 0.0
        self.state_duration = duration
        self.state_timer = time.time() if duration > 0 else 0.0
        self._transition_timer = 0.0

    # ── Animation update ──────────────────────────────────
    def _ease_in_out_quad(self, t: float) -> float:
        return t * t * (3 - 2 * t) if t < 1.0 else 1.0

    @property
    def breathing_scale(self) -> float:
        """Sinusoidal scale oscillation for idle breathing effect."""
        if self.state != PetState.IDLE:
            return 1.0
        return 0.99 + 0.03 * math.sin(self._breath_timer * 2.5)

    @property
    def blink_visible(self) -> bool:
        """Whether eyes should appear closed this frame."""
        return self._blink and self.state == PetState.IDLE

    @property
    def transition_alpha(self) -> float:
        """Cross-fade alpha: 0=current state, 1=previous state (fading out)."""
        if self._prev_state is None:
            return 0.0
        return max(0.0, 1.0 - self._transition_timer / self._transition_duration)

    def update_animation(self, dt: float):
        """Advance animation by dt seconds. Handles frames, breathing, blink, transition."""
        self.frame_timer += dt
        self._breath_timer += dt
        self._transition_timer += dt

        # Blink logic
        if self.state == PetState.IDLE:
            self._blink_timer += dt
            if self._blink and self._blink_timer >= self._blink_duration:
                self._blink = False
                self._blink_timer = 0.0
                self._blink_interval = random.uniform(2.5, 7.0)
            elif not self._blink and self._blink_timer >= self._blink_interval:
                self._blink = True
                self._blink_timer = 0.0
        else:
            self._blink = False
            self._blink_timer = 0.0

        state_interval = self.frame_interval * ANIM_SPEED.get(self.state, 1.5)
        max_frames = FRAME_COUNTS.get(self.state, 4)
        self._anim_position += dt / state_interval
        self.frame = int(self._anim_position) % max_frames
        self._frame_blend = self._anim_position - int(self._anim_position)

        # Auto-return to idle after timed states
        if self.state_duration > 0 and self.state != PetState.IDLE:
            if time.time() - self.state_timer > self.state_duration:
                self.set_state(PetState.IDLE)

    # ── Render ────────────────────────────────────────────
    def render_pet(self, painter: QPainter, width: int, height: int):
        """Draw current pet frame with breathing + transition effects."""
        painter.setRenderHint(QPainter.Antialiasing)

        scale = self.breathing_scale
        bw = int(width * scale)
        bh = int(height * scale)
        bx = (width - bw) // 2
        by = (height - bh) // 2

        alpha = self.transition_alpha

        # Cross-fade: draw previous state fading out
        if alpha > 0.01 and self._prev_state is not None:
            painter.save()
            painter.setOpacity(alpha)
            painter.translate(bx, by)
            self._draw_sprite_state(painter, bw, bh, self._prev_state)
            painter.restore()

        # Draw current state
        painter.save()
        if alpha > 0.01 and self._prev_state is not None:
            painter.setOpacity(1.0 - alpha * 0.3)
        painter.translate(bx, by)
        if self._fallback or not self._sprites_loaded:
            self._draw_fallback(painter, bw, bh)
        else:
            self._draw_sprite(painter, bw, bh)
        painter.restore()

        # Blink overlay (closed eyes line drawn on top)
        if self.blink_visible and not self._fallback and self._sprites_loaded:
            painter.save()
            painter.translate(bx, by)
            painter.setPen(QPen(QColor(40, 40, 40, 180), 2.5))
            painter.setBrush(Qt.NoBrush)
            mx = bw // 2
            painter.drawLine(mx - 10, height // 2 - 25, mx - 3, height // 2 - 25)
            painter.drawLine(mx + 3, height // 2 - 25, mx + 10, height // 2 - 25)
            painter.restore()

    def _draw_sprite_state(self, painter: QPainter, w: int, h: int, state: str):
        """Draw a specific state's current frame (for transition cross-fade)."""
        sheets = self._sheet_cache.get(self.skin_name, {})
        sheet = sheets.get(state)
        if sheet is None:
            return
        total_frames = FRAME_COUNTS.get(state, 1)
        src_w = sheet.width() // total_frames
        src_h = sheet.height()
        src_x = (self.frame % total_frames) * src_w
        target = QRect(0, 0, w, h)
        source = QRect(src_x, 0, src_w, src_h)
        painter.drawImage(target, sheet, source)

    def render_name(self, painter: QPainter, width: int, visible: bool = True):
        """Draw pet name label above the pet area."""
        if not self.pet_name or not visible:
            return
        painter.save()
        font = QFont("Microsoft YaHei", 10)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QPen(QColor(255, 255, 255, 220), 1))
        painter.setBrush(QBrush(QColor(0, 0, 0, 140)))
        fm = painter.fontMetrics()
        text_w = fm.horizontalAdvance(self.pet_name) + 12
        text_h = fm.height() + 4
        tx = (width - text_w) // 2
        ty = 2
        painter.drawRoundedRect(tx, ty, text_w, text_h, 6, 6)
        painter.setPen(QPen(Qt.white))
        painter.drawText(tx, ty, text_w, text_h, Qt.AlignCenter, self.pet_name)
        painter.restore()

    def render(self, painter: QPainter, width: int, height: int):
        """Legacy: draw pet + name together."""
        self.render_pet(painter, width, height)
        self.render_name(painter, width, True)

    def _draw_sprite(self, painter: QPainter, w: int, h: int):
        sheets = self._sheet_cache.get(self.skin_name, {})
        sheet = sheets.get(self.state)
        if sheet is None:
            self._draw_fallback(painter, w, h)
            return

        max_frames = FRAME_COUNTS.get(self.state, 1)
        src_w = sheet.width() // max_frames
        src_h = sheet.height()
        target = QRect(0, 0, w, h)

        # Current frame
        src_x = self.frame * src_w
        source = QRect(src_x, 0, src_w, src_h)
        painter.drawImage(target, sheet, source)

        # Blend to next frame for smooth interpolation
        if self._frame_blend > 0.01:
            next_frame = (self.frame + 1) % max_frames
            nsrc_x = next_frame * src_w
            nsource = QRect(nsrc_x, 0, src_w, src_h)
            painter.save()
            painter.setOpacity(self._frame_blend)
            painter.drawImage(target, sheet, nsource)
            painter.restore()

    # ── Fallback geometric drawing ────────────────────────
    def _draw_fallback(self, painter: QPainter, w: int, h: int):
        """Minimal geometric pet drawn entirely with QPainter. Never crashes."""
        cx, cy = w // 2, h // 2
        scale = min(w, h) / 128.0

        colors = {
            "cat": QColor(255, 160, 60),
            "ghost": QColor(245, 245, 255),
            "pig": QColor(255, 160, 180),
            "default": QColor(255, 200, 150),
        }
        body = colors.get(self.skin_name, QColor(255, 200, 150))

        # Head
        painter.setBrush(QBrush(body.lighter(130)))
        painter.setPen(QPen(body.darker(120), max(1, int(2 * scale))))
        head_r = int(22 * scale)
        painter.drawEllipse(QPoint(cx, cy - int(28 * scale)), head_r, head_r)

        # Eyes
        painter.setBrush(QBrush(Qt.black))
        painter.setPen(Qt.NoPen)
        er = max(2, int(3 * scale))
        painter.drawEllipse(QPoint(cx - int(7 * scale), cy - int(32 * scale)), er, er)
        painter.drawEllipse(QPoint(cx + int(7 * scale), cy - int(32 * scale)), er, er)

        # Mouth
        painter.setPen(QPen(Qt.black, max(1, int(2 * scale))))
        painter.setBrush(Qt.NoBrush)
        my = cy - int(22 * scale)
        painter.drawLine(cx - int(5 * scale), my, cx + int(5 * scale), my)

        # Body
        bt = cy - int(4 * scale)
        painter.setBrush(QBrush(body))
        painter.setPen(QPen(body.darker(120), max(1, int(2 * scale))))
        painter.drawRoundedRect(
            QRect(cx - int(16 * scale), bt, int(32 * scale), int(36 * scale)),
            int(8 * scale), int(8 * scale))

        # Limbs
        painter.setPen(QPen(body.lighter(110), max(2, int(5 * scale))))
        painter.drawLine(cx - int(16 * scale), bt + int(8 * scale),
                         cx - int(28 * scale), cy + int(6 * scale))
        painter.drawLine(cx + int(16 * scale), bt + int(8 * scale),
                         cx + int(28 * scale), cy + int(6 * scale))
        pants = QColor(60, 60, 80)
        painter.setPen(QPen(pants, max(2, int(6 * scale))))
        painter.drawLine(cx - int(8 * scale), bt + int(36 * scale),
                         cx - int(10 * scale), cy + int(44 * scale))
        painter.drawLine(cx + int(8 * scale), bt + int(36 * scale),
                         cx + int(10 * scale), cy + int(44 * scale))


"""
dialogue_bubble.py — Six dialogue display styles for the desktop pet.
All bubbles auto-size based on text length.
MIT License.
"""
import random
import math

from PySide6.QtWidgets import QWidget, QApplication
from PySide6.QtCore import Qt, QTimer, QPoint, QPointF, QRect, QRectF
from PySide6.QtGui import QPainter, QFont, QColor, QPen, QBrush, QPainterPath, QFontMetrics

from window_manager import WindowManager

STYLE_CHAT = "chat"
STYLE_COMIC = "comic"
STYLE_THOUGHT = "thought"
STYLE_SHOUT = "shout"
STYLE_WHISPER = "whisper"
STYLE_STATUS = "status"

CHAR_INTERVAL = 60
SCREEN_MARGIN = 8


def _measure(text: str, font_name: str, font_size: int, max_w: int) -> tuple:
    """Return (text_width, text_height, line_count) for text at given font & max width."""
    fm = QFontMetrics(QFont(font_name, font_size))
    br = fm.boundingRect(QRect(0, 0, max_w, 2000), Qt.AlignLeft | Qt.TextWordWrap, text)
    lines = max(1, (br.height() + fm.lineSpacing() - 1) // fm.lineSpacing())
    return br.width(), br.height(), lines


def _clamp_to_screen(x: int, y: int, w: int, h: int) -> tuple:
    """Clamp bubble position to stay on screen."""
    screen = QApplication.primaryScreen().availableGeometry()
    x = max(screen.left() + SCREEN_MARGIN, min(x, screen.right() - w - SCREEN_MARGIN))
    y = max(screen.top() + SCREEN_MARGIN, min(y, screen.bottom() - h - SCREEN_MARGIN))
    return x, y


class ChatCard(QWidget):
    """WeChat-like card — auto-sizes to text."""

    def __init__(self, parent, pet_name: str, text: str, skin: str):
        super().__init__()
        self._parent = parent
        self._full_text = text
        self._visible_text = ""
        self._char_idx = 0
        self._pet_name = pet_name
        self._skin = skin
        self._opacity = 1.0
        self._life = 0.0
        self._duration = max(2.5, len(text) * 0.12 + 1.5)
        self._wm = None

        # Dynamic sizing: text area max_w=180, min total_w=160
        txt_w, txt_h, _ = _measure(text, "Microsoft YaHei", 9, 180)
        self._card_w = max(160, min(240, txt_w + 54))
        self._card_h = max(60, min(160, txt_h + 44))

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(self._card_w, self._card_h)

        self._position_card()

        self._type_timer = QTimer(self)
        self._type_timer.timeout.connect(self._type_next)
        self._type_timer.start(CHAR_INTERVAL)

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

    def _position_card(self):
        pp = self._parent.pos()
        pw = self._parent.width()
        ph = self._parent.height()
        x = pp.x() + pw + 6
        y = pp.y() + (ph - self._card_h) // 2
        x, y = _clamp_to_screen(x, y, self._card_w, self._card_h)
        self.move(x, y)

    def _type_next(self):
        if self._char_idx < len(self._full_text):
            self._visible_text = self._full_text[:self._char_idx + 1]
            self._char_idx += 1
            self.update()
        else:
            self._type_timer.stop()

    def _tick(self):
        self._life += 0.05
        if self._life > self._duration:
            self._opacity -= 0.06
            if self._opacity <= 0:
                self._fade_timer.stop()
                self._type_timer.stop()
                self.hide()
                self.deleteLater()
                return
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(self._opacity)
        w, h = self._card_w, self._card_h

        p.setPen(Qt.NoPen)
        p.setBrush(QColor(40, 40, 40, 210))
        p.drawRoundedRect(QRect(0, 0, w, h), 10, 10)

        # Triangle pointer
        tri_x = 2 if self.x() > self._parent.x() else w - 10
        tri_pts = [
            QPoint(tri_x, 26),
            QPoint(tri_x + (6 if tri_x < 10 else -6), 20),
            QPoint(tri_x + (6 if tri_x < 10 else -6), 32),
        ]
        p.drawPolygon(tri_pts)

        # Avatar
        av_r = 14
        avatar_colors = {
            "default": QColor(120, 180, 220), "cat": QColor(255, 160, 60),
            "ghost": QColor(200, 200, 230), "pig": QColor(255, 160, 180),
            "dog": QColor(245, 166, 35), "sunflower": QColor(255, 215, 0),
        }
        av_color = avatar_colors.get(self._skin, QColor(180, 180, 180))
        p.setBrush(av_color)
        p.setPen(QPen(av_color.lighter(130), 1))
        p.drawEllipse(QPoint(10 + av_r, 10 + av_r), av_r, av_r)

        av_icons = {"default": "🙂", "cat": "🐱", "ghost": "👻", "pig": "🐷", "dog": "🐶", "sunflower": "🌻"}
        p.setFont(QFont("Segoe UI Emoji", 12))
        p.setPen(Qt.white)
        p.drawText(QRect(10, 10, 28, 28), Qt.AlignCenter, av_icons.get(self._skin, "🙂"))

        # Name
        name_font = QFont("Microsoft YaHei", 8)
        name_font.setBold(True)
        p.setFont(name_font)
        p.setPen(QColor(180, 180, 200))
        p.drawText(QRect(38, 8, w - 48, 14), Qt.AlignLeft | Qt.AlignVCenter, self._pet_name)

        # Message
        p.setFont(QFont("Microsoft YaHei", 9))
        p.setPen(QColor(240, 240, 240))
        p.drawText(QRect(38, 24, w - 50, h - 30), Qt.AlignLeft | Qt.TextWordWrap, self._visible_text)

        # Typing cursor
        if self._type_timer.isActive():
            txt_w = p.fontMetrics().horizontalAdvance(self._visible_text) + 38
            txt_h = 24 + (self._visible_text.count('\n') * 16)
            cursor_x = min(txt_w, w - 10)
            p.setPen(QColor(255, 255, 255, 180))
            p.drawLine(cursor_x, txt_h, cursor_x, txt_h + 12)

        p.end()

    def cleanup(self):
        self._fade_timer.stop()
        self._type_timer.stop()
        self.hide()
        self.deleteLater()


class ComicPanel(QWidget):
    """Manga-style panel — auto-sizes to text."""

    def __init__(self, parent, pet_name: str, text: str, skin: str):
        super().__init__()
        self._parent = parent
        self._pet_name = pet_name
        self._text = text
        self._skin = skin
        self._opacity = 1.0
        self._life = 0.0
        self._duration = max(2.5, len(text) * 0.1 + 1.5)
        self._wm = None
        self._shake_offset = 0
        self._emoji = self._pick_emoji()

        txt_w, txt_h, _ = _measure(text, "Microsoft YaHei", 9, 160)
        self._pw = max(170, min(240, txt_w + 70))
        self._ph = max(60, min(150, txt_h + 40))

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(self._pw, self._ph)

        self._position_card()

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

    def _pick_emoji(self):
        pool = ["💬", "✨", "💫", "❗", "💢", "💕", "🌟", "💤"]
        return random.choice(pool)

    def _position_card(self):
        pp = self._parent.pos()
        pw = self._parent.width()
        ph = self._parent.height()
        x = pp.x() + (pw - self._pw) // 2
        y = pp.y() - self._ph - 8
        x, y = _clamp_to_screen(x, y, self._pw, self._ph)
        self.move(x, y)

    def _tick(self):
        self._life += 0.05
        if self._life < 0.3:
            self._shake_offset = int((0.3 - self._life) * 12 * random.choice([-1, 1]))
        else:
            self._shake_offset = 0
        if self._life > self._duration:
            self._opacity -= 0.06
            if self._opacity <= 0:
                self._fade_timer.stop()
                self.hide()
                self.deleteLater()
                return
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(self._opacity)
        w, h = self._pw, self._ph

        p.setPen(QPen(QColor(255, 255, 255, 230), 2.5))
        p.setBrush(QColor(20, 20, 30, 225))
        p.drawRoundedRect(QRect(2 + self._shake_offset, 2, w - 4, h - 4), 4, 4)

        p.setFont(QFont("Microsoft YaHei", 7))
        p.setPen(QColor(200, 200, 200))
        p.drawText(QRect(10, 4, w - 20, 16), Qt.AlignLeft, f"({self._pet_name})")

        p.setFont(QFont("Segoe UI Emoji", 20))
        p.drawText(QRect(8, 20, 36, 36), Qt.AlignCenter, self._emoji)

        p.setPen(QPen(QColor(255, 255, 255, 50), 1))
        for i in range(3):
            ly = 30 + i * 8
            p.drawLine(54, ly, 54 + random.randint(20, 40), ly)

        f = QFont("Microsoft YaHei", 9)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(250, 250, 250))
        p.drawText(QRect(54, 22, w - 64, h - 28), Qt.AlignLeft | Qt.TextWordWrap, self._text)

        p.setPen(QPen(QColor(255, 255, 255, 80), 1))
        corner_len = 8
        p.drawLine(2, 2 + corner_len, 2, 2)
        p.drawLine(2, 2, 2 + corner_len, 2)
        p.drawLine(w - 2 - corner_len, h - 2, w - 2, h - 2)
        p.drawLine(w - 2, h - 2 - corner_len, w - 2, h - 2)

        p.end()

    def cleanup(self):
        self._fade_timer.stop()
        self.hide()
        self.deleteLater()


class ThoughtBubble(QWidget):
    """Cloud-shaped thinking bubble — auto-sizes to text."""

    def __init__(self, parent, pet_name: str, text: str, skin: str):
        super().__init__()
        self._parent = parent
        self._text = text
        self._opacity = 1.0
        self._life = 0.0
        self._duration = max(3.0, len(text) * 0.1 + 2.0)
        self._wm = None
        self._cloud_offset = 0.0

        txt_w, txt_h, _ = _measure(text, "Microsoft YaHei", 9, 170)
        self._pw = max(150, min(230, txt_w + 40))
        self._ph = max(50, min(140, txt_h + 34))

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(self._pw, self._ph)

        self._position_card()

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

    def _position_card(self):
        pp = self._parent.pos()
        pw = self._parent.width()
        ph = self._parent.height()
        x = pp.x() - self._pw - 6
        y = pp.y() - self._ph - 4
        x, y = _clamp_to_screen(x, y, self._pw, self._ph)
        self.move(x, y)

    def _tick(self):
        self._life += 0.05
        self._cloud_offset = math.sin(self._life * 3.0) * 2.0
        if self._life > self._duration:
            self._opacity -= 0.05
            if self._opacity <= 0:
                self._fade_timer.stop()
                self.hide()
                self.deleteLater()
                return
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(self._opacity)
        w, h = self._pw, self._ph

        # Simple rounded cloud
        p.setPen(QPen(QColor(200, 200, 220, 180), 1.5, Qt.DashLine))
        p.setBrush(QColor(255, 255, 255, 200))
        p.drawRoundedRect(QRect(6, 4, w - 12, h - 10), 16, 16)

        # Top bumps
        for bx in [w // 4, w // 2, 3 * w // 4]:
            p.drawEllipse(QPointF(bx, 8), 10, 8)

        # Connection circles
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 150))
        for r in [5, 3.5, 2.5]:
            p.drawEllipse(QPointF(w // 2 + self._cloud_offset, h + r), r, r * 0.7)

        p.setFont(QFont("Microsoft YaHei", 9))
        p.setPen(QColor(80, 80, 90))
        p.drawText(QRect(16, 14, w - 32, h - 28), Qt.AlignLeft | Qt.TextWordWrap, self._text)

        p.end()

    def cleanup(self):
        self._fade_timer.stop()
        self.hide()
        self.deleteLater()


class ShoutBubble(QWidget):
    """Jagged excitement bubble — auto-sizes to text."""

    def __init__(self, parent, pet_name: str, text: str, skin: str):
        super().__init__()
        self._parent = parent
        self._text = text
        self._opacity = 1.0
        self._life = 0.0
        self._shake = 0
        self._duration = max(2.0, len(text) * 0.08 + 1.5)
        self._wm = None

        txt_w, txt_h, _ = _measure(text, "Microsoft YaHei", 9, 180)
        self._pw = max(170, min(250, txt_w + 60))
        self._ph = max(55, min(130, txt_h + 32))

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(self._pw, self._ph)

        self._position_card()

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

    def _position_card(self):
        pp = self._parent.pos()
        pw = self._parent.width()
        x = pp.x() + (pw - self._pw) // 2
        y = pp.y() - self._ph - 8
        x, y = _clamp_to_screen(x, y, self._pw, self._ph)
        self.move(x, y)

    def _tick(self):
        self._life += 0.05
        if self._life < 0.6:
            self._shake = int(math.sin(self._life * 30) * (0.6 - self._life) * 8)
        else:
            self._shake = 0
        if self._life > self._duration:
            self._opacity -= 0.06
            if self._opacity <= 0:
                self._fade_timer.stop()
                self.hide()
                self.deleteLater()
                return
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(self._opacity)
        w, h = self._pw, self._ph

        p.setPen(QPen(QColor(255, 100, 60), 3))
        p.setBrush(QColor(255, 245, 220, 240))
        p.drawRoundedRect(QRect(4 + self._shake, 4, w - 8, h - 8), 12, 12)

        p.setFont(QFont("Segoe UI Emoji", 20))
        p.setPen(Qt.white)
        p.drawText(QRect(6, 6, 34, 34), Qt.AlignCenter, "💥")

        f = QFont("Microsoft YaHei", 9)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(200, 30, 30))
        p.drawText(QRect(40 + self._shake, 12, w - 52, h - 22), Qt.AlignLeft | Qt.TextWordWrap, self._text)

        p.setPen(QPen(QColor(255, 100, 60, 100), 2))
        for i in range(3):
            ly = 22 + i * 14
            p.drawLine(44, ly, 44 + random.randint(10, 25), ly - random.randint(-4, 4))

        p.end()

    def cleanup(self):
        self._fade_timer.stop()
        self.hide()
        self.deleteLater()


class WhisperBubble(QWidget):
    """Subtle translucent bubble — auto-sizes to text."""

    def __init__(self, parent, pet_name: str, text: str, skin: str):
        super().__init__()
        self._parent = parent
        self._text = text
        self._opacity = 0.75
        self._life = 0.0
        self._duration = max(2.0, len(text) * 0.08 + 1.5)
        self._wm = None

        txt_w, txt_h, _ = _measure(text, "Microsoft YaHei", 8, 160)
        self._pw = max(120, min(200, txt_w + 24))
        self._ph = max(38, min(110, txt_h + 20))

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(self._pw, self._ph)

        self._position_card()

        self._fade_timer = QTimer(self)
        self._fade_timer.timeout.connect(self._tick)
        self._fade_timer.start(60)

        self.show()

    def showEvent(self, event):
        super().showEvent(event)
        if self._wm is None:
            self._wm = WindowManager(int(self.winId()))
            self._wm.set_topmost()
            self._wm.disable_transparent()

    def _position_card(self):
        pp = self._parent.pos()
        pw = self._parent.width()
        ph = self._parent.height()
        x = pp.x() + pw // 2 - self._pw // 2
        y = pp.y() - self._ph - 2
        x, y = _clamp_to_screen(x, y, self._pw, self._ph)
        self.move(x, y)

    def _tick(self):
        self._life += 0.06
        if self._life > self._duration:
            self._opacity -= 0.04
            if self._opacity <= 0:
                self._fade_timer.stop()
                self.hide()
                self.deleteLater()
                return
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(self._opacity)
        w, h = self._pw, self._ph

        p.setPen(QPen(QColor(180, 180, 200, 120), 1))
        p.setBrush(QColor(245, 245, 255, 180))
        p.drawRoundedRect(QRect(2, 2, w - 4, h - 4), 10, 10)

        p.setPen(Qt.NoPen)
        p.setBrush(QColor(160, 160, 180, 100))
        p.drawEllipse(QPoint(w // 2, h - 2), 3, 2)
        p.drawEllipse(QPoint(w // 2 - 6, h - 1), 2, 1.5)
        p.drawEllipse(QPoint(w // 2 + 6, h - 1), 2, 1.5)

        p.setFont(QFont("Microsoft YaHei", 8))
        p.setPen(QColor(120, 120, 140))
        p.drawText(QRect(10, 8, w - 20, h - 16), Qt.AlignLeft | Qt.TextWordWrap, self._text)

        p.end()

    def cleanup(self):
        self._fade_timer.stop()
        self.hide()
        self.deleteLater()


class StatusPopup(QWidget):
    """Compact info card — auto-sizes to text."""

    def __init__(self, parent, pet_name: str, text: str, skin: str):
        super().__init__()
        self._parent = parent
        self._text = text
        self._opacity = 1.0
        self._life = 0.0
        self._duration = max(2.0, len(text) * 0.06 + 1.5)
        self._wm = None
        self._slide = 0

        txt_w, txt_h, _ = _measure(text, "Microsoft YaHei", 9, 220)
        self._pw = max(150, min(280, txt_w + 46))
        self._ph = max(36, min(80, txt_h + 14))

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(self._pw, self._ph)

        self._position_card()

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

    def _position_card(self):
        pp = self._parent.pos()
        pw = self._parent.width()
        x = pp.x() + pw + 4
        y = pp.y() + 4
        x, y = _clamp_to_screen(x, y, self._pw, self._ph)
        self.move(x, y)

    def _tick(self):
        self._life += 0.05
        self._slide = min(1.0, self._life / 0.2)
        if self._life > self._duration:
            self._opacity -= 0.08
            if self._opacity <= 0:
                self._fade_timer.stop()
                self.hide()
                self.deleteLater()
                return
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(self._opacity * self._slide)
        w, h = self._pw, self._ph

        p.setPen(QPen(QColor(100, 100, 100, 180), 1.5))
        p.setBrush(QColor(30, 30, 35, 220))
        p.drawRoundedRect(QRect(2, 2, w - 4, h - 4), 8, 8)

        p.setFont(QFont("Segoe UI Emoji", 14))
        if "饿" in self._text:
            icon = "🍔"
        elif "渴" in self._text:
            icon = "💧"
        elif "心情" in self._text or "emo" in self._text.lower():
            icon = "💊"
        elif "时间" in self._text or "休息" in self._text:
            icon = "⏰"
        else:
            icon = "📋"
        p.drawText(QRect(8, (h - 24) // 2, 24, 24), Qt.AlignCenter, icon)

        p.setFont(QFont("Microsoft YaHei", 9))
        p.setPen(QColor(220, 220, 230))
        p.drawText(QRect(34, 4, w - 42, h - 8), Qt.AlignLeft | Qt.AlignVCenter | Qt.TextWordWrap, self._text)

        p.end()

    def cleanup(self):
        self._fade_timer.stop()
        self.hide()
        self.deleteLater()


# ── Style mapping by trigger ──────────────────────────────────
TRIGGER_STYLES = {
    "greeting":       [STYLE_CHAT, STYLE_COMIC],
    "idle_low_mood":  [STYLE_WHISPER, STYLE_CHAT],
    "late_night":     [STYLE_WHISPER, STYLE_THOUGHT],
    "remind_rest":    [STYLE_STATUS, STYLE_SHOUT],
    "click":          [STYLE_SHOUT, STYLE_COMIC, STYLE_CHAT],
    "feeding":        [STYLE_CHAT, STYLE_COMIC],
    "callback":       [STYLE_SHOUT, STYLE_CHAT],
    "long_idle":      [STYLE_THOUGHT, STYLE_WHISPER],
    "morning":        [STYLE_CHAT, STYLE_COMIC],
    "noon":           [STYLE_STATUS, STYLE_CHAT],
    "evening":        [STYLE_THOUGHT, STYLE_CHAT],
    "hungry":         [STYLE_STATUS, STYLE_WHISPER],
    "thirsty":        [STYLE_STATUS, STYLE_WHISPER],
    "low_mood_specific": [STYLE_WHISPER, STYLE_THOUGHT],
}


def show_dialogue(parent, pet_name: str, text: str, skin: str, trigger: str = "click") -> QWidget:
    styles = TRIGGER_STYLES.get(trigger, [STYLE_CHAT, STYLE_COMIC])
    style = random.choice(styles)

    style_map = {
        STYLE_CHAT: lambda: ChatCard(parent, pet_name, text, skin),
        STYLE_COMIC: lambda: ComicPanel(parent, pet_name, text, skin),
        STYLE_THOUGHT: lambda: ThoughtBubble(parent, pet_name, text, skin),
        STYLE_SHOUT: lambda: ShoutBubble(parent, pet_name, text, skin),
        STYLE_WHISPER: lambda: WhisperBubble(parent, pet_name, text, skin),
        STYLE_STATUS: lambda: StatusPopup(parent, pet_name, text, skin),
    }
    return style_map.get(style, style_map[STYLE_CHAT])()


def cleanup_dialogue(widget):
    if widget is not None:
        try:
            widget.cleanup()
        except Exception:
            pass

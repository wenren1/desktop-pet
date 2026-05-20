"""
dialogue_bubble.py — Six dialogue display styles for the desktop pet.
- ChatCard: WeChat-like chat card with typewriter effect.
- ComicPanel: Manga-style comic panel with action cues.
- ThoughtBubble: Cloud-shaped thinking bubble for idle musings.
- ShoutBubble: Jagged excitement bubble with shake.
- WhisperBubble: Small translucent bubble for shy/quiet lines.
- StatusPopup: Compact info card for status reports.
MIT License.
"""
import random
import math

from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt, QTimer, QPoint, QRect, QRectF
from PySide6.QtGui import QPainter, QFont, QColor, QPen, QBrush, QPainterPath, QFontMetrics

from window_manager import WindowManager

STYLE_CHAT = "chat"
STYLE_COMIC = "comic"
STYLE_THOUGHT = "thought"
STYLE_SHOUT = "shout"
STYLE_WHISPER = "whisper"
STYLE_STATUS = "status"

CARD_W, CARD_H = 180, 80
CHAR_INTERVAL = 60  # ms per character for typewriter


class ChatCard(QWidget):
    """WeChat-like card that pops up beside the pet."""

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

        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(CARD_W, CARD_H)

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
        # Place to the right of pet, vertically centered
        x = pp.x() + pw + 6
        y = pp.y() + (ph - CARD_H) // 2
        # Keep on screen
        from PySide6.QtWidgets import QApplication
        screen = QApplication.primaryScreen().availableGeometry()
        if x + CARD_W > screen.right():
            x = pp.x() - CARD_W - 6
        if y < screen.top():
            y = screen.top() + 4
        if y + CARD_H > screen.bottom():
            y = screen.bottom() - CARD_H - 4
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

        # Card background
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(40, 40, 40, 210))
        p.drawRoundedRect(QRect(0, 0, CARD_W, CARD_H), 10, 10)

        # Little triangle pointing to pet
        tri_x = 2 if self.x() > self._parent.x() else CARD_W - 10
        tri_pts = [
            QPoint(tri_x, 26),
            QPoint(tri_x + (6 if tri_x < 10 else -6), 20),
            QPoint(tri_x + (6 if tri_x < 10 else -6), 32),
        ]
        p.drawPolygon(tri_pts)

        # Avatar circle (left side)
        avatar_x, avatar_y = 10, 10
        avatar_r = 14
        avatar_colors = {
            "default": QColor(120, 180, 220), "cat": QColor(255, 160, 60),
            "ghost": QColor(200, 200, 230), "pig": QColor(255, 160, 180),
            "dog": QColor(245, 166, 35), "sunflower": QColor(255, 215, 0),
        }
        av_color = avatar_colors.get(self._skin, QColor(180, 180, 180))
        p.setBrush(av_color)
        p.setPen(QPen(av_color.lighter(130), 1))
        p.drawEllipse(QPoint(avatar_x + avatar_r, avatar_y + avatar_r), avatar_r, avatar_r)

        # Avatar icon
        av_icons = {"default": "🙂", "cat": "🐱", "ghost": "👻", "pig": "🐷", "dog": "🐶", "sunflower": "🌻"}
        icon_font = QFont("Segoe UI Emoji", 12)
        p.setFont(icon_font)
        p.setPen(Qt.white)
        p.drawText(QRect(avatar_x, avatar_y, avatar_r * 2, avatar_r * 2),
                   Qt.AlignCenter, av_icons.get(self._skin, "🙂"))

        # Name label
        name_font = QFont("Microsoft YaHei", 8)
        name_font.setBold(True)
        p.setFont(name_font)
        p.setPen(QColor(180, 180, 200))
        p.drawText(QRect(38, 8, CARD_W - 48, 14), Qt.AlignLeft | Qt.AlignVCenter,
                   self._pet_name)

        # Message text
        msg_font = QFont("Microsoft YaHei", 9)
        p.setFont(msg_font)
        p.setPen(QColor(240, 240, 240))
        # Word wrap
        text_rect = QRect(38, 24, CARD_W - 50, CARD_H - 30)
        p.drawText(text_rect, Qt.AlignLeft | Qt.TextWordWrap, self._visible_text)

        # Typing cursor
        if self._type_timer.isActive():
            txt_w = p.fontMetrics().horizontalAdvance(self._visible_text) + 38
            txt_h = 24 + (self._visible_text.count('\n') * 16)
            cursor_x = min(txt_w, CARD_W - 10)
            p.setPen(QColor(255, 255, 255, 180))
            p.drawLine(cursor_x, txt_h, cursor_x, txt_h + 12)

        p.end()

    def cleanup(self):
        self._fade_timer.stop()
        self._type_timer.stop()
        self.hide()
        self.deleteLater()


class ComicPanel(QWidget):
    """Manga-style comic panel that pops up near the pet."""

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

        # Panel size depends on text
        pw, ph = 170, 70
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(pw, ph)

        self._position_card(pw, ph)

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
        emoji_map = {
            "greeting": ["✨", "💫", "🌟"],
            "idle_low_mood": ["💧", "😿", "💢"],
            "late_night": ["🌙", "😴", "💤"],
            "remind_rest": ["⚠️", "💪", "🕐"],
            "click": ["💥", "💢", "❗"],
            "feeding": ["💖", "🎉", "✨"],
            "callback": ["👀", "💨", "💕"],
            "long_idle": ["😶", "💤", "🍃"],
        }
        # We don't know the trigger here, just pick random cute
        pool = ["💬", "✨", "💫", "❗", "💢", "💕", "🌟", "💤"]
        return random.choice(pool)

    def _position_card(self, w, h):
        pp = self._parent.pos()
        pw = self._parent.width()
        ph = self._parent.height()
        # Above the pet
        x = pp.x() + (pw - w) // 2
        y = pp.y() - h - 8
        from PySide6.QtWidgets import QApplication
        screen = QApplication.primaryScreen().availableGeometry()
        if y < screen.top():
            y = pp.y() + ph + 8
        if x + w > screen.right():
            x = screen.right() - w - 4
        if x < screen.left():
            x = screen.left() + 4
        self.move(x, y)

    def _tick(self):
        self._life += 0.05
        # Entrance shake effect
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

        w, h = self.width(), self.height()

        # Comic panel border (jagged/rough feel)
        p.setPen(QPen(QColor(255, 255, 255, 230), 2.5))
        p.setBrush(QColor(20, 20, 30, 225))
        p.drawRoundedRect(QRect(2 + self._shake_offset, 2, w - 4, h - 4), 4, 4)

        # Action line at top (parentheses style)
        action_font = QFont("Microsoft YaHei", 7)
        p.setFont(action_font)
        p.setPen(QColor(200, 200, 200))
        p.drawText(QRect(10, 4, w - 20, 16), Qt.AlignLeft,
                   f"({self._pet_name})")

        # Big emoji reaction on the left
        emoji_font = QFont("Segoe UI Emoji", 20)
        p.setFont(emoji_font)
        p.drawText(QRect(8, 20, 36, 36), Qt.AlignCenter, self._emoji)

        # Speed lines / action lines behind text
        p.setPen(QPen(QColor(255, 255, 255, 50), 1))
        for i in range(3):
            ly = 30 + i * 8
            p.drawLine(54, ly, 54 + random.randint(20, 40), ly)

        # Main text
        text_font = QFont("Microsoft YaHei", 9)
        text_font.setBold(True)
        p.setFont(text_font)
        p.setPen(QColor(250, 250, 250))
        p.drawText(QRect(54, 22, w - 64, h - 28), Qt.AlignLeft | Qt.TextWordWrap, self._text)

        # Corner decorations (manga-style)
        p.setPen(QPen(QColor(255, 255, 255, 80), 1))
        corner_len = 8
        # Top-left
        p.drawLine(2, 2 + corner_len, 2, 2)
        p.drawLine(2, 2, 2 + corner_len, 2)
        # Bottom-right
        p.drawLine(w - 2 - corner_len, h - 2, w - 2, h - 2)
        p.drawLine(w - 2, h - 2 - corner_len, w - 2, h - 2)

        p.end()

    def cleanup(self):
        self._fade_timer.stop()
        self.hide()
        self.deleteLater()


# ═════════════════════════════════════════════════════════════
# ThoughtBubble — cloud-shaped thinking bubble for idle musings
# ═════════════════════════════════════════════════════════════
class ThoughtBubble(QWidget):
    def __init__(self, parent, pet_name: str, text: str, skin: str):
        super().__init__()
        self._parent = parent
        self._text = text
        self._opacity = 1.0
        self._life = 0.0
        self._duration = max(3.0, len(text) * 0.1 + 2.0)
        self._wm = None
        self._cloud_offset = 0.0

        pw, ph = 170, 70
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(pw, ph)

        self._position_card(pw, ph)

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

    def _position_card(self, w, h):
        pp = self._parent.pos()
        pw = self._parent.width()
        ph = self._parent.height()
        x = pp.x() - w - 6
        y = pp.y() - h - 4
        from PySide6.QtWidgets import QApplication
        screen = QApplication.primaryScreen().availableGeometry()
        if x < screen.left():
            x = pp.x() + pw + 6
        if y < screen.top():
            y = pp.y() + ph + 4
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
        w, h = self.width(), self.height()

        # Cloud shape using overlapping ellipses
        p.setPen(QPen(QColor(200, 200, 220, 180), 1.5, Qt.DashLine))
        p.setBrush(QColor(255, 255, 255, 200))
        cloud_path = QPainterPath()
        # Bottom flat-ish, top bumpy
        cloud_path.moveTo(10, h - 14)
        cloud_path.lineTo(10, 30)
        cloud_path.cubicTo(8, 18, 22, 8, 36, 12)
        cloud_path.cubicTo(40, 2, 58, 0, 72, 8)
        cloud_path.cubicTo(86, 0, 104, 2, 114, 14)
        cloud_path.cubicTo(126, 8, 142, 14, 144, 26)
        cloud_path.lineTo(144, h - 14)
        cloud_path.cubicTo(150, h - 4, 120, h - 2, 100, h - 14)
        cloud_path.cubicTo(90, h, 70, h + 2, 50, h - 12)
        cloud_path.cubicTo(36, h, 20, h - 2, 10, h - 14)
        cloud_path.closeSubpath()

        p.drawPath(cloud_path)
        # Small connection circles to pet
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 150))
        for r in [5, 3.5, 2.5]:
            p.drawEllipse(QPointF(w // 2 + self._cloud_offset, h + r), r, r * 0.7)

        # Text
        p.setFont(QFont("Microsoft YaHei", 9))
        p.setPen(QColor(80, 80, 90))
        p.drawText(QRect(20, 16, w - 36, h - 30), Qt.AlignLeft | Qt.TextWordWrap, self._text)

        p.end()

    def cleanup(self):
        self._fade_timer.stop()
        self.hide()
        self.deleteLater()


# ═════════════════════════════════════════════════════════════
# ShoutBubble — jagged excitement bubble with shake
# ═════════════════════════════════════════════════════════════
class ShoutBubble(QWidget):
    def __init__(self, parent, pet_name: str, text: str, skin: str):
        super().__init__()
        self._parent = parent
        self._text = text
        self._opacity = 1.0
        self._life = 0.0
        self._shake = 0
        self._duration = max(2.0, len(text) * 0.08 + 1.5)
        self._wm = None

        pw, ph = 180, 75
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(pw, ph)

        self._position_card(pw, ph)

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

    def _position_card(self, w, h):
        pp = self._parent.pos()
        pw = self._parent.width()
        x = pp.x() + (pw - w) // 2
        y = pp.y() - h - 8
        from PySide6.QtWidgets import QApplication
        screen = QApplication.primaryScreen().availableGeometry()
        if y + h > screen.bottom():
            y = pp.y() - h - 8
        if y < screen.top():
            y = pp.y() + self._parent.height() + 8
        self.move(max(screen.left(), min(screen.right() - w, x)), y)

    def _tick(self):
        self._life += 0.05
        # Shake animation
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
        w, h = self.width(), self.height()

        # Jagged spiky border
        p.setPen(QPen(QColor(255, 80, 80), 3))
        p.setBrush(QColor(255, 245, 220, 235))
        jagged = QPainterPath()
        jagged.moveTo(12, 4)
        # Top zigzag
        for i in range(9):
            jx = 12 + i * (w - 24) / 8
            jagged.lineTo(jx + (w - 24) / 16, 4 + (10 if i % 2 else -4))
        jagged.lineTo(w - 6, 20)
        # Right zigzag
        for i in range(4):
            jy = 20 + i * (h - 36) / 3
            jagged.lineTo(w - 6 + (8 if i % 2 else -2), jy + (h - 36) / 6)
        jagged.lineTo(w - 6, h - 10)
        # Bottom zigzag
        for i in range(9):
            jx = w - 6 - i * (w - 24) / 8
            jagged.lineTo(jx - (w - 24) / 16, h - 10 + (8 if i % 2 else -6))
        jagged.lineTo(6, h - 22)
        # Left zigzag
        for i in range(4):
            jy = h - 22 - i * (h - 42) / 3
            jagged.lineTo(6 + (-4 if i % 2 else 6), jy - (h - 42) / 6)
        jagged.closeSubpath()

        p.drawPath(QPainterPath())  # reset — let me draw simpler
        p.setPen(QPen(QColor(255, 100, 60), 3))
        p.setBrush(QColor(255, 245, 220, 240))
        shifted = QRect(4 + self._shake, 4, w - 8, h - 8)
        p.drawRoundedRect(shifted, 12, 12)

        # Exclamation marks
        emoji_font = QFont("Segoe UI Emoji", 22)
        p.setFont(emoji_font)
        p.setPen(Qt.white)
        p.drawText(QRect(6, 6, 36, 36), Qt.AlignCenter, "💥")

        # Text
        p.setFont(QFont("Microsoft YaHei", 10))
        p.setFont(p.font())  # ensure bold-like
        f = QFont("Microsoft YaHei", 9)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(200, 30, 30))
        p.drawText(QRect(42 + self._shake, 14, w - 54, h - 24), Qt.AlignLeft | Qt.TextWordWrap, self._text)

        # Action lines
        p.setPen(QPen(QColor(255, 100, 60, 100), 2))
        for i in range(3):
            ly = 24 + i * 14
            p.drawLine(46, ly, 46 + random.randint(10, 25), ly - random.randint(-4, 4))

        p.end()

    def cleanup(self):
        self._fade_timer.stop()
        self.hide()
        self.deleteLater()


# ═════════════════════════════════════════════════════════════
# WhisperBubble — small translucent bubble for shy/quiet lines
# ═════════════════════════════════════════════════════════════
class WhisperBubble(QWidget):
    def __init__(self, parent, pet_name: str, text: str, skin: str):
        super().__init__()
        self._parent = parent
        self._text = text
        self._opacity = 0.75
        self._life = 0.0
        self._duration = max(2.0, len(text) * 0.08 + 1.5)
        self._wm = None

        pw, ph = 140, 50
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(pw, ph)

        self._position_card(pw, ph)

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

    def _position_card(self, w, h):
        pp = self._parent.pos()
        pw = self._parent.width()
        ph = self._parent.height()
        x = pp.x() + pw // 2 - w // 2
        y = pp.y() - h - 2
        from PySide6.QtWidgets import QApplication
        screen = QApplication.primaryScreen().availableGeometry()
        if y < screen.top():
            y = pp.y() + ph + 2
        self.move(max(screen.left(), min(screen.right() - w, x)), y)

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
        w, h = self.width(), self.height()

        # Soft whisper bubble
        p.setPen(QPen(QColor(180, 180, 200, 120), 1))
        p.setBrush(QColor(245, 245, 255, 180))
        p.drawRoundedRect(QRect(2, 2, w - 4, h - 4), 10, 10)

        # Small dots (whisper indication)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(160, 160, 180, 100))
        p.drawEllipse(QPoint(w // 2, h - 2), 3, 2)
        p.drawEllipse(QPoint(w // 2 - 6, h - 1), 2, 1.5)
        p.drawEllipse(QPoint(w // 2 + 6, h - 1), 2, 1.5)

        # Text — small and light
        f = QFont("Microsoft YaHei", 8)
        p.setFont(f)
        p.setPen(QColor(120, 120, 140))
        p.drawText(QRect(10, 8, w - 20, h - 16), Qt.AlignLeft | Qt.TextWordWrap, self._text)

        p.end()

    def cleanup(self):
        self._fade_timer.stop()
        self.hide()
        self.deleteLater()


# ═════════════════════════════════════════════════════════════
# StatusPopup — compact info card for status reports
# ═════════════════════════════════════════════════════════════
class StatusPopup(QWidget):
    def __init__(self, parent, pet_name: str, text: str, skin: str):
        super().__init__()
        self._parent = parent
        self._text = text
        self._opacity = 1.0
        self._life = 0.0
        self._duration = max(2.0, len(text) * 0.06 + 1.5)
        self._wm = None
        self._slide = 0

        pw, ph = 160, 42
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(pw, ph)

        self._position_card(pw, ph)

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

    def _position_card(self, w, h):
        pp = self._parent.pos()
        pw = self._parent.width()
        x = pp.x() + pw + 4
        y = pp.y() + 4
        from PySide6.QtWidgets import QApplication
        screen = QApplication.primaryScreen().availableGeometry()
        if x + w > screen.right():
            x = pp.x() - w - 4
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
        w, h = self.width(), self.height()

        # Compact card
        p.setPen(QPen(QColor(100, 100, 100, 180), 1.5))
        p.setBrush(QColor(30, 30, 35, 220))
        p.drawRoundedRect(QRect(2, 2, w - 4, h - 4), 8, 8)

        # Status icon
        icon_font = QFont("Segoe UI Emoji", 14)
        p.setFont(icon_font)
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
        p.drawText(QRect(8, 6, 24, 24), Qt.AlignCenter, icon)

        # Text
        p.setFont(QFont("Microsoft YaHei", 9))
        p.setPen(QColor(220, 220, 230))
        p.drawText(QRect(34, 6, w - 42, h - 12), Qt.AlignLeft | Qt.AlignVCenter, self._text)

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
    """Pick style by trigger, show dialogue bubble. Returns the widget."""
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

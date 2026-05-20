"""
dialogue_bubble.py -- Two dialogue display styles for the desktop pet.
- ChatCard: WeChat-like chat card with typewriter effect.
- ComicPanel: Manga-style comic panel with action cues.
Both appear near the pet, auto-dismiss, and are randomly selected.
MIT License.
"""
import random
import time

from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt, QTimer, QPoint, QRect
from PySide6.QtGui import QPainter, QFont, QColor, QPen, QBrush

from window_manager import WindowManager

STYLE_CHAT = "chat"
STYLE_COMIC = "comic"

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


def show_dialogue(parent, pet_name: str, text: str, skin: str) -> QWidget:
    """Pick a random style and show the dialogue bubble. Returns the widget."""
    style = random.choice([STYLE_CHAT, STYLE_COMIC])
    if style == STYLE_CHAT:
        return ChatCard(parent, pet_name, text, skin)
    else:
        return ComicPanel(parent, pet_name, text, skin)


def cleanup_dialogue(widget):
    if widget is not None:
        try:
            widget.cleanup()
        except Exception:
            pass

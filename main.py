import sys
import random
from PyQt5.QtWidgets import (QApplication, QWidget, QMenu, QAction,
                              QSystemTrayIcon, QStyle)
from PyQt5.QtCore import Qt, QTimer, QPoint
from PyQt5.QtGui import (QPainter, QColor, QBrush, QPen, QFont,
                          QPolygon, QIcon)

from pet_status import PetStatus

SIZES = {"小": 0.7, "中": 1.0, "大": 1.4}
BASE_W, BASE_H = 160, 220


def mood_color(mood):
    if mood > 70:
        return QColor(100, 200, 100)
    if mood > 30:
        return QColor(220, 200, 80)
    return QColor(220, 120, 100)


class DesktopPet(QWidget):
    def __init__(self):
        super().__init__()
        self.status = PetStatus()
        self.scale = SIZES["中"]
        self.roaming = True
        self.roam_target = None

        self._init_ui()
        self._init_timers()

    # ── UI setup ─────────────────────────────────────────
    def _init_ui(self):
        w = int(BASE_W * self.scale)
        h = int(BASE_H * self.scale)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint |
                            Qt.Tool | Qt.SubWindow)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setGeometry(800, 400, w, h)
        self.setWindowTitle("桌面宠物")
        self.show()

    # ── Timers ───────────────────────────────────────────
    def _init_timers(self):
        self.status_timer = QTimer(self)
        self.status_timer.timeout.connect(self._on_status_tick)
        self.status_timer.start(1000)

        self.roam_timer = QTimer(self)
        self.roam_timer.timeout.connect(self._on_roam_tick)
        self.roam_timer.start(random.randint(3000, 6000))

        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self._on_anim_tick)
        self.anim_timer.start(100)

        self.save_timer = QTimer(self)
        self.save_timer.timeout.connect(self.status.save)
        self.save_timer.start(5000)

    # ── Status tick ──────────────────────────────────────
    def _on_status_tick(self):
        self.status.tick()
        self.update()

    # ── Roaming ──────────────────────────────────────────
    def _on_roam_tick(self):
        if not self.roaming:
            return
        dx = random.randint(-60, 60)
        dy = random.randint(-40, 40)
        screen = QApplication.primaryScreen().availableGeometry()
        nx = max(0, min(self.x() + dx, screen.width() - self.width()))
        ny = max(0, min(self.y() + dy, screen.height() - self.height()))
        self.roam_target = QPoint(nx, ny)
        self.roam_timer.setInterval(random.randint(3000, 7000))

    def _on_anim_tick(self):
        if self.roam_target and self.roaming:
            cx, cy = self.x(), self.y()
            tx, ty = self.roam_target.x(), self.roam_target.y()
            if abs(cx - tx) < 5 and abs(cy - ty) < 5:
                self.move(tx, ty)
                self.roam_target = None
            else:
                self.move(cx + (tx - cx) // 4, cy + (ty - cy) // 4)

    # ── Mouse events ─────────────────────────────────────
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.drag_offset = e.globalPos() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if hasattr(self, "drag_offset"):
            self.roaming = False
            self.move(e.globalPos() - self.drag_offset)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            del self.drag_offset
            QTimer.singleShot(2000, self._resume_roam)

    def _resume_roam(self):
        self.roaming = True

    def contextMenuEvent(self, e):
        menu = QMenu(self)
        menu.addAction("喂食 (E)", self.status.feed)
        menu.addAction("喝水 (W)", self.status.drink)
        menu.addSeparator()

        size_menu = menu.addMenu("大小")
        for label in SIZES:
            action = size_menu.addAction(label)
            action.triggered.connect(lambda checked, l=label: self._set_size(l))
        menu.addSeparator()
        menu.addAction("状态查看", self._show_status)
        menu.addAction("退出", QApplication.quit)
        menu.exec_(e.globalPos())

    def _set_size(self, label):
        self.scale = SIZES[label]
        w = int(BASE_W * self.scale)
        h = int(BASE_H * self.scale)
        self.setFixedSize(w, h)

    def _show_status(self):
        s = self.status
        from PyQt5.QtWidgets import QMessageBox
        QMessageBox.information(self, "宠物状态",
            f"心情: {s.mood:.0f}/100\n饥饿: {s.hunger:.0f}/100\n口渴: {s.thirst:.0f}/100")

    # ── Paint ────────────────────────────────────────────
    def paintEvent(self, event):
        qp = QPainter(self)
        qp.setRenderHint(QPainter.Antialiasing)
        self._draw_character(qp)
        qp.end()

    def _draw_character(self, qp):
        w, h = self.width(), self.height()
        s = self.scale
        mood = self.status.mood
        body_color = mood_color(mood)

        # Head
        head_r = int(25 * s)
        head_cx = w // 2
        head_cy = int(35 * s)
        qp.setBrush(QBrush(body_color.lighter(130)))
        qp.setPen(QPen(body_color.darker(120), 2))
        qp.drawEllipse(QPoint(head_cx, head_cy), head_r, head_r)

        # Eyes
        eye_offset = int(8 * s)
        eye_r = int(4 * s)
        qp.setBrush(QBrush(Qt.black))
        qp.setPen(Qt.NoPen)
        qp.drawEllipse(QPoint(head_cx - eye_offset, head_cy - int(3 * s)), eye_r, eye_r)
        qp.drawEllipse(QPoint(head_cx + eye_offset, head_cy - int(3 * s)), eye_r, eye_r)

        # Mouth
        qp.setPen(QPen(Qt.black, 2))
        mouth_y = head_cy + int(8 * s)
        if mood > 70:
            qp.drawArc(head_cx - int(8*s), mouth_y - int(5*s), int(16*s), int(10*s), 0, -180 * 16)
        elif mood > 30:
            qp.drawLine(head_cx - int(6*s), mouth_y, head_cx + int(6*s), mouth_y)
        else:
            qp.drawArc(head_cx - int(8*s), mouth_y, int(16*s), int(10*s), 0, 180 * 16)

        # Body
        body_top = head_cy + head_r
        body_h = int(50 * s)
        body_w = int(30 * s)
        qp.setBrush(QBrush(body_color))
        qp.setPen(QPen(body_color.darker(120), 2))
        qp.drawRoundedRect(head_cx - body_w // 2, body_top, body_w, body_h, int(8*s), int(8*s))

        # Arms
        arm_y1 = body_top + int(10 * s)
        arm_y2 = arm_y1 + int(30 * s)
        qp.setPen(QPen(body_color.lighter(110), int(5 * s)))
        qp.drawLine(head_cx - body_w // 2, arm_y1, head_cx - body_w // 2 - int(12*s), arm_y2)
        qp.drawLine(head_cx + body_w // 2, arm_y1, head_cx + body_w // 2 + int(12*s), arm_y2)

        # Legs
        leg_y1 = body_top + body_h
        leg_y2 = leg_y1 + int(35 * s)
        qp.drawLine(head_cx - int(8*s), leg_y1, head_cx - int(10*s), leg_y2)
        qp.drawLine(head_cx + int(8*s), leg_y1, head_cx + int(10*s), leg_y2)

        # Status bar
        bar_x = int(10 * s)
        bar_w = int(40 * s)
        bar_h = int(4 * s)
        qp.setPen(Qt.NoPen)
        for i, (label, val) in enumerate([("心", self.status.mood),
                                           ("饿", self.status.hunger),
                                           ("渴", self.status.thirst)]):
            bar_y = int(10 * s) + i * int(10 * s)
            qp.setBrush(QBrush(QColor(60, 60, 60, 120)))
            qp.drawRoundedRect(bar_x, bar_y, bar_w, bar_h, 2, 2)
            fill_w = int(bar_w * val / 100)
            if val > 50:
                c = QColor(100, 200, 100)
            elif val > 20:
                c = QColor(220, 200, 80)
            else:
                c = QColor(220, 100, 100)
            qp.setBrush(QBrush(c))
            qp.drawRoundedRect(bar_x, bar_y, fill_w, bar_h, 2, 2)
            qp.setPen(QPen(Qt.black, 1))
            qp.setFont(QFont("Microsoft YaHei", int(7 * s)))
            qp.drawText(bar_x + bar_w + int(4*s), bar_y + int(4*s), label)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    pet = DesktopPet()
    sys.exit(app.exec_())

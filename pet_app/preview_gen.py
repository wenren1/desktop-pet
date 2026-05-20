"""Generate 4 humanoid skin preview images — one per design option."""
import os
from PySide6.QtGui import QImage, QPainter, QColor, QPen, QBrush, QRadialGradient, QLinearGradient
from PySide6.QtCore import Qt, QPoint, QPointF

SKINS_DIR = os.path.join(os.path.dirname(__file__), "skins")
FRAME_W, FRAME_H = 128, 128


def _draw_a(p: QPainter):
    """方案A: 日系少年"""
    p.setRenderHint(QPainter.Antialiasing)
    cx, cy = 64, 64
    skin = QColor(255, 228, 205)
    hair = QColor(70, 50, 35)
    shirt = QColor(245, 248, 252)
    tie = QColor(40, 50, 100)
    pants = QColor(55, 55, 70)
    dark = QColor(40, 35, 25)

    # Body - shirt
    p.setBrush(QBrush(shirt))
    p.setPen(QPen(dark, 2))
    p.drawRoundedRect(cx - 16, cy - 2, 32, 34, 8, 8)

    # Tie
    p.setBrush(QBrush(tie))
    p.setPen(QPen(tie.darker(120), 1.5))
    tie_pts = [QPoint(cx - 3, cy), QPoint(cx + 3, cy), QPoint(cx + 4, cy + 16), QPoint(cx, cy + 22), QPoint(cx - 4, cy + 16)]
    p.drawPolygon(tie_pts)

    # Collar
    p.setPen(QPen(tie, 2))
    p.drawLine(cx - 10, cy - 2, cx, cy + 4)
    p.drawLine(cx + 10, cy - 2, cx, cy + 4)

    # Pants
    p.setBrush(QBrush(pants))
    p.setPen(QPen(dark, 2))
    p.drawRect(cx - 14, cy + 30, 12, 20)
    p.drawRect(cx + 2, cy + 30, 12, 20)

    # Head
    p.setBrush(QBrush(skin))
    p.setPen(QPen(dark, 2))
    p.drawEllipse(QPoint(cx, cy - 26), 18, 20)
    p.drawEllipse(QPoint(cx, cy - 20), 16, 18)  # slightly wider lower face

    # Hair
    p.setBrush(QBrush(hair))
    p.setPen(QPen(hair.darker(120), 1.5))
    hair_rect = (cx - 20, cy - 46, 40, 44)
    p.drawChord(*hair_rect, 70 * 16, 40 * 16)

    # Bangs
    bangs = [QPoint(cx - 18, cy - 38), QPoint(cx - 12, cy - 44), QPoint(cx - 4, cy - 46),
             QPoint(cx + 4, cy - 46), QPoint(cx + 12, cy - 44), QPoint(cx + 18, cy - 38),
             QPoint(cx + 16, cy - 30), QPoint(cx + 8, cy - 28), QPoint(cx, cy - 26),
             QPoint(cx - 8, cy - 28), QPoint(cx - 16, cy - 30)]
    p.drawPolygon(bangs)

    # Eyes
    for ex in [-7, 7]:
        p.setBrush(QBrush(Qt.white))
        p.setPen(QPen(dark, 1.5))
        p.drawEllipse(QPoint(cx + ex, cy - 30), 5, 6)
        p.setBrush(QBrush(QColor(180, 140, 100)))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPoint(cx + ex, cy - 29), 3, 4)
        p.setBrush(QBrush(QColor(30, 30, 30)))
        p.drawEllipse(QPoint(cx + ex + 1, cy - 28), 2, 3)
        p.setBrush(QBrush(Qt.white))
        p.drawEllipse(QPoint(cx + ex + 1, cy - 31), 1, 1)

    # Mouth (gentle smile)
    p.setPen(QPen(dark, 1.5))
    p.setBrush(Qt.NoBrush)
    p.drawArc(cx - 4, cy - 18, 8, 5, 0, -180 * 16)

    # Blush
    p.setBrush(QBrush(QColor(255, 170, 155, 80)))
    p.setPen(Qt.NoPen)
    p.drawEllipse(QPoint(cx - 12, cy - 22), 4, 3)
    p.drawEllipse(QPoint(cx + 12, cy - 22), 4, 3)

    # Arms
    p.setPen(QPen(skin, 5, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(cx - 16, cy + 2, cx - 24, cy + 20)
    p.drawLine(cx + 16, cy + 2, cx + 24, cy + 20)
    # Sleeve cuffs
    p.setPen(QPen(shirt, 7, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(cx - 16, cy + 2, cx - 20, cy + 10)
    p.drawLine(cx + 16, cy + 2, cx + 20, cy + 10)


def _draw_b(p: QPainter):
    """方案B: 韩系欧巴"""
    p.setRenderHint(QPainter.Antialiasing)
    cx, cy = 64, 64
    skin = QColor(255, 215, 185)
    hair = QColor(140, 110, 75)
    hoodie = QColor(230, 218, 200)
    jeans = QColor(140, 175, 210)
    dark = QColor(50, 40, 30)

    # Body - oversized hoodie
    p.setBrush(QBrush(hoodie))
    p.setPen(QPen(dark, 2))
    p.drawRoundedRect(cx - 18, cy - 2, 36, 36, 12, 12)

    # Hoodie pocket
    p.setPen(QPen(hoodie.darker(115), 2))
    p.drawRoundedRect(cx - 10, cy + 10, 20, 10, 5, 5)

    # Drawstrings
    p.setPen(QPen(QColor(200, 190, 170), 2))
    p.drawLine(cx - 2, cy - 2, cx - 6, cy + 12)
    p.drawLine(cx + 2, cy - 2, cx + 6, cy + 10)

    # Jeans
    p.setBrush(QBrush(jeans))
    p.setPen(QPen(jeans.darker(120), 2))
    p.drawRect(cx - 15, cy + 32, 13, 22)
    p.drawRect(cx + 2, cy + 32, 13, 22)

    # Head (oval, refined jaw)
    p.setBrush(QBrush(skin))
    p.setPen(QPen(dark, 2))
    head_pts = []
    for a in range(0, 360, 10):
        r = 19 if 60 < a < 120 else 17
        r = 17 if 240 < a < 300 else r
        head_pts.append(QPoint(cx + int(17 * __import__('math').cos(a * 3.14159 / 180)), cy - 24 + int(r * __import__('math').sin(a * 3.14159 / 180))))
    p.drawPolygon(head_pts)

    # Simplified head
    p.drawEllipse(QPoint(cx, cy - 24), 16, 19)

    # Hair - wavy middle part
    p.setBrush(QBrush(hair))
    p.setPen(QPen(hair.darker(110), 1.5))
    # Left wave
    p.drawChord(cx - 20, cy - 44, 22, 28, 20 * 16, 130 * 16)
    # Right wave
    p.drawChord(cx - 2, cy - 44, 22, 28, 30 * 16, 130 * 16)

    # Eyes (long, narrow)
    for ex in [-7, 7]:
        p.setBrush(QBrush(Qt.white))
        p.setPen(QPen(dark, 1.5))
        p.drawEllipse(QPoint(cx + ex, cy - 29), 5, 4)
        p.setBrush(QBrush(QColor(60, 60, 60)))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPoint(cx + ex, cy - 28), 3, 3)
        p.setBrush(QBrush(Qt.white))
        p.drawEllipse(QPoint(cx + ex + 1, cy - 30), 1, 1)

    # Eyebrows (straight)
    p.setPen(QPen(hair.darker(110), 2, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(cx - 11, cy - 34, cx - 3, cy - 34)
    p.drawLine(cx + 3, cy - 34, cx + 11, cy - 34)

    # Mouth
    p.setPen(QPen(dark, 1.5))
    p.setBrush(Qt.NoBrush)
    p.drawLine(cx - 3, cy - 16, cx + 3, cy - 16)


def _draw_c(p: QPainter):
    """方案C: 机能少年"""
    p.setRenderHint(QPainter.Antialiasing)
    cx, cy = 64, 64
    skin = QColor(235, 225, 220)
    hair_silver = QColor(200, 200, 210)
    hair_blue = QColor(80, 160, 240)
    jacket = QColor(30, 32, 38)
    neon = QColor(100, 255, 100)
    pants = QColor(40, 42, 48)
    dark = QColor(20, 20, 25)

    # Body - tech jacket
    p.setBrush(QBrush(jacket))
    p.setPen(QPen(dark, 2))
    p.drawRoundedRect(cx - 17, cy - 2, 34, 36, 8, 8)

    # Neon trim
    p.setPen(QPen(neon, 2))
    p.drawLine(cx - 17, cy + 4, cx + 17, cy + 4)
    p.drawLine(cx - 17, cy + 12, cx + 17, cy + 12)

    # Neck ring
    p.setBrush(QBrush(QColor(60, 62, 68)))
    p.setPen(QPen(neon, 2))
    p.drawRoundedRect(cx - 5, cy - 6, 10, 8, 3, 3)

    # Pants
    p.setBrush(QBrush(pants))
    p.setPen(QPen(dark, 2))
    p.drawRect(cx - 14, cy + 32, 13, 20)
    p.drawRect(cx + 1, cy + 32, 13, 20)

    # Head (angular)
    p.setBrush(QBrush(skin))
    p.setPen(QPen(dark, 2))
    face_pts = [QPoint(cx, cy - 42), QPoint(cx + 12, cy - 34), QPoint(cx + 16, cy - 20),
                QPoint(cx + 14, cy - 6), QPoint(cx + 8, cy - 2), QPoint(cx, cy),
                QPoint(cx - 8, cy - 2), QPoint(cx - 14, cy - 6), QPoint(cx - 16, cy - 20),
                QPoint(cx - 12, cy - 34)]
    p.drawPolygon(face_pts)

    # Hair - silver with blue streak
    p.setBrush(QBrush(hair_silver))
    p.setPen(QPen(hair_silver.darker(110), 1.5))
    p.drawChord(cx - 19, cy - 46, 38, 32, 50 * 16, 80 * 16)

    # Blue streak
    p.setBrush(QBrush(hair_blue))
    p.setPen(QPen(hair_blue.darker(110), 1.5))
    p.drawChord(cx - 4, cy - 48, 14, 24, 20 * 16, 140 * 16)

    # Heterochromia eyes
    for ex, color in [(-7, QColor(80, 180, 240)), (7, QColor(255, 140, 50))]:
        p.setBrush(QBrush(Qt.white))
        p.setPen(QPen(dark, 1.5))
        p.drawEllipse(QPoint(cx + ex, cy - 24), 6, 5)
        p.setBrush(QBrush(color))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPoint(cx + ex, cy - 23), 4, 4)
        p.setBrush(QBrush(Qt.white))
        p.drawEllipse(QPoint(cx + ex + 1, cy - 26), 2, 1)

    # Mouth
    p.setPen(QPen(dark, 2))
    p.setBrush(Qt.NoBrush)
    p.drawLine(cx - 4, cy - 10, cx + 4, cy - 10)


def _draw_d(p: QPainter):
    """方案D: Q版萌系"""
    p.setRenderHint(QPainter.Antialiasing)
    cx, cy = 64, 64
    skin = QColor(255, 235, 220)
    hood = QColor(140, 200, 140)  # dinosaur green
    hood_light = QColor(180, 230, 170)
    dark = QColor(50, 35, 25)
    pink = QColor(255, 160, 155)

    # Body - dinosaur onesie (round and chubby)
    p.setBrush(QBrush(hood))
    p.setPen(QPen(dark, 2))
    p.drawRoundedRect(cx - 22, cy, 44, 34, 16, 16)

    # Belly patch
    p.setBrush(QBrush(hood_light))
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(cx - 10, cy + 6, 20, 18, 8, 8)

    # Dino tail
    p.setPen(QPen(hood, 8, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(cx + 20, cy + 16, cx + 30, cy + 8)

    # Head (big, round, 大头)
    head_cx, head_cy = cx, cy - 18
    head_r = 22
    p.setBrush(QBrush(skin))
    p.setPen(QPen(dark, 2))
    p.drawEllipse(QPoint(head_cx, head_cy), head_r, head_r)

    # Hair tuft (呆毛)
    p.setPen(QPen(hair := QColor(70, 55, 40), 3, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(head_cx, head_cy - head_r, head_cx - 2, head_cy - head_r - 10)
    p.drawLine(head_cx - 2, head_cy - head_r - 10, head_cx + 4, head_cy - head_r - 16)

    # Hair
    p.setBrush(QBrush(hair))
    p.setPen(QPen(hair.darker(110), 1.5))
    p.drawChord(head_cx - 22, head_cy - 24, 44, 30, 70 * 16, 40 * 16)

    # Eyes (huge, sparkly)
    for ex in [-9, 9]:
        p.setBrush(QBrush(Qt.white))
        p.setPen(QPen(dark, 1.5))
        p.drawEllipse(QPoint(head_cx + ex, head_cy - 4), 9, 10)
        p.setBrush(QBrush(QColor(70, 140, 200)))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPoint(head_cx + ex, head_cy - 3), 7, 8)
        p.setBrush(QBrush(QColor(20, 20, 30)))
        p.drawEllipse(QPoint(head_cx + ex + 1, head_cy - 2), 4, 5)
        # Big sparkle
        p.setBrush(QBrush(Qt.white))
        p.drawEllipse(QPoint(head_cx + ex + 3, head_cy - 6), 3, 3)
        p.drawEllipse(QPoint(head_cx + ex - 1, head_cy - 3), 1.5, 1.5)

    # Blush
    p.setBrush(QBrush(QColor(255, 160, 150, 120)))
    p.setPen(Qt.NoPen)
    p.drawEllipse(QPoint(head_cx - 14, head_cy + 6), 6, 4)
    p.drawEllipse(QPoint(head_cx + 14, head_cy + 6), 6, 4)

    # Mouth (tiny happy)
    p.setPen(QPen(dark, 2))
    p.setBrush(Qt.NoBrush)
    p.drawArc(head_cx - 4, head_cy + 2, 8, 5, 0, -180 * 16)

    # Dino hood spikes
    p.setPen(QPen(hood.darker(115), 5, Qt.SolidLine, Qt.RoundCap))
    for i, dx in enumerate([-14, -6, 2, 10]):
        sx = head_cx + dx
        sy = head_cy - head_r + 2
        p.drawLine(sx, sy, sx, sy - 6 - i * 2)


PREVIEWS = {"A_日系少年": _draw_a, "B_韩系欧巴": _draw_b, "C_机能少年": _draw_c, "D_Q版萌系": _draw_d}


def main():
    preview_dir = os.path.join(os.path.dirname(__file__), "previews")
    os.makedirs(preview_dir, exist_ok=True)

    for name, fn in PREVIEWS.items():
        img = QImage(FRAME_W, FRAME_H, QImage.Format_ARGB32_Premultiplied)
        img.fill(Qt.transparent)
        p = QPainter(img)
        fn(p)
        p.end()
        path = os.path.join(preview_dir, f"{name}.png")
        img.save(path, "PNG")
        print(f"Generated: {path}")


if __name__ == "__main__":
    main()

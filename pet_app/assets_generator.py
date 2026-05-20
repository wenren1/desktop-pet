"""
assets_generator.py -- Generate sprite sheets using QPainter.
MIT License. 6 skin presets: humanoid, cat, ghost, pig, dog, sunflower.

Usage: python assets_generator.py [skin_name]
       python assets_generator.py --all
"""
import os
import sys
import math

from PySide6.QtGui import QImage, QPainter, QColor, QPen, QBrush, QLinearGradient, QRadialGradient
from PySide6.QtCore import Qt, QPoint, QRect, QPointF

SKINS_DIR = os.path.join(os.path.dirname(__file__), "skins")
FRAME_W, FRAME_H = 128, 128
FRAMES = {"idle": 8, "walk": 6, "click": 4, "special": 4}

# ═══════════════════════════════════════════════════════════════
# Easing utility
# ═══════════════════════════════════════════════════════════════
def _ease_in_out(t: float) -> float:
    return t * t * (3 - 2 * t)

def _bounce(t: float) -> float:
    if t < 0.5:
        return t * 2
    return 1 - abs(math.sin((t - 0.5) * 6)) * (1 - t)


# ═══════════════════════════════════════════════════════════════
# Preset: Humanoid (chibi stylish teen)
# ═══════════════════════════════════════════════════════════════
def _draw_humanoid(painter: QPainter, state: str, frame: int):
    painter.setRenderHint(QPainter.Antialiasing)
    cx, cy = FRAME_W // 2, FRAME_H // 2

    skin_color = QColor(255, 213, 184)
    skin_dark = skin_color.darker(115)
    hair_color = QColor(60, 45, 35)
    hoodie_color = QColor(91, 141, 239)
    hoodie_dark = hoodie_color.darker(120)
    pants_color = QColor(55, 55, 70)
    shoe_color = QColor(40, 40, 45)
    white = QColor(255, 255, 255)
    black = QColor(30, 30, 30)
    blush = QColor(255, 170, 160)

    t = frame / max(FRAMES.get(state, 1) - 1, 1)

    # State-specific offsets
    bob_y = 0
    arm_rot_l = 0.0
    arm_rot_r = 0.0
    leg_rot_l = 0.0
    leg_rot_r = 0.0
    squash = 1.0
    stretch_x = 1.0
    blink = False

    if state == "idle":
        bob_y = int(math.sin(frame * math.pi / 4) * 3)
        blink = (frame == 3 or frame == 7)
        if frame in (1, 5):
            arm_rot_l = -0.05
            arm_rot_r = 0.05

    elif state == "walk":
        phase = frame / 6.0 * math.pi * 2
        bob_y = int(math.sin(phase * 2) * 5)
        arm_rot_l = math.sin(phase) * 0.4
        arm_rot_r = math.sin(phase + math.pi) * 0.4
        leg_rot_l = math.sin(phase + math.pi) * 0.35
        leg_rot_r = math.sin(phase) * 0.35

    elif state == "click":
        if frame == 0:
            squash, stretch_x = 0.85, 1.15
        elif frame == 1:
            squash, stretch_x = 1.15, 0.88
        elif frame == 2:
            squash, stretch_x = 0.95, 1.05
            blink = True
        else:
            squash, stretch_x = 1.0, 1.0

    elif state == "special":
        if frame == 0:
            bob_y = -6
            squash, stretch_x = 0.9, 1.1
        elif frame == 1:
            bob_y = -18
            arm_rot_l = -0.6
            arm_rot_r = 0.6
        elif frame == 2:
            bob_y = -8
            arm_rot_l = -0.3
            arm_rot_r = 0.3
        else:
            bob_y = 2
            squash, stretch_x = 1.1, 0.9

    # Apply squash & stretch
    def _tx(xx): return cx + int((xx - cx) * stretch_x)
    def _ty(yy): return cy + int((yy - cy) * squash) + bob_y

    # ── Body / Hoodie ──
    body_top = cy - 18
    body_btm = cy + 26
    body_l, body_r = cx - 18, cx + 18
    hoodie_path = [
        QPoint(_tx(body_l + 2), _ty(body_top + 4)),
        QPoint(_tx(body_l), _ty(body_top + 10)),
        QPoint(_tx(body_l + 3), _ty(body_btm - 2)),
        QPoint(_tx(body_l + 6), _ty(body_btm)),
        QPoint(_tx(body_r - 6), _ty(body_btm)),
        QPoint(_tx(body_r - 3), _ty(body_btm - 2)),
        QPoint(_tx(body_r), _ty(body_top + 10)),
        QPoint(_tx(body_r - 2), _ty(body_top + 4)),
    ]
    painter.setBrush(QBrush(hoodie_color))
    painter.setPen(QPen(hoodie_dark, 2))
    painter.drawPolygon(hoodie_path)

    # Hoodie center line + pocket
    painter.setPen(QPen(hoodie_dark, 1.5))
    painter.drawLine(_tx(cx), _ty(body_top + 10), _tx(cx), _ty(body_btm - 2))
    pocket_y = _ty(cy + 6)
    painter.drawArc(QRect(_tx(cx - 10), pocket_y, 20, 14), 0, -180 * 16)

    # Drawstrings
    painter.setPen(QPen(QColor(255, 107, 107), 2))
    painter.drawLine(_tx(cx - 3), _ty(body_top + 6), _tx(cx - 7), _ty(body_top + 18))
    painter.drawLine(_tx(cx + 3), _ty(body_top + 6), _tx(cx + 7), _ty(body_top + 16))

    # ── Legs / Pants ──
    painter.setPen(QPen(pants_color.darker(110), 2.5, Qt.SolidLine, Qt.RoundCap))
    for side, leg_angle in [(-1, leg_rot_l), (1, leg_rot_r)]:
        hip_x = _tx(cx + side * 7)
        hip_y = _ty(body_btm)
        knee_x = hip_x + int(math.sin(leg_angle) * 14)
        knee_y = hip_y + 14
        ank_x = knee_x + int(math.sin(leg_angle * 0.7) * 10)
        ank_y = knee_y + 14
        painter.drawLine(hip_x, hip_y, knee_x, knee_y)
        painter.drawLine(knee_x, knee_y, ank_x, ank_y)

        # Shoe
        painter.setPen(QPen(shoe_color, 3, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(ank_x, ank_y, ank_x + side * 5, ank_y + 4)

    # ── Arms ──
    for side, arm_angle in [(-1, arm_rot_l), (1, arm_rot_r)]:
        shld_x = _tx(cx + side * 16)
        shld_y = _ty(body_top + 10)
        elbow_x = shld_x + int(math.sin(arm_angle) * 18)
        elbow_y = shld_y + 14 + int((1 - math.cos(arm_angle)) * 6)
        hand_x = elbow_x + int(math.sin(arm_angle * 1.2) * 14)
        hand_y = elbow_y + 10

        # Sleeve
        painter.setPen(QPen(hoodie_color.lighter(105), 7, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(shld_x, shld_y, elbow_x, elbow_y)
        # Forearm
        painter.setPen(QPen(skin_color, 5, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(elbow_x, elbow_y, hand_x, hand_y)
        # Hand
        painter.setBrush(QBrush(skin_color))
        painter.setPen(QPen(skin_dark, 1.5))
        painter.drawEllipse(QPoint(hand_x, hand_y), 5, 5)

    # ── Head ──
    head_cx = _tx(cx)
    head_cy = _ty(cy - 28)
    head_r = 18

    # Neck
    painter.setBrush(QBrush(skin_color))
    painter.setPen(QPen(skin_dark, 1.5))
    painter.drawRect(QRect(head_cx - 5, head_cy + head_r - 2, 10, 8))

    # Face
    painter.setBrush(QBrush(skin_color))
    painter.setPen(QPen(skin_dark, 2))
    painter.drawEllipse(QPoint(head_cx, head_cy), head_r, head_r)

    # Hair (back)
    painter.setBrush(QBrush(hair_color))
    painter.setPen(QPen(hair_color.darker(110), 1.5))
    hair_rect = QRect(head_cx - head_r - 2, head_cy - head_r - 2, head_r * 2 + 4, head_r * 2 + 6)
    painter.drawChord(hair_rect, 70 * 16, 40 * 16)

    # Bangs
    bangs = [
        QPoint(head_cx - head_r + 2, head_cy - head_r + 6),
        QPoint(head_cx - 10, head_cy - head_r - 2),
        QPoint(head_cx, head_cy - head_r - 4),
        QPoint(head_cx + 10, head_cy - head_r - 2),
        QPoint(head_cx + head_r - 2, head_cy - head_r + 6),
        QPoint(head_cx + head_r, head_cy - 2),
        QPoint(head_cx + head_r - 3, head_cy + 6),
        QPoint(head_cx + 6, head_cy + 4),
        QPoint(head_cx - 6, head_cy + 4),
        QPoint(head_cx - head_r + 3, head_cy + 6),
    ]
    painter.drawPolygon(bangs)

    # Eyebrows
    painter.setPen(QPen(hair_color, 2, Qt.SolidLine, Qt.RoundCap))
    for ex in [-7, 7]:
        painter.drawLine(head_cx + ex - 4, head_cy - 7,
                         head_cx + ex + 4, head_cy - (8 if state == "special" else 5))

    # Eyes
    if blink:
        painter.setPen(QPen(skin_dark, 2))
        painter.drawLine(head_cx - 9, head_cy - 2, head_cx - 3, head_cy - 2)
        painter.drawLine(head_cx + 3, head_cy - 2, head_cx + 9, head_cy - 2)
    else:
        for ex in [-7, 7]:
            painter.setBrush(QBrush(white))
            painter.setPen(QPen(black, 1.5))
            painter.drawEllipse(QPoint(head_cx + ex, head_cy - 2), 6, 7)
            eye_open = 0 if state == "special" else 0
            painter.setBrush(QBrush(QColor(60, 120, 200)))
            painter.drawEllipse(QPoint(head_cx + ex + 1, head_cy - 1), 3, 4)
            painter.setBrush(QBrush(black))
            painter.drawEllipse(QPoint(head_cx + ex + 1, head_cy - 1), 2, 2)
            painter.setBrush(QBrush(white))
            painter.drawEllipse(QPoint(head_cx + ex + 2, head_cy - 2), 1, 1)

    # Blush
    painter.setBrush(QBrush(QColor(255, 170, 160, 100)))
    painter.setPen(Qt.NoPen)
    painter.drawEllipse(QPoint(head_cx - 11, head_cy + 4), 5, 3)
    painter.drawEllipse(QPoint(head_cx + 11, head_cy + 4), 5, 3)

    # Mouth
    mouth_y = head_cy + 7
    painter.setPen(QPen(black, 1.5))
    painter.setBrush(Qt.NoBrush)
    if state == "click" and frame in (0, 1):
        painter.setBrush(QBrush(QColor(60, 30, 30)))
        painter.drawEllipse(QPoint(head_cx, mouth_y + 2), 5, 5)
    elif state == "special":
        painter.drawArc(head_cx - 6, mouth_y - 3, 12, 8, 0, -180 * 16)
    else:
        painter.drawArc(head_cx - 4, mouth_y, 8, 5, 0, -180 * 16)


# ═══════════════════════════════════════════════════════════════
# Preset: Cat (fluffy orange tabby with detail)
# ═══════════════════════════════════════════════════════════════
def _draw_cat(painter: QPainter, state: str, frame: int):
    painter.setRenderHint(QPainter.Antialiasing)
    cx, cy = FRAME_W // 2, FRAME_H // 2

    orange = QColor(255, 160, 60)
    orange_light = QColor(255, 195, 120)
    cream = QColor(255, 225, 195)
    dark = QColor(100, 50, 15)
    eye_green = QColor(80, 200, 120)
    pink = QColor(255, 140, 140)

    t = frame / max(FRAMES.get(state, 1) - 1, 1)
    bob_y = 0
    squash = 1.0
    blink = False
    tail_swing = 0

    if state == "idle":
        bob_y = int(math.sin(frame * math.pi / 4) * 2)
        blink = (frame == 3 or frame == 7)
        tail_swing = int(math.sin(frame * 1.2) * 10)

    elif state == "walk":
        bob_y = int(math.sin(frame * 2 * math.pi / 6) * 4)
        tail_swing = int(math.sin(frame * 2 * math.pi / 6) * 18)

    elif state == "click":
        if frame == 0:
            squash = 0.8
            tail_swing = 20
        elif frame == 1:
            squash = 1.2
            tail_swing = -15
        elif frame == 2:
            squash = 0.9
            blink = True
        else:
            squash = 1.0

    elif state == "special":
        if frame == 0:
            bob_y = -10
        elif frame == 1:
            bob_y = -20
        elif frame == 2:
            bob_y = -6
        else:
            bob_y = 4

    def _tx(xx): return cx + int((xx - cx))
    def _ty(yy): return cy + int((yy - cy) * squash) + bob_y

    # ── Tail (behind body) ──
    painter.setPen(QPen(orange.darker(110), 8, Qt.SolidLine, Qt.RoundCap))
    tail_base_y = cy + 12
    tail_path = [
        QPoint(cx + 14, tail_base_y),
        QPoint(cx + 28 + tail_swing, tail_base_y - 6),
        QPoint(cx + 36 + tail_swing, tail_base_y - 22),
        QPoint(cx + 38 + int(tail_swing * 0.7), tail_base_y - 34),
    ]
    painter.drawPolyline(tail_path)
    # Tail tip (lighter)
    painter.setPen(QPen(cream, 6, Qt.SolidLine, Qt.RoundCap))
    painter.drawLine(tail_path[-2].x(), tail_path[-2].y(), tail_path[-1].x(), tail_path[-1].y())

    # ── Body ──
    body_l, body_r = cx - 22, cx + 22
    body_t, body_b = cy - 4, cy + 26
    painter.setBrush(QBrush(orange))
    painter.setPen(QPen(dark, 2))
    body_rect = QRect(_tx(body_l), _ty(body_t), body_r - body_l, body_b - body_t)
    painter.drawRoundedRect(body_rect, 16, 16)

    # Belly fluff
    painter.setBrush(QBrush(cream))
    painter.setPen(Qt.NoPen)
    belly_rect = QRect(_tx(cx - 12), _ty(cy + 4), 24, 20)
    painter.drawRoundedRect(belly_rect, 8, 8)

    # Tabby stripes on body
    painter.setPen(QPen(orange.darker(125), 2.5))
    for i in range(3):
        sx = cx - 14 + i * 14
        sy = _ty(cy - 2)
        painter.drawLine(sx, sy, sx + 6, sy + 14)

    # ── Head ──
    head_cx = _tx(cx)
    head_cy = _ty(cy - 22)
    head_r = 20

    # Fluffy cheek fur (jagged outline)
    painter.setBrush(QBrush(orange))
    painter.setPen(QPen(dark, 2))
    fluff_pts = []
    for a in range(0, 360, 15):
        r = head_r + int(math.sin(a * 5 * math.pi / 180) * 3)
        rad = a * math.pi / 180
        fluff_pts.append(QPoint(head_cx + int(math.cos(rad) * r), head_cy + int(math.sin(rad) * r)))
    painter.drawPolygon(fluff_pts)

    # Lighter muzzle area
    painter.setBrush(QBrush(cream))
    painter.setPen(Qt.NoPen)
    painter.drawEllipse(QPoint(head_cx, head_cy + 4), 10, 8)

    # Tabby M on forehead
    painter.setPen(QPen(dark, 2, Qt.SolidLine, Qt.RoundCap))
    painter.drawLine(head_cx - 6, head_cy - 8, head_cx - 2, head_cy - 2)
    painter.drawLine(head_cx - 2, head_cy - 2, head_cx, head_cy - 6)
    painter.drawLine(head_cx, head_cy - 6, head_cx + 2, head_cy - 2)
    painter.drawLine(head_cx + 2, head_cy - 2, head_cx + 6, head_cy - 8)

    # Ears (3-layer)
    for ear_dx in [-13, 13]:
        ear_tip = QPoint(head_cx + ear_dx, head_cy - head_r + 2)
        ear_outer = [
            ear_tip,
            QPoint(ear_tip.x() - 9, ear_tip.y() + 14),
            QPoint(ear_tip.x() + 9, ear_tip.y() + 14),
        ]
        painter.setBrush(QBrush(orange))
        painter.setPen(QPen(dark, 2))
        painter.drawPolygon(ear_outer)
        # Inner pink
        ear_inner = [
            QPoint(ear_tip.x(), ear_tip.y() + 2),
            QPoint(ear_tip.x() - 5, ear_tip.y() + 12),
            QPoint(ear_tip.x() + 5, ear_tip.y() + 12),
        ]
        painter.setBrush(QBrush(pink))
        painter.setPen(Qt.NoPen)
        painter.drawPolygon(ear_inner)

    # Eyes
    if blink:
        painter.setPen(QPen(dark, 2.5))
        painter.drawLine(head_cx - 10, head_cy - 3, head_cx - 3, head_cy - 3)
        painter.drawLine(head_cx + 3, head_cy - 3, head_cx + 10, head_cy - 3)
    else:
        for ex in [-7, 7]:
            painter.setBrush(QBrush(Qt.white))
            painter.setPen(QPen(dark, 1.5))
            painter.drawEllipse(QPoint(head_cx + ex, head_cy - 3), 7, 8)
            painter.setBrush(QBrush(eye_green))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPoint(head_cx + ex, head_cy - 2), 5, 6)
            painter.setBrush(QBrush(black := QColor(20, 20, 20)))
            painter.drawEllipse(QPoint(head_cx + ex + 1, head_cy - 1), 3, 5)
            painter.setBrush(QBrush(Qt.white))
            painter.drawEllipse(QPoint(head_cx + ex + 2, head_cy - 3), 2, 1.5)

    # Nose
    painter.setBrush(QBrush(pink.darker(110)))
    painter.setPen(QPen(dark, 1))
    painter.drawEllipse(QPoint(head_cx, head_cy + 4), 3, 2)

    # Mouth
    mouth_y = head_cy + 8
    painter.setPen(QPen(dark, 1.5))
    if state == "click" and frame < 2:
        painter.drawEllipse(QRect(head_cx - 6, mouth_y, 12, 5))
    else:
        painter.drawArc(head_cx - 6, mouth_y - 2, 6, 5, 0, -180 * 16)
        painter.drawArc(head_cx, mouth_y - 2, 6, 5, 0, -180 * 16)

    # Whiskers
    painter.setPen(QPen(dark, 1.2, Qt.SolidLine, Qt.RoundCap))
    for side in [-1, 1]:
        wx = head_cx + side * 14
        wy = head_cy + 5
        for woff in [-4, 0, 4]:
            painter.drawLine(wx, wy + woff, wx + side * 16, wy + woff + side * 4)

    # ── Paws ──
    paw_swing = int(math.sin(frame * 2 * math.pi / 6) * 6) if state == "walk" else 0
    for paw_dx in [-13, 13]:
        px = _tx(cx + paw_dx)
        py = _ty(cy + 24) + (paw_swing if paw_dx > 0 else -paw_swing)
        painter.setBrush(QBrush(cream))
        painter.setPen(QPen(dark, 1.5))
        painter.drawRoundedRect(QRect(px - 6, py, 12, 8), 4, 4)
        # Toe beans
        painter.setPen(QPen(pink, 1))
        for tb in [-2, 0, 2]:
            painter.drawEllipse(QPoint(px + tb, py + 5), 1.5, 1.5)


# ═══════════════════════════════════════════════════════════════
# Preset: Dog (Shiba Inu puppy)
# ═══════════════════════════════════════════════════════════════
def _draw_dog(painter: QPainter, state: str, frame: int):
    painter.setRenderHint(QPainter.Antialiasing)
    cx, cy = FRAME_W // 2, FRAME_H // 2

    orange = QColor(245, 166, 35)
    cream = QColor(255, 245, 230)
    dark = QColor(60, 35, 15)
    pink = QColor(255, 150, 140)
    nose_color = QColor(30, 30, 30)
    tongue_color = QColor(255, 120, 130)

    t = frame / max(FRAMES.get(state, 1) - 1, 1)
    bob_y = 0
    squash = 1.0
    blink = False
    tail_wag = 0

    if state == "idle":
        bob_y = int(math.sin(frame * math.pi / 4) * 2)
        blink = (frame == 2 or frame == 6)
        tail_wag = int(math.sin(frame * 2.5) * 12)

    elif state == "walk":
        bob_y = int(math.sin(frame * 2 * math.pi / 6) * 4)
        tail_wag = int(math.sin(frame * 3 * math.pi / 6) * 16)

    elif state == "click":
        if frame == 0:
            squash = 0.85
        elif frame == 1:
            squash = 1.15
            tail_wag = 20
        elif frame == 2:
            squash = 0.92
            blink = True
        else:
            squash = 1.0

    elif state == "special":
        if frame == 0:
            bob_y = -8
            tail_wag = 25
        elif frame == 1:
            bob_y = -18
        elif frame == 2:
            bob_y = -6
        else:
            bob_y = 4

    def _tx(xx): return cx + int((xx - cx))
    def _ty(yy): return cy + int((yy - cy) * squash) + bob_y

    # ── Curly tail ──
    tail_base_x = cx + 16
    tail_base_y = cy - 2
    painter.setPen(QPen(orange.darker(110), 6, Qt.SolidLine, Qt.RoundCap))
    curl_r = 10
    curl_cx = tail_base_x + tail_wag // 3 + 8
    curl_cy = tail_base_y - 16
    painter.drawArc(QRect(curl_cx - curl_r, curl_cy - curl_r, curl_r * 2, curl_r * 2), 30 * 16, 300 * 16)

    # ── Body ──
    body_rect = QRect(_tx(cx - 20), _ty(cy - 4), 40, 30)
    painter.setBrush(QBrush(orange))
    painter.setPen(QPen(dark, 2))
    painter.drawRoundedRect(body_rect, 15, 15)

    # Belly
    painter.setBrush(QBrush(cream))
    painter.setPen(Qt.NoPen)
    painter.drawRoundedRect(QRect(_tx(cx - 10), _ty(cy + 6), 20, 18), 8, 8)

    # ── Head ──
    head_cx = _tx(cx)
    head_cy = _ty(cy - 20)
    head_r = 19

    # Cheek fur (wider at bottom)
    painter.setBrush(QBrush(orange))
    painter.setPen(QPen(dark, 2))
    cheek_pts = []
    for a in range(0, 360, 12):
        r = head_r
        ang = a * math.pi / 180
        if 80 < a < 100 or 260 < a < 280:
            r += 4
        cheek_pts.append(QPoint(head_cx + int(math.cos(ang) * r), head_cy + int(math.sin(ang) * r)))
    painter.drawPolygon(cheek_pts)

    # Muzzle (cream lower face)
    painter.setBrush(QBrush(cream))
    painter.setPen(QPen(dark, 1.5))
    painter.drawEllipse(QPoint(head_cx, head_cy + 6), 12, 9)

    # Eyebrow dots (shiba trademark)
    painter.setBrush(QBrush(cream))
    painter.setPen(QPen(dark, 1))
    for ex in [-8, 8]:
        painter.drawEllipse(QPoint(head_cx + ex, head_cy - 10), 3, 2)

    # Eyes
    if blink:
        painter.setPen(QPen(dark, 2.5))
        painter.drawLine(head_cx - 10, head_cy - 3, head_cx - 3, head_cy - 3)
        painter.drawLine(head_cx + 3, head_cy - 3, head_cx + 10, head_cy - 3)
    else:
        for ex in [-7, 7]:
            painter.setBrush(QBrush(Qt.white))
            painter.setPen(QPen(dark, 1.5))
            painter.drawEllipse(QPoint(head_cx + ex, head_cy - 3), 5, 6)
            painter.setBrush(QBrush(black := QColor(20, 20, 20)))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPoint(head_cx + ex + 1, head_cy - 2), 3, 4)
            painter.setBrush(QBrush(Qt.white))
            painter.drawEllipse(QPoint(head_cx + ex + 2, head_cy - 4), 1.5, 1.5)

    # Nose
    painter.setBrush(QBrush(nose_color))
    painter.setPen(QPen(dark, 1))
    painter.drawEllipse(QPoint(head_cx, head_cy + 5), 4, 3)

    # Mouth
    mouth_y = head_cy + 10
    painter.setPen(QPen(dark, 1.5))
    if state == "special":
        painter.setBrush(QBrush(tongue_color))
        painter.setPen(QPen(dark, 1.5))
        painter.drawEllipse(QRect(head_cx - 5, mouth_y, 10, 6))
        painter.setBrush(Qt.NoBrush)
    elif state == "click" and frame < 2:
        painter.drawEllipse(QRect(head_cx - 4, mouth_y, 8, 4))
    else:
        painter.drawArc(head_cx - 5, mouth_y, 5, 4, 0, -180 * 16)
        painter.drawArc(head_cx, mouth_y, 5, 4, 0, -180 * 16)

    # Ears (triangles, standing up)
    for ear_dx in [-14, 14]:
        ear_tip_y = head_cy - head_r - 6
        ear_outer = [
            QPoint(head_cx + ear_dx - 8, head_cy - head_r + 4),
            QPoint(head_cx + ear_dx, ear_tip_y),
            QPoint(head_cx + ear_dx + 8, head_cy - head_r + 4),
        ]
        painter.setBrush(QBrush(orange))
        painter.setPen(QPen(dark, 2))
        painter.drawPolygon(ear_outer)
        ear_inner = [
            QPoint(head_cx + ear_dx - 4, head_cy - head_r + 6),
            QPoint(head_cx + ear_dx, ear_tip_y + 3),
            QPoint(head_cx + ear_dx + 4, head_cy - head_r + 6),
        ]
        painter.setBrush(QBrush(cream.lighter(102)))
        painter.setPen(Qt.NoPen)
        painter.drawPolygon(ear_inner)

    # ── Legs ──
    leg_swing = int(math.sin(frame * 2 * math.pi / 6) * 5) if state == "walk" else 0
    for leg_dx, lsw in [(-10, -leg_swing), (10, leg_swing)]:
        lx = _tx(cx + leg_dx)
        ly = _ty(cy + 24) + lsw
        painter.setBrush(QBrush(orange))
        painter.setPen(QPen(dark, 1.5))
        painter.drawRoundedRect(QRect(lx - 5, ly, 10, 10), 4, 4)
        # Paw
        painter.setBrush(QBrush(cream))
        painter.setPen(QPen(dark, 1))
        painter.drawRoundedRect(QRect(lx - 4, ly + 8, 8, 4), 2, 2)
        # Toe bean
        painter.setPen(QPen(pink, 0.5))
        painter.setBrush(QBrush(pink))
        for tb in [-2, 0, 2]:
            painter.drawEllipse(QPoint(lx + tb, ly + 10), 1, 1)


# ═══════════════════════════════════════════════════════════════
# Preset: Sunflower (anthropomorphic flower sprite)
# ═══════════════════════════════════════════════════════════════
def _draw_sunflower(painter: QPainter, state: str, frame: int):
    painter.setRenderHint(QPainter.Antialiasing)
    cx, cy = FRAME_W // 2, FRAME_H // 2

    petal_yellow = QColor(255, 215, 0)
    petal_orange = QColor(255, 180, 30)
    disc_brown = QColor(139, 90, 43)
    disc_dark = QColor(100, 60, 25)
    leaf_green = QColor(34, 139, 34)
    leaf_light = QColor(60, 180, 60)
    pot_color = QColor(180, 130, 90)
    pot_dark = QColor(140, 90, 60)
    black = QColor(30, 30, 30)
    white = QColor(255, 255, 255)
    blush = QColor(255, 160, 150)

    t = frame / max(FRAMES.get(state, 1) - 1, 1)
    bob_y = 0
    sway = 0.0
    squash = 1.0
    blink = False
    petal_spread = 1.0

    if state == "idle":
        bob_y = int(math.sin(frame * math.pi / 4) * 2)
        sway = math.sin(frame * math.pi / 6) * 3
        blink = (frame == 3 or frame == 7)

    elif state == "walk":
        bob_y = int(math.sin(frame * 2 * math.pi / 6) * 5)
        sway = math.sin(frame * 2 * math.pi / 6) * 6

    elif state == "click":
        if frame == 0:
            petal_spread = 1.3
            squash = 0.85
        elif frame == 1:
            petal_spread = 0.6
            squash = 1.1
        elif frame == 2:
            petal_spread = 0.8
            blink = True
        else:
            petal_spread = 1.0

    elif state == "special":
        bob_y = -int(math.sin(frame * math.pi / 2) * 14)
        petal_spread = 1.2 if frame in (0, 2) else 1.0
        if frame == 3:
            bob_y = 6

    def _tx(xx): return cx + int((xx - cx))
    def _ty(yy): return cy + int((yy - cy) * squash) + bob_y

    # ── Pot / Stem ──
    stem_top = _ty(cy + 8)
    stem_btm = _ty(cy + 38)
    stem_x = cx + int(sway)
    painter.setPen(QPen(leaf_green, 6, Qt.SolidLine, Qt.RoundCap))
    painter.drawLine(cx, stem_top, stem_x, stem_btm)

    # Pot
    pot_w, pot_h = 22, 24
    pot_x = _tx(cx - pot_w // 2)
    pot_y = _ty(cy + 30)
    pot_grad = QLinearGradient(QPointF(pot_x, pot_y), QPointF(pot_x + pot_w, pot_y))
    pot_grad.setColorAt(0, pot_color.lighter(115))
    pot_grad.setColorAt(0.5, pot_color)
    pot_grad.setColorAt(1, pot_dark)
    painter.setBrush(QBrush(pot_grad))
    painter.setPen(QPen(pot_dark, 2))
    painter.drawRoundedRect(QRect(pot_x, pot_y, pot_w, pot_h), 6, 6)

    # Pot rim
    painter.setBrush(QBrush(pot_color.darker(110)))
    painter.setPen(QPen(pot_dark, 1.5))
    painter.drawRoundedRect(QRect(pot_x - 2, pot_y - 2, pot_w + 4, 8), 3, 3)

    # ── Leaf arms ──
    for side in [-1, 1]:
        leaf_base_x = stem_x + side * 4
        leaf_base_y = stem_top + 12
        leaf_angle = math.sin(frame * 1.5 + (0 if side > 0 else math.pi)) * 15
        leaf_tip_x = leaf_base_x + side * 22
        leaf_tip_y = leaf_base_y - 8 + int(leaf_angle * 0.3)

        painter.setBrush(QBrush(leaf_green))
        painter.setPen(QPen(leaf_green.darker(120), 1.5))
        leaf_path = [
            QPoint(leaf_base_x, leaf_base_y),
            QPoint(leaf_base_x + side * 10, leaf_base_y - 12),
            QPoint(leaf_tip_x, leaf_tip_y),
            QPoint(leaf_tip_x, leaf_tip_y + 6),
            QPoint(leaf_base_x + side * 6, leaf_base_y + 6),
        ]
        painter.drawPolygon(leaf_path)

    # ── Petals ──
    head_cx = _tx(cx)
    head_cy = _ty(cy - 8)
    petal_count = 12
    for i in range(petal_count):
        angle = i * 2 * math.pi / petal_count + math.sin(frame * 0.8) * 0.1
        px = head_cx + int(math.cos(angle) * 16 * petal_spread)
        py = head_cy + int(math.sin(angle) * 16 * petal_spread)

        petal_grad = QRadialGradient(QPointF(px, py), 14)
        petal_grad.setColorAt(0, petal_yellow)
        petal_grad.setColorAt(1, petal_orange)
        painter.setBrush(QBrush(petal_grad))
        painter.setPen(QPen(petal_orange.darker(110), 1.5))
        petal_pts = [
            QPoint(px, py - 10),
            QPoint(px + 3, py - 2),
            QPoint(px + 6, py),
            QPoint(px + 3, py + 3),
            QPoint(px, py + 7),
            QPoint(px - 3, py + 3),
            QPoint(px - 6, py),
            QPoint(px - 3, py - 2),
        ]
        # Rotate each petal
        import math as _m
        cos_a, sin_a = _m.cos(angle), _m.sin(angle)
        rot_pts = []
        for pt in petal_pts:
            rx = px + (pt.x() - px) * cos_a - (pt.y() - py) * sin_a
            ry = py + (pt.x() - px) * sin_a + (pt.y() - py) * cos_a
            rot_pts.append(QPoint(int(rx), int(ry)))
        painter.drawPolygon(rot_pts)

    # ── Face disc ──
    disc_r = 14
    disc_grad = QRadialGradient(QPointF(head_cx, head_cy), disc_r)
    disc_grad.setColorAt(0, disc_brown.lighter(130))
    disc_grad.setColorAt(0.7, disc_brown)
    disc_grad.setColorAt(1, disc_dark)
    painter.setBrush(QBrush(disc_grad))
    painter.setPen(QPen(disc_dark, 2))
    painter.drawEllipse(QPoint(head_cx, head_cy), disc_r, disc_r)

    # Disc cross-hatch texture
    painter.setPen(QPen(QColor(0, 0, 0, 30), 1))
    for i in range(-2, 3):
        painter.drawLine(head_cx - disc_r + 4, head_cy + i * 5, head_cx + disc_r - 4, head_cy + i * 5 + 4)
        painter.drawLine(head_cx - disc_r + 4, head_cy + i * 5 + 4, head_cx + disc_r - 4, head_cy + i * 5)

    # ── Facial features ──
    if blink:
        painter.setPen(QPen(disc_dark, 2))
        painter.drawLine(head_cx - 8, head_cy - 3, head_cx - 1, head_cy - 3)
        painter.drawLine(head_cx + 1, head_cy - 3, head_cx + 8, head_cy - 3)
    else:
        for ex in [-5, 5]:
            painter.setBrush(QBrush(white))
            painter.setPen(QPen(black, 1.5))
            painter.drawEllipse(QPoint(head_cx + ex, head_cy - 3), 4, 5)
            painter.setBrush(QBrush(black))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPoint(head_cx + ex + 1, head_cy - 2), 2, 3)
            painter.setBrush(QBrush(white))
            painter.drawEllipse(QPoint(head_cx + ex + 1, head_cy - 3), 1, 1)

    # Blush
    painter.setBrush(QBrush(QColor(255, 160, 150, 100)))
    painter.setPen(Qt.NoPen)
    painter.drawEllipse(QPoint(head_cx - 9, head_cy + 3), 4, 2.5)
    painter.drawEllipse(QPoint(head_cx + 9, head_cy + 3), 4, 2.5)

    # Mouth
    mouth_y = head_cy + 6
    painter.setPen(QPen(black, 1.5))
    painter.setBrush(Qt.NoBrush)
    if state == "special":
        painter.drawArc(head_cx - 5, mouth_y - 2, 10, 6, 0, -180 * 16)
    elif state == "click" and frame in (0, 1):
        painter.setBrush(QBrush(QColor(40, 20, 20)))
        painter.drawEllipse(QPoint(head_cx, mouth_y + 2), 4, 4)
    else:
        painter.drawArc(head_cx - 3, mouth_y, 6, 4, 0, -180 * 16)


# ═══════════════════════════════════════════════════════════════
# Preset: Ghost (cute floating ghost) — preserved from original
# ═══════════════════════════════════════════════════════════════
def _draw_ghost(painter: QPainter, state: str, frame: int):
    painter.setRenderHint(QPainter.Antialiasing)
    cx, cy = FRAME_W // 2, FRAME_H // 2

    white = QColor(245, 245, 255)
    shadow = QColor(200, 200, 220)
    black = QColor(40, 40, 40)
    blush = QColor(255, 180, 180)

    bob = int(math.sin(frame * 1.2) * 4)
    body_top = cy - 28 + bob
    body_w, body_h = 22, 40

    ghost_path = [
        QPoint(cx, body_top - body_h // 2),
        QPoint(cx + body_w, body_top - body_h // 2 + body_h),
    ]
    for i in range(3):
        bx = cx + body_w - i * 14
        ghost_path.append(QPoint(bx, body_top + body_h // 2 - 5))
        ghost_path.append(QPoint(bx - 7, body_top + body_h // 2 + 8))
    ghost_path.append(QPoint(cx - body_w, body_top + body_h // 2))
    ghost_path.append(QPoint(cx - body_w, body_top - body_h // 2))

    painter.setBrush(QBrush(white))
    painter.setPen(QPen(shadow, 2))
    painter.drawPolygon(ghost_path)

    painter.setBrush(QBrush(blush))
    painter.setPen(Qt.NoPen)
    painter.drawEllipse(QPoint(cx - 12, body_top - body_h // 2 + 8), 5, 4)
    painter.drawEllipse(QPoint(cx + 12, body_top - body_h // 2 + 8), 5, 4)

    for ex in [-7, 7]:
        painter.setBrush(QBrush(black))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPoint(cx + ex, body_top - body_h // 2 + 4), 5, 7)
    painter.setBrush(QBrush(Qt.white))
    painter.drawEllipse(QPoint(cx - 5, body_top - body_h // 2 + 1), 2, 2)
    painter.drawEllipse(QPoint(cx + 9, body_top - body_h // 2 + 1), 2, 2)

    mouth_y = body_top - body_h // 2 + 14
    painter.setPen(QPen(black, 1.5))
    painter.setBrush(Qt.NoBrush)
    if state == "click":
        painter.drawEllipse(QRect(cx - 4, mouth_y, 8, 4))
    elif state == "special":
        painter.drawEllipse(QRect(cx - 5, mouth_y, 10, 6))
        painter.setBrush(QBrush(white))
        painter.setPen(Qt.NoPen)
        painter.drawRect(QRect(cx - 5, mouth_y, 10, 3))
    else:
        painter.drawArc(cx - 4, mouth_y - 2, 8, 4, 0, -180 * 16)

    hand_swing = int(math.sin(frame * 1.8) * 5) if state != "idle" else 0
    painter.setBrush(QBrush(white))
    painter.setPen(QPen(shadow, 1.5))
    painter.drawEllipse(QRect(cx - body_w - 8 + hand_swing, body_top + 2, 10, 10))
    painter.drawEllipse(QRect(cx + body_w - 2 - hand_swing, body_top + 2, 10, 10))


# ═══════════════════════════════════════════════════════════════
# Preset: Pig (pink chubby piglet) — preserved from original
# ═══════════════════════════════════════════════════════════════
def _draw_pig(painter: QPainter, state: str, frame: int):
    painter.setRenderHint(QPainter.Antialiasing)
    cx, cy = FRAME_W // 2, FRAME_H // 2

    pink = QColor(255, 160, 180)
    light_pink = QColor(255, 200, 210)
    dark_pink = QColor(200, 100, 130)
    nose_pink = QColor(255, 130, 150)
    black = QColor(40, 40, 40)

    tail_swing = int(math.sin(frame * 1.5) * 10)
    painter.setPen(QPen(pink.darker(110), 4, Qt.SolidLine, Qt.RoundCap))
    painter.drawArc(cx + 18 + tail_swing, cy - 8 + tail_swing // 2, 16, 16, 0, 270 * 16)

    body_rect = QRect(cx - 24, cy - 6, 48, 34)
    painter.setBrush(QBrush(pink))
    painter.setPen(QPen(dark_pink, 2))
    painter.drawRoundedRect(body_rect, 18, 18)

    painter.setBrush(QBrush(light_pink))
    painter.setPen(Qt.NoPen)
    painter.drawRoundedRect(QRect(cx - 12, cy + 2, 24, 18), 8, 8)

    head_cx, head_cy = cx, cy - 24
    head_r = 18
    painter.setBrush(QBrush(pink))
    painter.setPen(QPen(dark_pink, 2))
    painter.drawEllipse(QPoint(head_cx, head_cy), head_r, head_r)

    for ear_dx in [-12, 12]:
        ear_pts = [
            QPoint(head_cx + ear_dx - 8, head_cy - 14),
            QPoint(head_cx + ear_dx, head_cy - 6 - head_r),
            QPoint(head_cx + ear_dx + 8, head_cy - 14)
        ]
        painter.setBrush(QBrush(pink.darker(110)))
        painter.setPen(QPen(dark_pink, 1.5))
        painter.drawPolygon(ear_pts)

    for ex in [-6, 6]:
        painter.setBrush(QBrush(black))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPoint(head_cx + ex, head_cy - 4), 3, 3)
        painter.setBrush(QBrush(Qt.white))
        painter.drawEllipse(QPoint(head_cx + ex + 1, head_cy - 5), 1.5, 1.5)

    snout_y = head_cy + 3
    painter.setBrush(QBrush(nose_pink))
    painter.setPen(QPen(dark_pink, 1.5))
    painter.drawEllipse(QPoint(head_cx, snout_y), 9, 7)

    painter.setBrush(QBrush(dark_pink.darker(120)))
    painter.setPen(Qt.NoPen)
    painter.drawEllipse(QPoint(head_cx - 3, snout_y), 2, 2)
    painter.drawEllipse(QPoint(head_cx + 3, snout_y), 2, 2)

    mouth_y = snout_y + 6
    painter.setPen(QPen(dark_pink, 1.5))
    painter.setBrush(Qt.NoBrush)
    if state == "click":
        painter.drawEllipse(QRect(cx - 4, mouth_y, 8, 3))
    elif state == "special":
        painter.drawArc(cx - 5, mouth_y - 1, 10, 5, 0, -180 * 16)
    else:
        painter.drawArc(cx - 4, mouth_y, 4, 3, 0, -180 * 16)
        painter.drawArc(cx, mouth_y, 4, 3, 0, -180 * 16)

    foot_swing = int(math.sin(frame * 1.5) * 4) if state == "walk" else 0
    painter.setBrush(QBrush(pink.darker(110)))
    painter.setPen(QPen(dark_pink, 1.5))
    for fx in [-10, 10]:
        painter.drawRoundedRect(QRect(cx + fx - 6, cy + 24 + foot_swing, 12, 8), 4, 4)


PRESETS = {
    "humanoid": _draw_humanoid,
    "default": _draw_humanoid,
    "cat": _draw_cat,
    "dog": _draw_dog,
    "sunflower": _draw_sunflower,
    "ghost": _draw_ghost,
    "pig": _draw_pig,
}


def generate_skin(name: str, draw_fn):
    skin_dir = os.path.join(SKINS_DIR, name)
    os.makedirs(skin_dir, exist_ok=True)

    for state, count in FRAMES.items():
        sheet = QImage(FRAME_W * count, FRAME_H, QImage.Format_ARGB32_Premultiplied)
        sheet.fill(Qt.transparent)

        painter = QPainter(sheet)
        for i in range(count):
            painter.save()
            painter.translate(i * FRAME_W, 0)
            draw_fn(painter, state, i)
            painter.restore()
        painter.end()

        path = os.path.join(skin_dir, f"{state}.png")
        sheet.save(path, "PNG")
        print(f"  [{name}] {state}.png ({count} frames)")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    all_flag = "--all" in sys.argv

    if all_flag:
        targets = list(PRESETS.keys())
    elif not args:
        targets = ["default"]
    else:
        targets = [a for a in args if a in PRESETS]

    print(f"Generating skins: {targets}\n")

    for name in targets:
        draw_fn = PRESETS.get(name)
        if draw_fn is None:
            draw_fn = _draw_humanoid
        generate_skin(name, draw_fn)

    print(f"\nDone. Skins saved to: {SKINS_DIR}")


if __name__ == "__main__":
    main()

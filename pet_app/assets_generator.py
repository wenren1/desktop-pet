"""
assets_generator.py -- Generate placeholder sprite sheets using QPainter.
MIT License. Supports multiple skin presets: humanoid, cat, ghost.

Usage: python assets_generator.py [skin_name]
       python assets_generator.py --all
"""
import os
import sys
import math

from PySide6.QtGui import QImage, QPainter, QColor, QPen, QBrush
from PySide6.QtCore import Qt, QPoint, QRect

SKINS_DIR = os.path.join(os.path.dirname(__file__), "skins")
FRAME_W, FRAME_H = 128, 128
FRAMES = {"idle": 4, "walk": 4, "click": 2, "special": 2}

# ═══════════════════════════════════════════════════════════════
# AI Image Generation Prompts (for custom skin creation)
# ═══════════════════════════════════════════════════════════════
# Sprite sheet format: horizontal strip, 128×128 per frame.
# Transparent background, consistent character design.
# Frame counts: idle=4, walk=4, click=2, special=2.
#
# ── Generic prompt template ──────────────────────────────────
# """
# A cute [character] sprite sheet for a 2D desktop pet.
# Top-down orthographic view, simple geometric flat-art style,
# clean outlines, soft pastel colors, transparent background.
# The sprite sheet is a horizontal strip of [N] frames,
# each frame 128×128 pixels, total image width=[128*N]px height=128px.
# Frames show: [describe each frame's pose variation].
# Consistent lighting and character proportions across all frames.
# """
#
# ── Per-state prompts ────────────────────────────────────────
# idle.png (4 frames): breathing, slight body sway, blinking eyes,
#   subtle ear/tail twitch, relaxed standing pose.
#
# walk.png (4 frames): walk cycle, legs stepping, body bobbing
#   slightly up and down, tail swishing, arms swinging.
#
# click.png (2 frames): frame1=squish/surprised reaction,
#   frame2=bounce back, eyes wide, body compressed then stretched.
#
# special.png (2 frames): happy/excited, sparkle effect,
#   frame1=jump up with arms raised, frame2=land with bounce.
#
# ── AI tool recommendations ──────────────────────────────────
# Midjourney: add "--ar N:1 --no background" (N = frame count)
# DALL-E 3: describe layout explicitly, request transparent PNG
# Stable Diffusion: use ControlNet tile for consistent layout
# ComfyUI: use image grid + tile split node
# ═══════════════════════════════════════════════════════════════

# ═══════════════════════════════════════════════════════════════
# Preset: Cat (orange tabby)
# ═══════════════════════════════════════════════════════════════
def _draw_cat(painter: QPainter, state: str, frame: int):
    painter.setRenderHint(QPainter.Antialiasing)
    cx, cy = FRAME_W // 2, FRAME_H // 2
    orange = QColor(255, 160, 60)
    cream = QColor(255, 220, 180)
    dark = QColor(120, 60, 20)

    # Tail (behind body)
    tail_swing = int(math.sin(frame * 1.5) * 15)
    painter.setPen(QPen(orange, 7, Qt.SolidLine, Qt.RoundCap))
    tail_path = [
        QPoint(cx + 12, cy + 10),
        QPoint(cx + 30 + tail_swing, cy),
        QPoint(cx + 38 + tail_swing, cy - 20)
    ]
    painter.drawPolyline(tail_path)

    # Body
    body_rect = QRect(cx - 22, cy - 2, 44, 32)
    painter.setBrush(QBrush(orange))
    painter.setPen(QPen(dark, 2))
    painter.drawRoundedRect(body_rect, 14, 14)

    # Belly patch
    belly_rect = QRect(cx - 10, cy + 4, 20, 18)
    painter.setBrush(QBrush(cream))
    painter.setPen(Qt.NoPen)
    painter.drawRoundedRect(belly_rect, 8, 8)

    # Head
    head_cx, head_cy = cx, cy - 22
    head_r = 20
    painter.setBrush(QBrush(orange))
    painter.setPen(QPen(dark, 2))
    painter.drawEllipse(QPoint(head_cx, head_cy), head_r, head_r)

    # Ears
    for ear_dx in [-13, 13]:
        ear = QPoint(head_cx + ear_dx, head_cy - 14)
        painter.setBrush(QBrush(orange))
        painter.setPen(QPen(dark, 2))
        pts = [
            QPoint(ear.x() - 8, ear.y() + 6),
            QPoint(ear.x(), ear.y() - 8),
            QPoint(ear.x() + 8, ear.y() + 6)
        ]
        painter.drawPolygon(pts)
        # inner ear
        painter.setBrush(QBrush(cream))
        painter.setPen(Qt.NoPen)
        inner = [
            QPoint(ear.x() - 4, ear.y() + 3),
            QPoint(ear.x(), ear.y() - 4),
            QPoint(ear.x() + 4, ear.y() + 3)
        ]
        painter.drawPolygon(inner)

    # Eyes - big and cute
    for ex in [-7, 7]:
        # white
        painter.setBrush(QBrush(Qt.white))
        painter.setPen(QPen(dark, 1))
        painter.drawEllipse(QPoint(head_cx + ex, head_cy - 4), 7, 8)
        # pupil
        pupil_dx = 2 if ex < 0 else 2
        painter.setBrush(QBrush(QColor(40, 40, 40)))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPoint(head_cx + ex + pupil_dx, head_cy - 3), 4, 5)
        # highlight
        painter.setBrush(QBrush(Qt.white))
        painter.drawEllipse(QPoint(head_cx + ex + 1, head_cy - 6), 2, 2)

    # Nose
    painter.setBrush(QBrush(QColor(255, 150, 150)))
    painter.setPen(QPen(dark, 1))
    painter.drawEllipse(QPoint(head_cx, head_cy + 3), 3, 2)

    # Mouth
    mouth_y = head_cy + 6
    painter.setPen(QPen(dark, 1.5))
    painter.setBrush(Qt.NoBrush)
    if state == "click":
        painter.drawEllipse(QRect(cx - 6, mouth_y, 12, 5))
    else:
        painter.drawArc(cx - 6, mouth_y - 2, 6, 4, 0, -180 * 16)
        painter.drawArc(cx, mouth_y - 2, 6, 4, 0, -180 * 16)

    # Whiskers
    painter.setPen(QPen(dark, 1))
    for side in [-1, 1]:
        wx = head_cx + side * 12
        wy = head_cy + 2
        for woff in [-4, 0, 4]:
            painter.drawLine(QPoint(wx, wy + woff), QPoint(wx + side * 14, wy + woff + side * 4))

    # Paws (front)
    paw_swing = int(math.sin(frame * 1.5) * 6) if state == "walk" else 0
    painter.setBrush(QBrush(cream))
    painter.setPen(QPen(dark, 1.5))
    for paw_dx in [-12, 12]:
        painter.drawRoundedRect(QRect(cx + paw_dx - 5, cy + 26 + paw_swing, 10, 7), 3, 3)


# ═══════════════════════════════════════════════════════════════
# Preset: Ghost (cute floating ghost)
# ═══════════════════════════════════════════════════════════════
def _draw_ghost(painter: QPainter, state: str, frame: int):
    painter.setRenderHint(QPainter.Antialiasing)
    cx, cy = FRAME_W // 2, FRAME_H // 2

    white = QColor(245, 245, 255)
    shadow = QColor(200, 200, 220)
    black = QColor(40, 40, 40)
    blush = QColor(255, 180, 180)

    # Float bob
    bob = int(math.sin(frame * 1.2) * 4)

    # Body: a pill shape with wavy bottom
    body_top = cy - 28 + bob
    body_w, body_h = 22, 40

    # Main body (rounded top, wavy bottom)
    ghost_path = [
        # Top
        QPoint(cx, body_top - body_h // 2),
    ]
    # Right side
    ghost_path.append(QPoint(cx + body_w, body_top - body_h // 2 + body_h))
    # Wavy bottom (3 bumps)
    for i in range(3):
        bx = cx + body_w - i * 14
        ghost_path.append(QPoint(bx, body_top + body_h // 2 - 5))
        ghost_path.append(QPoint(bx - 7, body_top + body_h // 2 + 8))

    ghost_path.append(QPoint(cx - body_w, body_top + body_h // 2))
    ghost_path.append(QPoint(cx - body_w, body_top - body_h // 2))

    painter.setBrush(QBrush(white))
    painter.setPen(QPen(shadow, 2))
    painter.drawPolygon(ghost_path)

    # Cheeks
    painter.setBrush(QBrush(blush))
    painter.setPen(Qt.NoPen)
    painter.drawEllipse(QPoint(cx - 12, body_top - body_h // 2 + 8), 5, 4)
    painter.drawEllipse(QPoint(cx + 12, body_top - body_h // 2 + 8), 5, 4)

    # Eyes - big dark ovals
    for ex in [-7, 7]:
        painter.setBrush(QBrush(black))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPoint(cx + ex, body_top - body_h // 2 + 4), 5, 7)
    # Eye highlights
    painter.setBrush(QBrush(Qt.white))
    painter.drawEllipse(QPoint(cx - 5, body_top - body_h // 2 + 1), 2, 2)
    painter.drawEllipse(QPoint(cx + 9, body_top - body_h // 2 + 1), 2, 2)

    # Mouth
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

    # Little hands
    hand_swing = int(math.sin(frame * 1.8) * 5) if state != "idle" else 0
    painter.setBrush(QBrush(white))
    painter.setPen(QPen(shadow, 1.5))
    painter.drawEllipse(QRect(cx - body_w - 8 + hand_swing, body_top + 2, 10, 10))
    painter.drawEllipse(QRect(cx + body_w - 2 - hand_swing, body_top + 2, 10, 10))


# ═══════════════════════════════════════════════════════════════
# Preset: Pig (pink chubby piglet)
# ═══════════════════════════════════════════════════════════════
def _draw_pig(painter: QPainter, state: str, frame: int):
    painter.setRenderHint(QPainter.Antialiasing)
    cx, cy = FRAME_W // 2, FRAME_H // 2

    pink = QColor(255, 160, 180)
    light_pink = QColor(255, 200, 210)
    dark_pink = QColor(200, 100, 130)
    nose_pink = QColor(255, 130, 150)
    black = QColor(40, 40, 40)

    # Curly tail
    tail_swing = int(math.sin(frame * 1.5) * 10)
    painter.setPen(QPen(pink.darker(110), 4, Qt.SolidLine, Qt.RoundCap))
    tw = 1.5
    painter.drawArc(cx + 18 + tail_swing, cy - 8 + tail_swing // 2, 16, 16, 0, 270 * 16)

    # Body (chubby oval)
    body_rect = QRect(cx - 24, cy - 6, 48, 34)
    painter.setBrush(QBrush(pink))
    painter.setPen(QPen(dark_pink, 2))
    painter.drawRoundedRect(body_rect, 18, 18)

    # Belly
    painter.setBrush(QBrush(light_pink))
    painter.setPen(Qt.NoPen)
    painter.drawRoundedRect(QRect(cx - 12, cy + 2, 24, 18), 8, 8)

    # Head
    head_cx, head_cy = cx, cy - 24
    head_r = 18
    painter.setBrush(QBrush(pink))
    painter.setPen(QPen(dark_pink, 2))
    painter.drawEllipse(QPoint(head_cx, head_cy), head_r, head_r)

    # Ears (floppy triangles)
    ear_swing = int(math.sin(frame * 1.3) * 3)
    for ear_dx in [-12, 12]:
        ear_pts = [
            QPoint(head_cx + ear_dx - 8, head_cy - 14),
            QPoint(head_cx + ear_dx, head_cy - 6 - head_r),
            QPoint(head_cx + ear_dx + 8, head_cy - 14)
        ]
        painter.setBrush(QBrush(pink.darker(110)))
        painter.setPen(QPen(dark_pink, 1.5))
        painter.drawPolygon(ear_pts)

    # Eyes (small and cute)
    for ex in [-6, 6]:
        painter.setBrush(QBrush(black))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPoint(head_cx + ex, head_cy - 4), 3, 3)
        painter.setBrush(QBrush(Qt.white))
        painter.drawEllipse(QPoint(head_cx + ex + 1, head_cy - 5), 1.5, 1.5)

    # Snout (big round nose)
    snout_y = head_cy + 3
    painter.setBrush(QBrush(nose_pink))
    painter.setPen(QPen(dark_pink, 1.5))
    painter.drawEllipse(QPoint(head_cx, snout_y), 9, 7)

    # Nostrils
    painter.setBrush(QBrush(dark_pink.darker(120)))
    painter.setPen(Qt.NoPen)
    painter.drawEllipse(QPoint(head_cx - 3, snout_y), 2, 2)
    painter.drawEllipse(QPoint(head_cx + 3, snout_y), 2, 2)

    # Mouth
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

    # Little feet
    foot_swing = int(math.sin(frame * 1.5) * 4) if state == "walk" else 0
    painter.setBrush(QBrush(pink.darker(110)))
    painter.setPen(QPen(dark_pink, 1.5))
    for fx in [-10, 10]:
        painter.drawRoundedRect(QRect(cx + fx - 6, cy + 24 + foot_swing, 12, 8), 4, 4)


PRESETS = {"humanoid": None, "cat": _draw_cat, "ghost": _draw_ghost, "pig": _draw_pig}
# humanoid is handled inline below


def _draw_humanoid(painter: QPainter, state: str, frame: int):
    """Original geometric humanoid (kept as fallback)."""
    painter.setRenderHint(QPainter.Antialiasing)
    cx, cy = FRAME_W // 2, FRAME_H // 2
    skin = QColor(255, 200, 150)
    dark = QColor(100, 80, 60)
    black = QColor(40, 40, 40)

    # Head
    painter.setBrush(QBrush(skin.lighter(130)))
    painter.setPen(QPen(dark, 2))
    painter.drawEllipse(QPoint(cx, cy - 28), 22, 22)

    # Eyes
    painter.setBrush(QBrush(black))
    painter.setPen(Qt.NoPen)
    painter.drawEllipse(QPoint(cx - 7, cy - 32), 3, 3)
    painter.drawEllipse(QPoint(cx + 7, cy - 32), 3, 3)

    # Mouth
    painter.setPen(QPen(black, 2))
    painter.setBrush(Qt.NoBrush)
    mouth_y = cy - 22
    if state == "click":
        painter.drawEllipse(QRect(cx - 5, mouth_y, 10, 6))
    elif state == "special":
        painter.drawArc(cx - 6, mouth_y, 12, 8, 0, 180 * 16)
    else:
        painter.drawLine(cx - 5, mouth_y, cx + 5, mouth_y)

    # Body
    body_top = cy - 4
    painter.setBrush(QBrush(skin))
    painter.setPen(QPen(dark, 2))
    painter.drawRoundedRect(QRect(cx - 16, body_top, 32, 36), 8, 8)

    # Arms
    arm_swing = int(math.sin(frame * 1.5) * 12) if state == "walk" else 0
    painter.setPen(QPen(skin.lighter(110), 6))
    painter.drawLine(cx - 16, body_top + 8, cx - 30 + arm_swing, cy + 6)
    painter.drawLine(cx + 16, body_top + 8, cx + 30 - arm_swing, cy + 6)

    # Legs
    leg_swing = int(math.sin(frame * 1.5) * 10) if state == "walk" else 0
    painter.setPen(QPen(QColor(60, 60, 80), 7))
    painter.drawLine(cx - 8, body_top + 36, cx - 12 + leg_swing, cy + 44)
    painter.drawLine(cx + 8, body_top + 36, cx + 12 - leg_swing, cy + 44)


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
        draw_fn = PRESETS[name] if name != "default" else _draw_humanoid
        if draw_fn is None:
            # Use humanoid as default fallback
            draw_fn = _draw_humanoid
        generate_skin(name, draw_fn)

    print(f"\nDone. Skins saved to: {SKINS_DIR}")


if __name__ == "__main__":
    main()

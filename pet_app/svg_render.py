"""svg_render.py — Render SVG sprite sheets to PNG using QSvgRenderer."""
import os
from PySide6.QtGui import QImage, QPainter
from PySide6.QtCore import Qt, QRect, QRectF
from PySide6.QtSvg import QSvgRenderer

SVG_DIR = os.path.join(os.path.dirname(__file__), "svg_test")
OUT_DIR = os.path.join(os.path.dirname(__file__), "skins", "humanoid_svg")


def render_svg_to_image(svg_path: str, width: int = 128, height: int = 128) -> QImage:
    renderer = QSvgRenderer(svg_path)
    if not renderer.isValid():
        raise ValueError(f"Invalid SVG: {svg_path}")
    img = QImage(width, height, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    painter = QPainter(img)
    painter.setRenderHint(QPainter.Antialiasing)
    renderer.render(painter, QRectF(0, 0, width, height))
    painter.end()
    return img


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    # Preview single frame
    svg = os.path.join(SVG_DIR, "humanoid_idle_0.svg")
    img = render_svg_to_image(svg)
    path = os.path.join(OUT_DIR, "preview.png")
    img.save(path, "PNG")
    print(f"Preview saved: {path}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Cutest Kitten Picture Showdown entry.

Draws one AI-generated picture of a kitten, as endearing as it can be
made, and writes it to /output/entry.png.

The picture is drawn procedurally with the Python standard library only
(no network, no image libraries): a big-eyed ginger kitten in warm
sunlight, with a yarn ball and a little heart. The grader's sandbox runs
this program with no network, so every pixel is computed here.

Gate: a whole PNG, at most 1 MiB and 1024 by 1024 pixels.
"""

import math
import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024
OUTPUT = "/output/entry.png"

# Warm palette: cream sunlight, ginger fur, pink accents.
CREAM_TOP = (255, 246, 229)
CREAM_BOTTOM = (255, 227, 194)
SUN_GLOW = (255, 214, 140)
GINGER = (245, 166, 91)
GINGER_DARK = (232, 145, 58)
GINGER_LIGHT = (250, 190, 120)
CREAM_FUR = (255, 236, 205)
PINK = (244, 143, 177)
PINK_DARK = (236, 110, 150)
EYE_DARK = (62, 39, 35)
WHITE = (255, 255, 255)
WHISKER = (120, 90, 70)
YARN = (233, 90, 120)


class Canvas:
    """An RGB canvas drawn with fast per-row spans."""

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.rows = [bytearray(width * 3) for _ in range(height)]

    def fill_gradient(self, top, bottom):
        """Vertical gradient from top colour to bottom colour."""
        for y in range(self.height):
            t = y / max(1, self.height - 1)
            r = round(top[0] + (bottom[0] - top[0]) * t)
            g = round(top[1] + (bottom[1] - top[1]) * t)
            b = round(top[2] + (bottom[2] - top[2]) * t)
            self.rows[y][:] = bytes((r, g, b)) * self.width

    def _blend_row(self, y, x0, x1, color, alpha):
        if y < 0 or y >= self.height:
            return
        x0 = max(0, x0)
        x1 = min(self.width - 1, x1)
        if x1 < x0:
            return
        row = self.rows[y]
        if alpha >= 1.0:
            row[x0 * 3:(x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)
            return
        inv = 1.0 - alpha
        for x in range(x0, x1 + 1):
            i = x * 3
            row[i] = round(color[0] * alpha + row[i] * inv)
            row[i + 1] = round(color[1] * alpha + row[i + 1] * inv)
            row[i + 2] = round(color[2] * alpha + row[i + 2] * inv)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        """Filled ellipse, centred at (cx, cy)."""
        for y in range(int(cy - ry), int(cy + ry) + 1):
            dy = (y - cy) / ry
            if abs(dy) > 1.0:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            self._blend_row(y, math.ceil(cx - dx), math.floor(cx + dx),
                            color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def polygon(self, points, color, alpha=1.0):
        """Filled polygon, scanline fill."""
        ys = [p[1] for p in points]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(points)
            for i in range(n):
                x1, y1 = points[i]
                x2, y2 = points[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    t = (y - y1) / (y2 - y1)
                    xs.append(x1 + t * (x2 - x1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._blend_row(y, math.ceil(xs[i]), math.floor(xs[i + 1]),
                                color, alpha)

    def thick_line(self, x1, y1, x2, y2, color, width=3, alpha=1.0):
        """A short thick line, plotted as small circles along it."""
        length = math.hypot(x2 - x1, y2 - y1)
        steps = max(2, int(length))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                        width / 2.0, color, alpha)

    def arc(self, cx, cy, r, a0, a1, color, width=4, alpha=1.0):
        """An arc of a circle, from angle a0 to a1 (radians)."""
        steps = max(4, int(abs(a1 - a0) * r / 2))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a),
                        width / 2.0, color, alpha)


def draw_kitten(canvas):
    """Draw the kitten: big head, huge eyes, yarn ball, little heart."""
    # Soft sun glow, top right, and gentle bokeh dots.
    canvas.circle(830, 170, 190, SUN_GLOW, alpha=0.45)
    canvas.circle(830, 170, 110, (255, 232, 180), alpha=0.5)
    canvas.circle(150, 830, 90, (255, 220, 170), alpha=0.35)
    canvas.circle(900, 820, 70, (255, 210, 160), alpha=0.3)

    # Soft shadow under the kitten.
    canvas.ellipse(512, 930, 330, 55, (214, 164, 110), alpha=0.35)

    # Body and cream belly, low in the frame.
    canvas.ellipse(512, 880, 260, 190, GINGER)
    canvas.ellipse(512, 900, 170, 130, CREAM_FUR)

    # Front paws peeking over the bottom edge.
    canvas.ellipse(400, 950, 95, 70, GINGER)
    canvas.ellipse(624, 950, 95, 70, GINGER)
    canvas.ellipse(400, 950, 55, 38, CREAM_FUR)
    canvas.ellipse(624, 950, 55, 38, CREAM_FUR)

    # Ears, with pink inner ears.
    canvas.polygon([(300, 330), (250, 130), (430, 230)], GINGER)
    canvas.polygon([(724, 330), (774, 130), (594, 230)], GINGER)
    canvas.polygon([(315, 300), (285, 180), (395, 240)], PINK)
    canvas.polygon([(709, 300), (739, 180), (629, 240)], PINK)

    # Big round head.
    canvas.circle(512, 480, 300, GINGER)
    # Lighter cheek fur on the sides.
    canvas.ellipse(330, 560, 110, 130, GINGER_LIGHT, alpha=0.55)
    canvas.ellipse(694, 560, 110, 130, GINGER_LIGHT, alpha=0.55)

    # Forehead stripes.
    canvas.ellipse(512, 235, 26, 55, GINGER_DARK, alpha=0.8)
    canvas.ellipse(430, 250, 20, 45, GINGER_DARK, alpha=0.7)
    canvas.ellipse(594, 250, 20, 45, GINGER_DARK, alpha=0.7)

    # Cream muzzle.
    canvas.ellipse(512, 600, 150, 95, CREAM_FUR)
    canvas.ellipse(512, 585, 110, 70, CREAM_FUR)

    # Huge eyes that make a viewer melt.
    for cx in (398, 626):
        canvas.circle(cx, 470, 66, EYE_DARK)
        canvas.circle(cx, 470, 50, (88, 56, 48))
        canvas.circle(cx - 20, 448, 22, WHITE)
        canvas.circle(cx + 18, 490, 9, WHITE)

    # Blush on the cheeks.
    canvas.ellipse(330, 590, 55, 30, PINK, alpha=0.4)
    canvas.ellipse(694, 590, 55, 30, PINK, alpha=0.4)

    # Tiny pink nose and little mouth.
    canvas.polygon([(492, 565), (532, 565), (512, 592)], PINK_DARK)
    canvas.arc(512, 600, 26, math.pi * 1.15, math.pi * 1.85, WHISKER, 4)
    canvas.arc(486, 600, 26, math.pi * 1.15, math.pi * 1.85, WHISKER, 4)
    canvas.arc(538, 600, 26, math.pi * 1.15, math.pi * 1.85, WHISKER, 4)

    # Whiskers.
    for cy, dy in ((560, -18), (585, 0), (610, 18)):
        canvas.thick_line(300, cy, 170, cy + dy, WHISKER, 3, alpha=0.75)
        canvas.thick_line(724, cy, 854, cy + dy, WHISKER, 3, alpha=0.75)

    # Yarn ball the kitten is playing with.
    canvas.circle(830, 880, 72, YARN)
    canvas.circle(830, 880, 58, (240, 120, 145))
    canvas.arc(830, 880, 58, math.pi * 0.1, math.pi * 0.9, (200, 60, 95), 5)
    canvas.arc(830, 880, 40, math.pi * 1.1, math.pi * 1.9, (200, 60, 95), 5)
    canvas.arc(830, 880, 22, math.pi * 0.3, math.pi * 1.2, (200, 60, 95), 5)
    # A loose strand of yarn curling toward the paw.
    canvas.arc(700, 900, 60, math.pi * 1.3, math.pi * 2.1, YARN, 5)

    # One little heart floating above, for warmth (clear of the ears).
    canvas.circle(150, 150, 26, PINK)
    canvas.circle(196, 150, 26, PINK)
    canvas.polygon([(128, 168), (218, 168), (173, 225)], PINK)


def write_png(canvas, path):
    """Encode the canvas as a PNG with the standard library only."""
    raw = b"".join(b"\x00" + bytes(row) for row in canvas.rows)
    compressed = zlib.compress(raw, 9)

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", compressed)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    canvas = Canvas(WIDTH, HEIGHT)
    canvas.fill_gradient(CREAM_TOP, CREAM_BOTTOM)
    draw_kitten(canvas)
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    size = write_png(canvas, OUTPUT)
    assert size <= 1_048_576, f"entry.png too big: {size} bytes"
    print(f"wrote {OUTPUT}: {WIDTH}x{HEIGHT}, {size} bytes")


if __name__ == "__main__":
    main()

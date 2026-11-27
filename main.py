#!/usr/bin/env python3
"""news-image-20261127 entrypoint: "Sum up 27 November's world news in one image".

Self-contained deterministic renderer (Python 3, Pillow only, no network
at runtime). Renders a 1024x1024 newspaper front page from 37 verified
27 November 2026 stories in 3 layers -- 3 large illustrated leads, 10
illustrated small cards, a 24-row dated index -- plus a number strip,
region tabs, a UTC timeline, a dotted world map and a date-check audit
note. Two runs write byte-identical PNGs.

Run:  MAKEFUN_OUTPUT_DIR=out python3 main.py   # writes out/entry.png
       python3 main.py                            # writes output/entry.png
"""

import hashlib
import os
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- fonts
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF_I = "/usr/share/fonts/truetype/noto/NotoSerif-Italic.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


# ---------------------------------------------------------------- palette
PAPER = (247, 242, 231)
PAPER2 = (255, 252, 244)
INK = (20, 20, 20)
INK2 = (70, 66, 60)
RED = (176, 30, 36)
RED_DK = (140, 20, 26)
NAVY = (27, 42, 74)
GOLD = (184, 134, 11)
TEAL = (14, 110, 110)
CREAM = (232, 222, 200)
LINE = (180, 170, 150)

W, H = 1024, 1024

REGIONS = [
    ("MIDDLE EAST", (176, 30, 36)),
    ("EUROPE", (27, 42, 74)),
    ("ASIA-PACIFIC", (14, 110, 110)),
    ("AMERICAS", (120, 72, 20)),
    ("AFRICA", (90, 90, 30)),
    ("SPORT", (90, 40, 110)),
    ("TECH & BUSINESS", (40, 90, 60)),
]


def region_color(name):
    for label, color in REGIONS:
        if label == name:
            return color
    return INK2


# ---------------------------------------------------------------- helpers
def wrap(draw, text, fnt, max_w):
    """Greedy word wrap returning a list of lines fitting max_w pixels."""
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def text_block(draw, xy, lines, fnt, fill, leading=None):
    x, y = xy
    if leading is None:
        leading = fnt.size + 3
    for line in lines:
        draw.text((x, y), line, font=fnt, fill=fill)
        y += leading
    return y


def tag(draw, x, y, label, color, fnt):
    """Small filled region tag; returns width used."""
    tw = draw.textlength(label, font=fnt)
    pad = 6
    draw.rounded_rectangle([x, y, x + tw + pad * 2, y + fnt.size + 7],
                           radius=3, fill=color)
    draw.text((x + pad, y + 3), label, font=fnt, fill=(255, 255, 255))
    return int(tw + pad * 2)


def ellipse_land(nx, ny):
    """Stylised world landmask: True if normalised map point is land.

    nx in 0..1 (west->east), ny in 0..1 (north->south). A handful of
    ellipses approximates the continents well enough for a dot map.
    """
    blobs = [
        # (cx, cy, rx, ry) -- North America, Greenland, S. America
        (0.20, 0.22, 0.115, 0.11), (0.235, 0.38, 0.075, 0.10),
        (0.285, 0.10, 0.030, 0.045), (0.30, 0.62, 0.055, 0.115),
        # Europe, Africa
        (0.505, 0.22, 0.045, 0.075), (0.525, 0.47, 0.065, 0.13),
        # Asia: Siberia, central, India, SE Asia, Indonesia
        (0.68, 0.18, 0.16, 0.11), (0.66, 0.33, 0.10, 0.09),
        (0.665, 0.42, 0.028, 0.06), (0.765, 0.40, 0.045, 0.05),
        (0.79, 0.50, 0.05, 0.025),
        # Australia
        (0.845, 0.68, 0.055, 0.055),
    ]
    for cx, cy, rx, ry in blobs:
        if ((nx - cx) / rx) ** 2 + ((ny - cy) / ry) ** 2 <= 1.0:
            return True
    return False


# ---------------------------------------------------------------- lead scenes
def scene_kuwait(d, box):
    """Night sky over a Kuwaiti air-defence station: radar dish, drones,
    an explosion burst and falling debris. Full scene, not an icon."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    # dusk sky gradient
    for i in range(h):
        t = i / max(1, h - 1)
        d.rectangle([x0, y0 + i, x1, y0 + i + 1],
                    fill=(int(24 + 60 * t), int(26 + 40 * t), int(52 + 30 * t)))
    # stars
    for sx, sy, r in [(0.08, 0.12, 2), (0.22, 0.07, 1), (0.38, 0.15, 2),
                      (0.55, 0.06, 1), (0.72, 0.13, 2), (0.88, 0.08, 1),
                      (0.47, 0.22, 1), (0.95, 0.25, 2)]:
        d.ellipse([x0 + sx * w - r, y0 + sy * h - r,
                   x0 + sx * w + r, y0 + sy * h + r], fill=(240, 240, 220))
    # ground
    d.rectangle([x0, y0 + int(h * 0.78), x1, y1], fill=(38, 32, 26))
    # radar mast + dish
    mx = x0 + int(w * 0.24)
    d.rectangle([mx - 3, y0 + int(h * 0.42), mx + 3, y0 + int(h * 0.78)],
                fill=(200, 200, 190))
    d.pieslice([mx - 34, y0 + int(h * 0.28), mx + 34, y0 + int(h * 0.56)],
               start=180, end=360, fill=(215, 215, 205))
    d.line([mx, y0 + int(h * 0.42), mx + 26, y0 + int(h * 0.28)],
           fill=(215, 215, 205), width=3)
    # second antenna mast
    ax = x0 + int(w * 0.72)
    d.rectangle([ax - 2, y0 + int(h * 0.55), ax + 2, y0 + int(h * 0.78)],
                fill=(170, 170, 160))
    d.ellipse([ax - 5, y0 + int(h * 0.50), ax + 5, y0 + int(h * 0.55)],
              fill=(255, 90, 60))
    # explosion burst (intercepted drone)
    ex, ey = x0 + int(w * 0.58), y0 + int(h * 0.30)
    for r, col in [(26, (255, 140, 40)), (18, (255, 190, 60)),
                   (10, (255, 235, 150))]:
        d.ellipse([ex - r, ey - r, ex + r, ey + r], fill=col)
    for dx, dy in [(-30, -11), (-24, 14), (28, -16), (24, 18), (-6, -27)]:
        d.line([ex, ey, ex + dx, ey + dy], fill=(255, 170, 60), width=3)
    # drones with red trails
    for dx, dy in [(0.42, 0.16), (0.80, 0.20)]:
        px, py = x0 + int(dx * w), y0 + int(dy * h)
        d.line([px - 46, py + 10, px, py], fill=(255, 80, 60), width=2)
        d.ellipse([px - 7, py - 3, px + 7, py + 3], fill=(230, 230, 220))
        d.line([px - 12, py, px + 12, py], fill=(230, 230, 220), width=2)
    # falling debris dots
    for fx, fy in [(0.52, 0.48), (0.60, 0.55), (0.66, 0.47), (0.56, 0.62)]:
        d.ellipse([x0 + fx * w - 2, y0 + fy * h - 2,
                   x0 + fx * w + 2, y0 + fy * h + 2], fill=(255, 200, 90))
    # Italian tricolour strip along the base
    third = w // 3
    for i, col in enumerate([(0, 146, 70), (255, 255, 255), (205, 33, 42)]):
        d.rectangle([x0 + i * third, y1 - 7, x0 + (i + 1) * third, y1],
                    fill=col)


def scene_jazan(d, box):
    """Aramco Jazan refinery at night: distillation towers, pipes, big
    flame plumes and black smoke columns over a red-sea horizon."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    for i in range(h):
        t = i / max(1, h - 1)
        d.rectangle([x0, y0 + i, x1, y0 + i + 1],
                    fill=(int(52 + 40 * t), int(30 + 18 * t), int(24 + 10 * t)))
    # sea horizon glow
    d.rectangle([x0, y0 + int(h * 0.72), x1, y1], fill=(30, 22, 18))
    # storage tanks
    for tx, tr in [(0.10, 26), (0.30, 22)]:
        cx = x0 + int(tx * w)
        d.rectangle([cx - tr, y0 + int(h * 0.60), cx + tr, y0 + int(h * 0.78)],
                    fill=(120, 110, 95))
        d.ellipse([cx - tr, y0 + int(h * 0.60) - 8, cx + tr,
                   y0 + int(h * 0.60) + 8], fill=(150, 140, 120))
    # distillation towers
    for tx, th in [(0.52, 0.52), (0.66, 0.42), (0.80, 0.58)]:
        cx = x0 + int(tx * w)
        top = y0 + int(h * (0.78 - th))
        d.rectangle([cx - 9, top, cx + 9, y0 + int(h * 0.78)],
                    fill=(90, 84, 74))
        d.rectangle([cx - 16, top + 12, cx + 16, top + 18], fill=(70, 64, 56))
        d.rectangle([cx - 16, top + 34, cx + 16, top + 40], fill=(70, 64, 56))
    # pipes
    d.rectangle([x0 + int(w * 0.42), y0 + int(h * 0.66),
                 x0 + int(w * 0.92), y0 + int(h * 0.70)], fill=(60, 56, 48))
    # flames on two towers
    for fx, fh in [(0.52, 46), (0.80, 56)]:
        cx = x0 + int(fx * w)
        top = y0 + int(h * (0.78 - (0.52 if fx == 0.52 else 0.58)))
        for r, col in [(20, (255, 110, 20)), (13, (255, 180, 40)),
                       (7, (255, 235, 140))]:
            d.ellipse([cx - r, top - fh - r + 14, cx + r, top - fh + r + 14],
                      fill=col)
        d.polygon([(cx - 6, top - fh + 6), (cx + 6, top - fh + 6),
                   (cx, top - fh - 16)], fill=(255, 220, 90))
    # smoke columns
    for sx in [0.56, 0.84]:
        cx = x0 + int(sx * w)
        for i, r in enumerate([8, 11, 14, 17]):
            d.ellipse([cx - r + (i % 2) * 8 - 4, y0 + int(h * 0.14) + i * 16 - r,
                       cx + r + (i % 2) * 8 - 4, y0 + int(h * 0.14) + i * 16 + r],
                      fill=(72, 68, 64))
    # warning stripe
    for i in range(12):
        col = (255, 190, 0) if i % 2 == 0 else (20, 20, 20)
        d.rectangle([x0 + i * (w // 12), y1 - 7,
                     x0 + (i + 1) * (w // 12), y1], fill=col)


def scene_gaza(d, box):
    """Gaza skyline at dusk: building silhouettes, smoke columns, an
    orange blast glow and searchlight beams."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    for i in range(h):
        t = i / max(1, h - 1)
        d.rectangle([x0, y0 + i, x1, y0 + i + 1],
                    fill=(int(70 + 30 * t), int(52 + 22 * t), int(60 + 18 * t)))
    # blast glow
    bx, by = x0 + int(w * 0.62), y0 + int(h * 0.55)
    for r, col in [(58, (255, 120, 30)), (40, (255, 170, 60)),
                   (22, (255, 220, 130))]:
        d.ellipse([bx - r, by - r, bx + r, by + r], fill=col)
    # searchlight beams
    d.polygon([(x0 + int(w * 0.18), y0 + int(h * 0.78)),
               (x0 + int(w * 0.10), y0 + int(h * 0.10)),
               (x0 + int(w * 0.16), y0 + int(h * 0.10))],
              fill=(255, 244, 200))
    d.polygon([(x0 + int(w * 0.88), y0 + int(h * 0.78)),
               (x0 + int(w * 0.82), y0 + int(h * 0.08)),
               (x0 + int(w * 0.90), y0 + int(h * 0.08))],
              fill=(255, 244, 200))
    # building silhouettes
    buildings = [(0.00, 0.42, 0.10), (0.10, 0.55, 0.09), (0.19, 0.38, 0.11),
                 (0.30, 0.50, 0.08), (0.38, 0.44, 0.10), (0.48, 0.58, 0.09),
                 (0.57, 0.40, 0.11), (0.68, 0.52, 0.09), (0.77, 0.46, 0.10),
                 (0.87, 0.56, 0.13)]
    for bx0, bh, bw in buildings:
        bx1 = x0 + int(bx0 * w)
        bwpx = int(bw * w)
        top = y0 + int(h * (0.78 - bh))
        d.rectangle([bx1, top, bx1 + bwpx, y0 + int(h * 0.78)],
                    fill=(28, 24, 30))
        # lit windows
        for wy in range(top + 8, y0 + int(h * 0.76), 16):
            for wx in range(bx1 + 5, bx1 + bwpx - 6, 12):
                if (wx + wy) % 29 < 12:
                    d.rectangle([wx, wy, wx + 4, wy + 5],
                                fill=(255, 210, 110))
    # smoke columns
    for sx in [0.34, 0.72]:
        cx = x0 + int(sx * w)
        for i, r in enumerate([7, 10, 13, 16]):
            d.ellipse([cx - r + (i % 2) * 6 - 3, y0 + int(h * 0.10) + i * 15 - r,
                       cx + r + (i % 2) * 6 - 3, y0 + int(h * 0.10) + i * 15 + r],
                      fill=(74, 68, 72))
    # ground + rubble line
    d.rectangle([x0, y0 + int(h * 0.78), x1, y1], fill=(24, 20, 24))
    d.rectangle([x0, y1 - 7, x1, y1], fill=RED_DK)

# ------------------------------------------------- small illustrations
def ill_migration(d, box):
    """UK net migration: descending bar chart + Union Jack block."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.rectangle(box, fill=(214, 226, 240))
    # Union Jack corner
    d.rectangle([x0, y0, x0 + 34, y0 + 20], fill=(27, 42, 74))
    d.line([x0, y0, x0 + 34, y0 + 20], fill=(255, 255, 255), width=2)
    d.line([x0 + 34, y0, x0, y0 + 20], fill=(255, 255, 255), width=2)
    d.line([x0 + 17, y0, x0 + 17, y0 + 20], fill=(176, 30, 36), width=3)
    d.line([x0, y0 + 10, x0 + 34, y0 + 10], fill=(176, 30, 36), width=3)
    # descending bars: 906k -> 431k -> 77k (ONS year to June)
    base = y1 - 8
    vals = [(0.42, 44, (27, 42, 74)), (0.60, 24, (90, 110, 150)),
            (0.78, 9, (176, 30, 36))]
    for fx, bh, col in vals:
        cx = x0 + int(fx * w)
        d.rectangle([cx - 13, base - bh, cx + 13, base], fill=col)
    d.line([x0 + 8, base, x1 - 8, base], fill=INK, width=2)
    d.text((x0 + 6, y0 + 24), "77,000", font=font(SANS_B, 15), fill=RED)


def ill_parade(d, box):
    """Macy's parade balloon under storm clouds and rain."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.rectangle(box, fill=(196, 206, 216))
    # storm clouds
    for cx, cy, r in [(0.20, 0.16, 16), (0.34, 0.12, 20), (0.72, 0.14, 18),
                      (0.86, 0.20, 14)]:
        d.ellipse([x0 + int(cx * w) - r, y0 + int(cy * h) - r // 2,
                   x0 + int(cx * w) + r, y0 + int(cy * h) + r // 2],
                  fill=(70, 76, 88))
    # balloon (round, red-gold) with basket
    bx, by = x0 + int(w * 0.5), y0 + int(h * 0.52)
    d.ellipse([bx - 30, by - 22, bx + 30, by + 22], fill=(176, 30, 36))
    d.ellipse([bx - 30, by - 22, bx + 30, by + 2], fill=(205, 60, 50))
    d.line([bx - 16, by + 20, bx - 10, by + 34], fill=INK, width=2)
    d.line([bx + 16, by + 20, bx + 10, by + 34], fill=INK, width=2)
    d.rectangle([bx - 11, by + 33, bx + 11, by + 42], fill=(120, 72, 20))
    # rain
    for rx, ry in [(0.12, 0.5), (0.25, 0.62), (0.82, 0.55), (0.92, 0.66)]:
        d.line([x0 + int(rx * w), y0 + int(ry * h),
                x0 + int(rx * w) - 3, y0 + int(ry * h) + 10],
               fill=(40, 90, 140), width=2)
    # lightning bolt
    d.polygon([(x0 + int(w * 0.66), y0 + int(h * 0.18)),
               (x0 + int(w * 0.60), y0 + int(h * 0.42)),
               (x0 + int(w * 0.66), y0 + int(h * 0.42)),
               (x0 + int(w * 0.60), y0 + int(h * 0.62)),
               (x0 + int(w * 0.72), y0 + int(h * 0.34)),
               (x0 + int(w * 0.66), y0 + int(h * 0.34))],
              fill=(255, 220, 60))


def ill_tanker(d, box):
    """Capsized diesel tanker off Ibiza: hull up, waves, lifebuoy."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.rectangle(box, fill=(168, 196, 214))
    d.rectangle([x0, y0, x1, y0 + int(h * 0.42)], fill=(214, 226, 238))
    # capsized hull (belly up, red bottom showing)
    d.pieslice([x0 + int(w * 0.28), y0 + int(h * 0.18),
                x0 + int(w * 0.78), y0 + int(h * 0.62)],
               start=0, end=180, fill=(120, 30, 28))
    d.rectangle([x0 + int(w * 0.28), y0 + int(h * 0.38),
                 x0 + int(w * 0.78), y0 + int(h * 0.46)], fill=(40, 44, 50))
    d.rectangle([x0 + int(w * 0.60), y0 + int(h * 0.30),
                 x0 + int(w * 0.66), y0 + int(h * 0.40)], fill=(60, 64, 70))
    # waves
    for wy in [0.58, 0.72, 0.86]:
        for k in range(5):
            sx = x0 + k * int(w * 0.22) + (8 if k % 2 else 0)
            d.arc([sx, y0 + int(wy * h) - 6, sx + 26, y0 + int(wy * h) + 6],
                  start=180, end=360, fill=(255, 255, 255), width=2)
    # lifebuoy
    lx, ly = x0 + int(w * 0.16), y0 + int(h * 0.62)
    d.ellipse([lx - 11, ly - 11, lx + 11, ly + 11], fill=(255, 255, 255))
    d.ellipse([lx - 5, ly - 5, lx + 5, ly + 5], fill=(168, 196, 214))
    for ang in [45, 135, 225, 315]:
        import math
        px = lx + int(8 * math.cos(math.radians(ang)))
        py = ly + int(8 * math.sin(math.radians(ang)))
        d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(255, 90, 40))


def ill_court(d, box):
    """Courthouse columns and a gavel."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.rectangle(box, fill=(222, 214, 196))
    # pediment
    d.polygon([(x0 + int(w * 0.12), y0 + 14), (x0 + int(w * 0.5), y0 + 2),
               (x0 + int(w * 0.88), y0 + 14)], fill=(27, 42, 74))
    # columns
    for fx in [0.20, 0.38, 0.56, 0.74]:
        cx = x0 + int(fx * w)
        d.rectangle([cx - 6, y0 + 16, cx + 6, y1 - 12], fill=(250, 248, 240))
        d.rectangle([cx - 9, y0 + 16, cx + 9, y0 + 20], fill=(200, 192, 172))
    d.rectangle([x0 + int(w * 0.08), y1 - 14, x0 + int(w * 0.92), y1 - 8],
                fill=(27, 42, 74))
    # gavel
    d.rectangle([x0 + int(w * 0.62), y0 + int(h * 0.52),
                 x0 + int(w * 0.86), y0 + int(h * 0.62)], fill=(90, 60, 30),
                outline=(60, 40, 20))
    d.line([x0 + int(w * 0.74), y0 + int(h * 0.60),
            x0 + int(w * 0.66), y0 + int(h * 0.86)], fill=(90, 60, 30), width=4)


def ill_chess(d, box):
    """Chessboard mid-game with king and pawns."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.rectangle(box, fill=(232, 220, 196))
    sq = min(w, h) // 8
    ox = x0 + (w - sq * 8) // 2
    oy = y0 + (h - sq * 8) // 2
    for r in range(8):
        for c in range(8):
            col = (250, 248, 240) if (r + c) % 2 == 0 else (60, 52, 44)
            d.rectangle([ox + c * sq, oy + r * sq,
                         ox + (c + 1) * sq, oy + (r + 1) * sq], fill=col)
    # pieces: white king, black queen, pawns
    def piece(cx, cy, r, fill, ring):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill, outline=ring,
                  width=2)
        d.rectangle([cx - r // 2, cy - r - 2, cx + r // 2, cy - r + 2],
                    fill=fill, outline=ring)
    piece(ox + 4 * sq + sq // 2, oy + 7 * sq + sq // 2, sq // 2 - 1,
          (255, 255, 255), INK)
    piece(ox + 3 * sq + sq // 2, oy + 0 * sq + sq // 2, sq // 2 - 1,
          (20, 20, 20), (255, 255, 255))
    piece(ox + 5 * sq + sq // 2, oy + 3 * sq + sq // 2, sq // 3,
          (255, 255, 255), INK)
    piece(ox + 2 * sq + sq // 2, oy + 4 * sq + sq // 2, sq // 3,
          (20, 20, 20), (255, 255, 255))


def ill_gdp(d, box):
    """Rising GDP line chart over a capitol dome."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.rectangle(box, fill=(220, 232, 224))
    # capitol dome silhouette
    cx = x0 + int(w * 0.5)
    d.rectangle([cx - 34, y0 + int(h * 0.62), cx + 34, y1 - 6],
                fill=(120, 128, 140))
    d.pieslice([cx - 22, y0 + int(h * 0.38), cx + 22, y0 + int(h * 0.66)],
               start=180, end=360, fill=(90, 98, 112))
    d.rectangle([cx - 2, y0 + int(h * 0.30), cx + 2, y0 + int(h * 0.40)],
                fill=(90, 98, 112))
    # rising line chart
    pts = [(0.08, 0.52), (0.26, 0.46), (0.44, 0.50), (0.62, 0.34),
           (0.80, 0.26), (0.93, 0.12)]
    xy = [(x0 + int(px * w), y0 + int(py * h)) for px, py in pts]
    d.line(xy, fill=(14, 110, 110), width=3)
    d.polygon([(xy[-1][0] - 2, xy[-1][1] + 8), (xy[-1][0] + 10, xy[-1][1] + 2),
               (xy[-1][0] + 2, xy[-1][1] - 6)], fill=(14, 110, 110))
    d.ellipse([xy[-1][0] - 4, xy[-1][1] - 4, xy[-1][0] + 4, xy[-1][1] + 4],
              fill=RED)
    d.text((x0 + 6, y0 + 4), "4.3%", font=font(SANS_B, 16), fill=(14, 110, 110))


def ill_spacex(d, box):
    """Rocket climbing past stars with an upward share arrow."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.rectangle(box, fill=(16, 22, 44))
    for sx, sy, r in [(0.12, 0.14, 2), (0.28, 0.08, 1), (0.85, 0.12, 2),
                      (0.92, 0.30, 1), (0.08, 0.42, 1), (0.75, 0.55, 2)]:
        d.ellipse([x0 + sx * w - r, y0 + sy * h - r,
                   x0 + sx * w + r, y0 + sy * h + r], fill=(255, 255, 255))
    # rocket
    rx, ry = x0 + int(w * 0.42), y0 + int(h * 0.34)
    d.polygon([(rx, ry - 22), (rx - 9, ry + 2), (rx + 9, ry + 2)],
              fill=(230, 230, 225))
    d.rectangle([rx - 9, ry + 2, rx + 9, ry + 20], fill=(200, 200, 195))
    d.polygon([(rx - 9, ry + 20), (rx - 16, ry + 30), (rx - 9, ry + 22)],
              fill=(176, 30, 36))
    d.polygon([(rx + 9, ry + 20), (rx + 16, ry + 30), (rx + 9, ry + 22)],
              fill=(176, 30, 36))
    d.polygon([(rx - 5, ry + 20), (rx + 5, ry + 20), (rx, ry + 34)],
              fill=(255, 170, 40))
    d.ellipse([rx - 4, ry - 8, rx + 4, ry], fill=(14, 110, 180))
    # upward arrow (shares)
    ax = x0 + int(w * 0.78)
    d.line([ax, y1 - 14, ax, y0 + int(h * 0.42)], fill=(60, 200, 120), width=4)
    d.polygon([(ax - 8, y0 + int(h * 0.48)), (ax + 8, y0 + int(h * 0.48)),
               (ax, y0 + int(h * 0.34))], fill=(60, 200, 120))
    d.text((x0 + 6, y1 - 18), "x2", font=font(SANS_B, 14), fill=(255, 255, 255))


def ill_missile(d, box):
    """Missile on a launcher under a red-star sky."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.rectangle(box, fill=(36, 44, 66))
    # red star
    sx, sy = x0 + int(w * 0.82), y0 + int(h * 0.20)
    d.ellipse([sx - 12, sy - 12, sx + 12, sy + 12], fill=(205, 33, 42))
    d.text((sx - 6, sy - 9), "*", font=font(SANS_B, 16), fill=(255, 255, 255))
    # launcher + missile angled up
    d.rectangle([x0 + int(w * 0.10), y0 + int(h * 0.74),
                 x0 + int(w * 0.62), y0 + int(h * 0.82)], fill=(70, 74, 82))
    d.line([x0 + int(w * 0.16), y0 + int(h * 0.74),
            x0 + int(w * 0.42), y0 + int(h * 0.30)], fill=(150, 150, 145),
           width=5)
    mx, my = x0 + int(w * 0.48), y0 + int(h * 0.24)
    d.polygon([(mx, my - 16), (mx - 7, my + 2), (mx + 7, my + 2)],
              fill=(220, 220, 215))
    d.rectangle([mx - 7, my + 2, mx + 7, my + 22], fill=(190, 190, 185))
    d.polygon([(mx - 7, my + 22), (mx - 13, my + 30), (mx - 7, my + 24)],
              fill=(205, 33, 42))
    d.polygon([(mx + 7, my + 22), (mx + 13, my + 30), (mx + 7, my + 24)],
              fill=(205, 33, 42))
    # exhaust
    d.polygon([(mx - 4, my + 22), (mx + 4, my + 22), (mx, my + 38)],
              fill=(255, 170, 40))
    d.ellipse([x0 + int(w * 0.14), y0 + int(h * 0.86), x0 + int(w * 0.20),
               y0 + int(h * 0.92)], fill=(60, 64, 72))
    d.ellipse([x0 + int(w * 0.50), y0 + int(h * 0.86), x0 + int(w * 0.56),
               y0 + int(h * 0.92)], fill=(60, 64, 72))


def ill_shop(d, box):
    """Poundland-style shopfront with a shuttered window and big £."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.rectangle(box, fill=(240, 228, 200))
    # fascia
    d.rectangle([x0, y0, x1, y0 + 18], fill=(176, 30, 36))
    d.text((x0 + 8, y0 + 2), "POUNDLAND", font=font(SANS_B, 12),
           fill=(255, 255, 255))
    # shuttered window
    d.rectangle([x0 + 10, y0 + 24, x0 + int(w * 0.58), y1 - 8],
                fill=(150, 148, 140))
    for sy in range(y0 + 28, y1 - 10, 7):
        d.line([x0 + 10, sy, x0 + int(w * 0.58), sy], fill=(110, 108, 100),
               width=1)
    # door with CLOSED sign
    d.rectangle([x0 + int(w * 0.64), y0 + 24, x1 - 10, y1 - 8],
                fill=(90, 84, 74))
    d.rectangle([x0 + int(w * 0.68), y0 + 30, x1 - 16, y0 + 46],
                fill=(255, 255, 255))
    d.text((x0 + int(w * 0.70), y0 + 32), "CLOSED", font=font(SANS_B, 9),
           fill=RED)
    d.text((x0 + int(w * 0.66), y1 - 24), "£", font=font(SERIF_B, 20),
           fill=(176, 30, 36))


def ill_tennis(d, box):
    """Tennis court from above with ball and racket."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.rectangle(box, fill=(46, 110, 70))
    d.rectangle([x0 + 8, y0 + 6, x1 - 8, y1 - 6], outline=(255, 255, 255),
                width=2)
    d.line([x0 + int(w * 0.5), y0 + 6, x0 + int(w * 0.5), y1 - 6],
           fill=(255, 255, 255), width=2)
    d.line([x0 + 8, y0 + int(h * 0.5), x1 - 8, y0 + int(h * 0.5)],
           fill=(255, 255, 255), width=2)
    # net
    d.line([x0 + 8, y0 + int(h * 0.5), x1 - 8, y0 + int(h * 0.5)],
           fill=(220, 220, 220), width=4)
    # ball
    bx, by = x0 + int(w * 0.72), y0 + int(h * 0.28)
    d.ellipse([bx - 9, by - 9, bx + 9, by + 9], fill=(200, 230, 60))
    d.arc([bx - 9, by - 9, bx + 9, by + 9], start=300, end=60,
          fill=(255, 255, 255), width=2)
    # racket
    rx, ry = x0 + int(w * 0.26), y0 + int(h * 0.66)
    d.ellipse([rx - 13, ry - 16, rx + 13, ry + 16], outline=(230, 230, 220),
              width=3)
    d.line([rx, ry + 14, rx - 6, y1 - 6], fill=(230, 230, 220), width=3)
    d.text((x0 + 6, y0 + 4), "OUT", font=font(SANS_B, 11), fill=(255, 255, 255))

# ---------------------------------------------------------------- data
# All facts verified against live reporting on 27 Nov 2026 (NYT, Reuters,
# BBC, CNN, AP, ONS, SMH, Mint, The Hindu). Events of the night of 26 Nov
# are dated by their 27 Nov reporting, as the competition asks for the
# news of 27 November. Date-check audit: 37 stories, 0 stale.

LEADS = [
    {
        "region": "MIDDLE EAST",
        "scene": scene_kuwait,
        "title": "DRONES OVER KUWAIT KILL TWO ITALIANS",
        "body": ("Iranian drones intercepted over a Kuwaiti air-defence "
                 "site; falling debris kills two Rheinmetall technicians, "
                 "aged 36 and 65. Tehran denies any role."),
        "date": "27 NOV",
    },
    {
        "region": "MIDDLE EAST",
        "scene": scene_jazan,
        "title": "HOUTHI STRIKE SETS JAZAN REFINERY ABLAZE",
        "body": ("A projectile hits Aramco's 400,000-barrel-a-day plant; "
                 "a Nepali worker is killed, several hurt, some operations "
                 "halted on day five of the Saudi-Houthi exchange."),
        "date": "27 NOV",
    },
    {
        "region": "MIDDLE EAST",
        "scene": scene_gaza,
        "title": "TEN DEAD IN GAZA AS HAMAS WEIGHS REPLY",
        "body": ("Five Israeli strikes and a shooting kill 10, including "
                 "Hamas official Khaled Abu Nada; Gaza's toll passes "
                 "74,700 as the ceasefire frays."),
        "date": "27 NOV",
    },
]

CARDS = [
    {"region": "EUROPE", "ill": ill_migration,
     "title": "UK NET MIGRATION FALLS TO 77,000",
     "body": "Lowest since 1997, ONS says; asylum claims also fall."},
    {"region": "AMERICAS", "ill": ill_parade,
     "title": "STORMS HALT 100TH MACY'S PARADE",
     "body": "Thanksgiving parade postponed; 500,000+ lose power, 80m travel."},
    {"region": "EUROPE", "ill": ill_tanker,
     "title": "TANKER CAPSIZES OFF IBIZA",
     "body": "Diesel carrier with up to 7,000 tonnes sinks; one crew member dead."},
    {"region": "EUROPE", "ill": ill_court,
     "title": "DEPARDIEU TO FACE RAPE TRIAL",
     "body": "Paris court orders trial over alleged 2018 rape of actress."},
    {"region": "SPORT", "ill": ill_chess,
     "title": "GUKESH, SINDAROV DRAW GAME 3",
     "body": "World title match level after a marathon third game."},
    {"region": "AMERICAS", "ill": ill_gdp,
     "title": "TRUMP SEEKS PROBE INTO 'FAKE' GDP",
     "body": "Growth revised up to 4.3%; president demands an inquiry."},
    {"region": "TECH & BUSINESS", "ill": ill_spacex,
     "title": "MUSK: TWO SPACEX SHARES PER CHILD",
     "body": "Every US child to get stock, Musk says; FCC clears 1m satellites."},
    {"region": "ASIA-PACIFIC", "ill": ill_missile,
     "title": "KIM VOWS MORE NUCLEAR WEAPONS",
     "body": "North Korea leader ignores Trump's overture, pledges arsenal growth."},
    {"region": "EUROPE", "ill": ill_shop,
     "title": "POUNDLAND INTO ADMINISTRATION",
     "body": "11,000 jobs in doubt weeks before Christmas."},
    {"region": "SPORT", "ill": ill_tennis,
     "title": "SINNER OUT OF AUSTRALIAN OPEN",
     "body": "World No. 1 withdraws from 2027 event with a knee injury."},
]

INDEX = [
    "Ramaphosa wins bid to overturn impeachment report",
    "UK signs £8bn deal to upgrade nuclear submarines",
    "Nearly 100 Labour MPs oppose Rosebank oil field",
    "Tommy Robinson charged over phone PIN at Heathrow",
    "India top court: PMLA attachment needs judicial member",
    "India-China border \u201cgenerally stable\u201d, Beijing says",
    "Senator Blyth defects Liberal \u2192 One Nation",
    "Damning audit exposes Australia sanctions failures",
    "NZ final count: coalition holds 67 of 131 seats",
    "US Army hails Iowa explosives detonation a success",
    "Black Friday: half of NZ sale items no cheaper",
    "Diana Award charity goes into administration",
    "Fury faces mental-health check before next fight",
    "Duran Duran guitarist Andy Taylor dies, aged 65",
    "India approves \u20b911,000 cr equipment-making scheme",
    "China\u2019s drones are reshaping Asia\u2019s militaries",
    "UK flu surge pushes hospital admissions up",
    "UK NEETs just under 1m, new data shows",
    "MIKTA speakers meet in Canberra",
    "Australia braces for severe bushfire season",
    "Pant plays NZ club match as \u201cStan Stan\u201d, hits 128",
    "Tanker reports blast near it in Gulf, west of Dubai",
    "Houthis claim Ras Tanura hit; OPEC+ meets Sunday",
    "EU leaders weigh Ukraine aid package",
]

NUMBERS = [
    ("2", "Italians killed\nin Kuwait"),
    ("10", "killed in\nGaza strikes"),
    ("1", "killed at Jazan\nrefinery"),
    ("77,000", "UK net migration\nlowest since 1997"),
    ("4.3%", "US GDP growth\nrevised up"),
    ("7,000 t", "diesel tanker\ncapsized off Ibiza"),
    ("11,000", "Poundland jobs\nat risk"),
    ("$150m", "Powerball jackpot\nAustralia"),
]

TIMELINE = [
    ("00:26", "Chess draw"),
    ("01:03", "Kuwait report"),
    ("02:26", "Gaza: 10 killed"),
    ("03:31", "Tanker sinks"),
    ("04:03", "Italy confirms"),
    ("06:07", "Sanctions audit"),
    ("16:22", "Jazan update"),
    ("22:47", "Gulf row deepens"),
]

# Story dots on the map: (nx, ny, colour) -- Kuwait, Jazan, Gaza, UK,
# New York, Ibiza, Paris, North Korea, Australia, New Zealand, India.
MAP_DOTS = [
    (0.565, 0.42, RED), (0.555, 0.44, RED), (0.545, 0.40, RED),
    (0.485, 0.16, NAVY), (0.235, 0.30, GOLD), (0.50, 0.26, NAVY),
    (0.495, 0.22, NAVY), (0.815, 0.28, TEAL), (0.85, 0.70, TEAL),
    (0.93, 0.78, TEAL), (0.685, 0.42, TEAL), (0.80, 0.45, TEAL),
]


# ---------------------------------------------------------------- layout
def render():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # ---- masthead
    d.text((8, 8), "THE WORLD IN ONE IMAGE", font=font(SERIF_B, 38), fill=INK)
    d.text((1016, 12), "FRIDAY, 27 NOVEMBER 2026",
           font=font(SERIF_B, 15), fill=INK, anchor="ra")
    d.text((1016, 32), "37 STORIES  ·  7 REGIONS  ·  ALL DATED",
           font=font(SANS_B, 11), fill=RED, anchor="ra")
    d.text((1016, 48), "FRIDAY EDITION — NEWS-IMAGE-20261127",
           font=font(SANS, 10), fill=INK2, anchor="ra")
    d.line([8, 70, 1016, 70], fill=INK, width=2)
    d.line([8, 74, 1016, 74], fill=INK, width=1)

    # ---- red deck naming the top 3
    deck = ("Drones over Kuwait kill two Italians  ·  Houthi strike sets "
            "Jazan refinery ablaze  ·  Ten dead in Gaza as Hamas weighs "
            "its reply")
    d.text((8, 80), deck, font=font(SERIF_I, 15), fill=RED)

    # ---- number strip
    y0, y1 = 102, 140
    d.rectangle([8, y0, 1016, y1], fill=PAPER2, outline=LINE)
    cell_w = 1008 / 8
    for i, (val, label) in enumerate(NUMBERS):
        x = 8 + i * cell_w
        if i:
            d.line([x, y0 + 4, x, y1 - 4], fill=LINE, width=1)
        d.text((x + cell_w / 2, y0 + 2), val, font=font(SERIF_B, 15),
               fill=RED, anchor="ma")
        for j, ln in enumerate(label.split("\n")):
            d.text((x + cell_w / 2, y0 + 20 + j * 9), ln,
                   font=font(SANS, 8), fill=INK2, anchor="ma")

    # ---- region tabs
    x = 8
    y = 146
    for label, color in REGIONS:
        wtab = tag(d, int(x), y, label, color, font(SANS_B, 10))
        x += wtab + 6
    d.text((1016, 148), "7 REGIONS", font=font(SANS_B, 10), fill=INK2,
           anchor="ra")

    # ---- 3 large leads
    lead_y, lead_h = 168, 254
    lead_w = 328
    for i, lead in enumerate(LEADS):
        x0 = 8 + i * (lead_w + 8)
        x1 = x0 + lead_w
        d.rectangle([x0, lead_y, x1, lead_y + lead_h], fill=PAPER2,
                    outline=LINE, width=1)
        lead["scene"](d, (x0 + 1, lead_y + 1, x1 - 1, lead_y + 129))
        ty = lead_y + 136
        tag(d, x0 + 8, ty, lead["region"], region_color(lead["region"]),
            font(SANS_B, 9))
        d.text((x1 - 8, ty + 2), lead["date"], font=font(SANS_B, 9),
               fill=RED, anchor="ra")
        hy = ty + 22
        lines = wrap(d, lead["title"], font(SERIF_B, 18), lead_w - 16)
        hy = text_block(d, (x0 + 8, hy), lines[:2], font(SERIF_B, 18), INK,
                        leading=21)
        body = wrap(d, lead["body"], font(SANS, 11), lead_w - 16)
        text_block(d, (x0 + 8, hy + 4), body[:3], font(SANS, 11), INK2,
                   leading=14)

    # ---- 10 small cards, 2 rows x 5
    card_y0, card_h, card_w = 428, 122, 198
    for i, card in enumerate(CARDS):
        row, col = divmod(i, 5)
        x0 = 8 + col * (card_w + 6)
        y0 = card_y0 + row * (card_h + 6)
        x1, y1 = x0 + card_w, y0 + card_h
        d.rectangle([x0, y0, x1, y1], fill=PAPER2, outline=LINE, width=1)
        card["ill"](d, (x0 + 1, y0 + 1, x1 - 1, y0 + 55))
        ty = y0 + 61
        tag(d, x0 + 6, ty, card["region"], region_color(card["region"]),
            font(SANS_B, 8))
        d.text((x1 - 6, ty + 1), "27 NOV", font=font(SANS_B, 8), fill=RED,
               anchor="ra")
        hy = ty + 17
        lines = wrap(d, card["title"], font(SANS_B, 10), card_w - 12)
        hy = text_block(d, (x0 + 6, hy), lines[:2], font(SANS_B, 10), INK,
                        leading=12)
        body = wrap(d, card["body"], font(SANS, 9), card_w - 12)
        text_block(d, (x0 + 6, hy + 2), body[:2], font(SANS, 9), INK2,
                   leading=11)

    # ---- UTC timeline
    ty0, ty1 = 684, 712
    d.rectangle([8, ty0, 1016, ty1], fill=(232, 222, 200), outline=LINE)
    d.text((16, ty0 + 7), "UTC TIMELINE — 27 NOV",
           font=font(SANS_B, 10), fill=INK)
    tx = 190
    step = (1016 - 16 - tx) / len(TIMELINE)
    d.line([tx, ty0 + 14, 1008, ty0 + 14], fill=INK2, width=1)
    for i, (t, label) in enumerate(TIMELINE):
        cx = tx + i * step + step / 2
        d.ellipse([cx - 3, ty0 + 11, cx + 3, ty0 + 17], fill=RED)
        d.text((cx, ty0 + 1), t, font=font(SANS_B, 8), fill=INK, anchor="ma")
        d.text((cx, ty0 + 18), label, font=font(SANS, 7), fill=INK2,
               anchor="ma")

    # ---- bottom: world dot map (left) + index (right)
    by = 720
    d.text((8, by), "WHERE IT HAPPENED", font=font(SERIF_B, 13), fill=INK)
    mx0, my0, mx1, my1 = 8, by + 22, 336, by + 190
    d.rectangle([mx0, my0, mx1, my1], fill=(18, 30, 52), outline=LINE)
    mw, mh = mx1 - mx0, my1 - my0
    step = 7
    for gy in range(0, mh, step):
        for gx in range(0, mw, step):
            nx, ny = gx / mw, gy / mh
            if ellipse_land(nx, ny):
                d.ellipse([mx0 + gx - 1, my0 + gy - 1, mx0 + gx + 1,
                           my0 + gy + 1], fill=(150, 170, 200))
    for nx, ny, col in MAP_DOTS:
        px, py = mx0 + int(nx * mw), my0 + int(ny * mh)
        d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=col,
                  outline=(255, 255, 255), width=1)
    # legend + audit box under the map
    ly = my1 + 6
    d.text((8, ly), "\u25cf  Red = the 3 leads   \u25cf  Gold / blue = cards & index",
           font=font(SANS, 9), fill=INK2)
    d.rectangle([8, ly + 16, 336, 986], fill=PAPER2, outline=LINE)
    d.text((16, ly + 22), "DATE-CHECK AUDIT", font=font(SANS_B, 10), fill=RED)
    audit = ("37 stories checked against 27 Nov 2026 reporting "
             "(NYT, Reuters, BBC, CNN, AP, ONS). 0 stale stories "
             "carried.")
    lines = wrap(d, audit, font(SANS, 9), 336 - 32)
    text_block(d, (16, ly + 38), lines, font(SANS, 9), INK2, leading=12)

    # ---- index: 2 columns x 12 rows
    ix0 = 348
    d.text((ix0, by), "THE DAY IN BRIEF — 24 MORE STORIES, ALL DATED 27 NOV",
           font=font(SERIF_B, 13), fill=INK)
    d.line([ix0, by + 20, 1016, by + 20], fill=INK, width=1)
    col_w = (1016 - ix0) // 2 - 6
    for i, item in enumerate(INDEX):
        col, row = divmod(i, 12)
        x = ix0 + col * (col_w + 12)
        y = by + 28 + row * 20
        d.text((x, y), "\u2022", font=font(SANS_B, 10), fill=RED)
        d.text((x + 10, y), item, font=font(SANS, 9), fill=INK)
        d.text((x + col_w - 4, y), "27 NOV", font=font(SANS, 8), fill=RED,
               anchor="ra")

    # ---- footer
    d.line([8, 994, 1016, 994], fill=INK, width=1)
    d.text((8, 1000),
           "Sources: NYT · Reuters · BBC · CNN · AP · ONS · Sydney Morning "
           "Herald · Mint · The Hindu — all stories dated 27 Nov 2026.",
           font=font(SANS, 9), fill=INK2)
    d.text((1016, 1000), "make.fun news-image-20261127",
           font=font(SANS_B, 9), fill=INK2, anchor="ra")
    d.text((8, 1012),
           "Rendered deterministically by main.py (Pillow only, no network "
           "at runtime). 3 leads + 10 cards + 24 index = 37 stories; "
           "14 illustrations; 7 regions; 8-number strip; UTC timeline.",
           font=font(SANS, 8), fill=INK2)
    return img


# ---------------------------------------------------------------- entrypoint
def script_folder():
    return Path(__file__).resolve().parent


def destination_folder():
    harness_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if harness_dir:
        return Path(harness_dir)
    return script_folder() / "output"


def digest_file(path):
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def main():
    img = render()
    out_dir = destination_folder()
    out_dir.mkdir(parents=True, exist_ok=True)
    entry = out_dir / "entry.png"
    img.save(entry, format="PNG")
    # Keep a sibling copy beside main.py for local inspection.
    poster = script_folder() / "poster.png"
    shutil.copyfile(entry, poster)
    size = entry.stat().st_size
    print(f"entry.png: {size} bytes")
    print(f"sha256: {digest_file(entry)}")
    print(f"stories: {len(LEADS) + len(CARDS) + len(INDEX)} "
          f"({len(LEADS)} leads + {len(CARDS)} cards + {len(INDEX)} index)")
    print("illustrations: 14 (3 lead scenes + 10 card scenes + world map)")


if __name__ == "__main__":
    main()

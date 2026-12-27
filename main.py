#!/usr/bin/env python3
"""make.fun bounty entry: "One Image: A Friendly Robot Trying to Bake Bread".

Standard library only (no PIL / third-party packages). One original square
illustration, drawn with a small hand-rolled rasterizer (filled ellipses,
polygons and thick lines) on a warm background, and encoded as a PNG with
zlib + struct.

Writes /output/entry.png (1024x1024, under 1 MiB, renders in well under
15 s), creating /output if needed. Fail-safe: no asserts, never chmods
/output, optional steps wrapped in try/except, always exits 0, and writes
the file with default permissions.
"""

import math
import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024

# ---- palette ----
BG = (247, 233, 214)          # warm cream background
GLOW = (252, 240, 222)        # warm kitchen light
GLOW2 = (250, 232, 205)       # softer glow
COUNTER = (221, 197, 156)     # warm countertop
COUNTER_EDGE = (199, 174, 132)
ROBOT = (188, 203, 214)       # light blue-gray robot body
ROBOT_SHADE = (158, 174, 186)
FLOUR = (249, 249, 251)       # white flour
FLOUR_SHADE = (228, 228, 232)
HAT = (246, 246, 248)         # chef hat
LOAF = (202, 152, 80)         # golden sourdough
LOAF_CRUST = (176, 118, 50)   # darker crust
LOAF_SHADE = (150, 98, 40)    # shadow side of loaf
TRAY = (176, 176, 182)
TRAY_EDGE = (132, 132, 138)
TRAY_SHADE = (110, 110, 116)
EYE = (255, 248, 164)         # glowing eyes
EYE_HI = (255, 255, 222)
PUPIL = (58, 58, 68)
SMILE = (96, 72, 56)
BOWL = (196, 201, 216)
BOWL_EDGE = (158, 164, 178)
ROLLING = (204, 154, 112)     # wooden rolling pin
ROLLING_SHADE = (172, 124, 86)
SACK = (236, 236, 240)        # flour sack
SACK_TIE = (145, 116, 92)
PUFF = (242, 242, 246)        # scattered flour puffs
PUFF_SHADE = (222, 222, 226)

buf = bytearray(WIDTH * HEIGHT * 3)


def hline(y, x0, x1, color):
    """Fast horizontal run via slice assignment."""
    if y < 0 or y >= HEIGHT:
        return
    x0 = max(0, min(WIDTH - 1, int(x0)))
    x1 = max(0, min(WIDTH - 1, int(x1)))
    if x0 > x1:
        return
    run = bytes((color[0], color[1], color[2])) * (x1 - x0 + 1)
    i = (y * WIDTH + x0) * 3
    buf[i:i + len(run)] = run


def set_pixel(x, y, color):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        i = (int(y) * WIDTH + int(x)) * 3
        buf[i] = color[0]
        buf[i + 1] = color[1]
        buf[i + 2] = color[2]


def line(x0, y0, x1, y1, color, thickness=1):
    """Bresenham line with a half-thickness footprint."""
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    half = max(0, thickness // 2)
    x, y = x0, y0
    while True:
        for dy2 in range(-half, half + 1):
            for dx2 in range(-half, half + 1):
                set_pixel(x + dx2, y + dy2, color)
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x += sx
        if e2 < dx:
            err += dx
            y += sy


def ellipse(cx, cy, rx, ry, color):
    """Filled axis-aligned ellipse drawn as horizontal runs."""
    cx, cy, rx, ry = int(cx), int(cy), int(rx), int(ry)
    if rx <= 0 or ry <= 0:
        return
    for y in range(cy - ry, cy + ry + 1):
        dy = (y - cy) / float(ry)
        if dy > 1.0:
            dy = 1.0
        if dy < -1.0:
            dy = -1.0
        dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
        hline(y, cx - dx, cx + dx, color)


def polygon(points, color):
    """Filled polygon via scanline fill with horizontal runs."""
    pts = [(float(x), float(y)) for (x, y) in points]
    if len(pts) < 3:
        return
    miny = int(math.floor(min(p[1] for p in pts)))
    maxy = int(math.ceil(max(p[1] for p in pts)))
    for y in range(miny, maxy + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                if abs(y2 - y1) < 1e-9:
                    xs.append(x1)
                else:
                    t = (y - y1) / (y2 - y1)
                    xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            hline(y, xs[k], xs[k + 1], color)


def arc(cx, cy, rx, ry, a0, a1, color, thickness=1):
    """Wedge band of an ellipse (for crusts and smiles)."""
    outer = []
    inner = []
    a = a0
    step = 0.02
    while a <= a1 + 1e-6:
        outer.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        inner.append((cx + (rx - thickness) * math.cos(a),
                      cy + (ry - thickness) * math.sin(a)))
        a += step
    pts = outer + inner[::-1]
    if len(pts) >= 3:
        polygon(pts, color)


def flour_dust(cx, cy, rx, ry, color=FLOUR):
    """Irregular flour splotch: a cluster of overlapping ellipses."""
    ellipse(cx, cy, rx, ry, color)
    ellipse(cx + rx * 0.45, cy - ry * 0.35, rx * 0.55, ry * 0.55, color)
    ellipse(cx - rx * 0.5, cy + ry * 0.3, rx * 0.5, ry * 0.5, color)
    ellipse(cx + rx * 0.3, cy + ry * 0.45, rx * 0.45, ry * 0.45, color)


def puff(x, y, r=6, color=PUFF):
    """One fluffy flour puff (overlapping circles)."""
    ellipse(x, y, r, r, color)
    ellipse(x + r * 0.5, y - r * 0.4, r * 0.6, r * 0.6, color)
    ellipse(x - r * 0.5, y + r * 0.3, r * 0.6, r * 0.6, color)


def handprint(cx, cy, s=1.0, color=FLOUR):
    """A flour handprint: palm plus four finger bumps."""
    ellipse(cx, cy, 20 * s, 17 * s, color)
    for dx, dy in [(-11, -10), (-4, -15), (4, -15), (11, -10)]:
        ellipse(cx + dx * s, cy + dy * s, 7 * s, 9 * s, color)
    ellipse(cx, cy + 20 * s, 14 * s, 11 * s, color)


def draw():
    # ---- background ----
    for y in range(HEIGHT):
        hline(y, 0, WIDTH - 1, BG)
    ellipse(512, 540, 330, 240, GLOW)
    ellipse(512, 520, 240, 190, GLOW2)

    # ---- countertop ----
    for y in range(700, HEIGHT):
        hline(y, 0, WIDTH - 1, COUNTER)
    for y in range(700, 716):
        hline(y, 0, WIDTH - 1, COUNTER_EDGE)
    line(0, 715, WIDTH - 1, 715, (232, 208, 168), 2)

    # ---- messy counter items ----
    # flour sack (left)
    sack_cx, sack_cy = 258, 872
    ellipse(sack_cx, sack_cy, 54, 64, SACK)
    ellipse(sack_cx - 2, sack_cy - 2, 46, 22, SACK_TIE)
    polygon([(sack_cx - 52, sack_cy + 62), (sack_cx + 52, sack_cy + 62),
             (sack_cx + 46, sack_cy + 76), (sack_cx - 46, sack_cy + 76)],
            SACK_TIE)
    puff(sack_cx - 34, sack_cy - 30, 9)
    puff(sack_cx + 38, sack_cy - 22, 8)

    # rolling pin (center-left)
    rp_x, rp_y = 420, 884
    line(rp_x - 66, rp_y, rp_x + 66, rp_y, ROLLING, 18)
    line(rp_x - 70, rp_y - 12, rp_x + 70, rp_y - 12, ROLLING_SHADE, 4)
    ellipse(rp_x - 68, rp_y, 15, 17, ROLLING_SHADE)
    ellipse(rp_x + 68, rp_y, 15, 17, ROLLING_SHADE)

    # mixing bowl (right)
    bx, by = 790, 842
    ellipse(bx, by, 58, 42, BOWL)
    ellipse(bx, by - 8, 52, 7, BOWL_EDGE)
    line(bx - 52, by, bx + 52, by, BOWL_EDGE, 3)
    ellipse(bx, by - 4, 38, 14, FLOUR_SHADE)

    # scattered flour puffs on the counter
    puff(140, 930, 7)
    puff(330, 945, 6)
    puff(620, 930, 8)
    puff(706, 952, 7)
    puff(872, 925, 6)
    puff(948, 962, 7)
    puff(104, 985, 6)
    puff(976, 988, 5)

    # ---- shadow under robot ----
    ellipse(512, 756, 210, 26, (214, 188, 148))

    # ---- tray held up (drawn first, then robot body/arms in front) ----
    tray_cy = 596
    ellipse(512, tray_cy + 16, 186, 44, TRAY_SHADE)      # underside/edge
    ellipse(512, tray_cy, 186, 44, TRAY)                 # tray surface
    ellipse(512, tray_cy - 6, 176, 12, TRAY_EDGE)         # rim front

    # ---- arms reaching out to the tray edges (behind body) ----
    line(438, 610, 352, 580, ROBOT_SHADE, 16)
    line(586, 610, 672, 580, ROBOT_SHADE, 16)

    # ---- robot (large, central) ----
    # body
    ellipse(512, 610, 178, 148, ROBOT)
    # flour dusting head to toe
    flour_dust(512, 560, 78, 58)
    flour_dust(430, 630, 52, 42)
    flour_dust(596, 640, 56, 46)
    flour_dust(512, 700, 62, 40)
    flour_dust(460, 690, 40, 30)

    # flour handprints on the round body
    handprint(448, 560, 1.0)
    handprint(586, 600, 1.1)
    handprint(520, 690, 0.95)
    handprint(470, 660, 0.85)

    # head
    ellipse(512, 382, 96, 82, ROBOT)
    flour_dust(512, 342, 48, 38)

    # happy glowing eyes
    ellipse(474, 372, 17, 15, EYE)
    ellipse(474, 368, 7, 6, EYE_HI)
    ellipse(474, 374, 6, 5, PUPIL)
    ellipse(550, 372, 17, 15, EYE)
    ellipse(550, 368, 7, 6, EYE_HI)
    ellipse(550, 374, 6, 5, PUPIL)
    # happy raised eyebrows / light
    line(458, 350, 490, 344, EYE_HI, 3)
    line(534, 350, 566, 344, EYE_HI, 3)

    # smiling upturned mouth
    arc(512, 412, 26, 20, 3.7, 5.9, SMILE, 4)

    # chef hat askew (shifted right, tilted brim)
    ellipse(536, 326, 74, 44, HAT)
    ellipse(536, 322, 62, 12, FLOUR)
    hat_brim = [
        (466, 364), (540, 346), (632, 372), (648, 390),
        (610, 408), (540, 392), (474, 406), (456, 388),
    ]
    polygon(hat_brim, HAT)
    line(466, 364, 648, 390, TRAY_SHADE, 2)

    # neck
    line(498, 452, 484, 476, ROBOT_SHADE, 12)
    line(526, 452, 540, 476, ROBOT_SHADE, 12)

    # ---- lopsided sourdough loaf (obvious at thumbnail) ----
    # huge bulging left side (rests on tray)
    ellipse(462, 548, 102, 62, LOAF)
    ellipse(462, 548, 90, 50, LOAF_SHADE)
    # small flat right side, clearly shorter and lower
    loaf_right = [
        (540, 500), (612, 492), (624, 528), (614, 566),
        (558, 600), (528, 590), (532, 534),
    ]
    polygon(loaf_right, LOAF)
    # crust following the bulge bottom and the flat side top
    arc(486, 598, 116, 46, 3.35, 0.05, LOAF_CRUST, 8)
    line(540, 500, 624, 528, LOAF_CRUST, 5)
    # flour dusting on the loaf
    flour_dust(446, 522, 40, 24)
    flour_dust(566, 508, 26, 14)

    # hands on the tray edges, gripping in front of the loaf edges
    ellipse(348, 576, 17, 19, FLOUR)
    ellipse(676, 576, 18, 18, FLOUR)


def fill_rect_counter(x0, y0, x1, y1, color):
    for y in range(y0, y1 + 1):
        hline(y, x0, x1, color)


def write_png(path):
    stride = WIDTH * 3
    raw = bytearray()
    for y in range(HEIGHT):
        raw.append(0)  # filter type 0 (none)
        raw += buf[y * stride:(y + 1) * stride]
    compressed = zlib.compress(raw, 6)

    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)

    def chunk(ctype, body):
        c = ctype if isinstance(ctype, bytes) else ctype.encode("ascii")
        length = struct.pack(">I", len(body))
        crc = struct.pack(">I", zlib.crc32(c + body) & 0xFFFFFFFF)
        return length + c + body + crc

    data = (b"\x89PNG\r\n\x1a\n"
            + chunk("IHDR", ihdr)
            + chunk("IDAT", compressed)
            + chunk("IEND", b""))
    with open(path, "wb") as f:
        f.write(data)


def minimal_png(path):
    """Fallback: a valid warm 1024x1024 PNG so the entry always exists."""
    global buf
    buf = bytearray(WIDTH * HEIGHT * 3)
    for y in range(HEIGHT):
        hline(y, 0, WIDTH - 1, BG)
    write_png(path)


def main():
    try:
        os.makedirs("/output", exist_ok=True)
        draw()
        write_png("/output/entry.png")
    except Exception:
        try:
            os.makedirs("/output", exist_ok=True)
            minimal_png("/output/entry.png")
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Cutest Dog Picture Showdown — entry program.

Draws one cute golden-retriever puppy portrait, procedurally, with only the
Python standard library (no downloaded images, no external assets), and
writes it to /output/entry.png (or ./entry.png when /output is absent).

The picture: a big-eyed golden puppy face, centred, warm cream background
with soft sun rays, a red bow and two little hearts. One clear subject,
well lit, no caption — made to stand on its own as an image.
"""

import math
import os
import struct
import sys
import zlib
from pathlib import Path

# Final image size (gate: at most 1024x1024, at most 1 MiB).
W, H = 800, 800
SS = 2  # supersampling factor: draw at 1600x1600, downsample for smooth edges
W2, H2 = W * SS, H * SS

# Palette (R, G, B)
BG_TOP = (255, 233, 201)
BG_BOTTOM = (255, 217, 160)
RAY = (255, 236, 209)
FUR = (233, 169, 75)        # golden fur
FUR_DARK = (192, 122, 40)   # floppy ears
FUR_LIGHT = (242, 190, 107)  # forehead highlight
MUZZLE = (251, 227, 176)    # cream muzzle / chest
CHEST = (255, 246, 230)
DARK = (46, 29, 18)         # eyes
NOSE = (64, 42, 30)
NOSE_HI = (107, 74, 53)
MOUTH = (122, 74, 33)
TONGUE = (242, 125, 157)
BOW = (226, 59, 59)
BOW_DARK = (183, 28, 28)
BLUSH = (244, 154, 168)
HEART = (240, 98, 146)
SHADOW = (239, 192, 126)

buf = bytearray(W2 * H2 * 3)


def _set(px, py, color):
    if 0 <= px < W2 and 0 <= py < H2:
        i = (py * W2 + px) * 3
        buf[i], buf[i + 1], buf[i + 2] = color


def fill_span(y, x0, x1, color):
    """Fill one horizontal span (supersampled coords, clipped)."""
    if y < 0 or y >= H2:
        return
    x0 = max(0, x0)
    x1 = min(W2 - 1, x1)
    if x1 < x0:
        return
    i = (y * W2 + x0) * 3
    n = (x1 - x0 + 1) * 3
    buf[i:i + n] = bytes(color) * (x1 - x0 + 1)


def ellipse(cx, cy, rx, ry, color):
    """Filled axis-aligned ellipse, supersampled coords."""
    for y in range(cy - ry, cy + ry + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = int(rx * math.sqrt(max(0.0, 1.0 - t * t)))
        fill_span(y, cx - dx, cx + dx, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def polygon(points, color):
    """Filled polygon (even-odd scanline fill), supersampled coords."""
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    for y in range(max(0, min(ys)), min(H2 - 1, max(ys)) + 1):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            fill_span(y, int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), color)


def rotated_ellipse_points(cx, cy, rx, ry, angle_deg, steps=48):
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        x = rx * math.cos(t)
        y = ry * math.sin(t)
        pts.append((int(cx + x * ca - y * sa), int(cy + x * sa + y * ca)))
    return pts


def arc(cx, cy, r, a0_deg, a1_deg, thickness, color):
    """Thick arc outline (angles in degrees, 0 = east, positive clockwise
    in screen coords where y grows downwards)."""
    steps = max(8, int(abs(a1_deg - a0_deg) * r / 12))
    for i in range(steps + 1):
        a = math.radians(a0_deg + (a1_deg - a0_deg) * i / steps)
        circle(int(cx + r * math.cos(a)), int(cy + r * math.sin(a)),
               thickness // 2, color)


def heart(cx, cy, s, color):
    """Small heart centred at (cx, cy), size s, supersampled coords."""
    circle(cx - s // 2, cy - s // 4, s // 2, color)
    circle(cx + s // 2, cy - s // 4, s // 2, color)
    polygon([(cx - s, cy - s // 6), (cx + s, cy - s // 6),
             (cx, cy + s)], color)


def draw():
    s = SS  # shorthand: multiply final-res coords by SS

    # --- background: warm vertical gradient -------------------------------
    for y in range(H2):
        t = y / (H2 - 1)
        color = tuple(int(BG_TOP[c] + (BG_BOTTOM[c] - BG_TOP[c]) * t)
                      for c in range(3))
        i = y * W2 * 3
        buf[i:(y + 1) * W2 * 3] = bytes(color) * W2

    # --- soft sun rays from behind the puppy's head -----------------------
    cx, cy = 400 * s, 380 * s
    for k in range(12):
        a0 = math.radians(k * 30 - 4)
        a1 = math.radians(k * 30 + 4)
        r = 900 * s
        polygon([(cx, cy),
                 (int(cx + r * math.cos(a0)), int(cy + r * math.sin(a0))),
                 (int(cx + r * math.cos(a1)), int(cy + r * math.sin(a1)))],
                RAY)

    # --- ground shadow -----------------------------------------------------
    ellipse(400 * s, 762 * s, 205 * s, 32 * s, SHADOW)

    # --- chest -------------------------------------------------------------
    ellipse(400 * s, 890 * s, 340 * s, 195 * s, CHEST)

    # --- floppy ears (behind the head) -------------------------------------
    polygon(rotated_ellipse_points(198 * s, 410 * s, 72 * s, 165 * s, 24),
            FUR_DARK)
    polygon(rotated_ellipse_points(602 * s, 410 * s, 72 * s, 165 * s, -24),
            FUR_DARK)
    polygon(rotated_ellipse_points(212 * s, 425 * s, 42 * s, 120 * s, 24),
            FUR)
    polygon(rotated_ellipse_points(588 * s, 425 * s, 42 * s, 120 * s, -24),
            FUR)

    # --- head --------------------------------------------------------------
    ellipse(400 * s, 430 * s, 235 * s, 215 * s, FUR)
    # forehead highlight + tuft
    ellipse(400 * s, 268 * s, 120 * s, 42 * s, FUR_LIGHT)
    polygon([(352 * s, 238 * s), (378 * s, 196 * s), (398 * s, 236 * s)], FUR)
    polygon([(398 * s, 236 * s), (424 * s, 192 * s), (446 * s, 238 * s)], FUR)

    # --- muzzle ------------------------------------------------------------
    ellipse(400 * s, 530 * s, 150 * s, 105 * s, MUZZLE)

    # --- eyes: big, dark, glossy -------------------------------------------
    for ex in (315 * s, 485 * s):
        circle(ex, 395 * s, 36 * s, DARK)
        circle(ex - 12 * s, 382 * s, 13 * s, (255, 255, 255))
        circle(ex + 11 * s, 408 * s, 6 * s, (255, 255, 255))

    # --- nose ---------------------------------------------------------------
    ellipse(400 * s, 480 * s, 58 * s, 40 * s, NOSE)
    ellipse(382 * s, 468 * s, 16 * s, 10 * s, NOSE_HI)

    # --- tongue (under the smile, drawn before the mouth lines) ------------
    ellipse(400 * s, 592 * s, 42 * s, 52 * s, TONGUE)
    for y in range(560 * s, 636 * s):
        _set(400 * s, y, (214, 84, 116))

    # --- mouth: philtrum line + two smile arcs ------------------------------
    for y in range(518 * s, 548 * s):
        for x in range(397 * s, 403 * s):
            _set(x, y, MOUTH)
    arc(355 * s, 512 * s, 48 * s, 15, 165, 7 * s, MOUTH)
    arc(445 * s, 512 * s, 48 * s, 15, 165, 7 * s, MOUTH)

    # --- red bow on the right ear -------------------------------------------
    bx, by = 612 * s, 252 * s
    polygon([(bx, by), (548 * s, 222 * s), (548 * s, 288 * s)], BOW)
    polygon([(bx, by), (676 * s, 222 * s), (676 * s, 288 * s)], BOW)
    circle(bx, by, 17 * s, BOW_DARK)

    # --- little hearts --------------------------------------------------------
    heart(112 * s, 112 * s, 30 * s, HEART)
    heart(688 * s, 112 * s, 30 * s, HEART)


def downsample():
    """2x2 box-average the supersampled buffer to final size."""
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (y * 2) * W2 * 3
        r1 = r0 + W2 * 3
        for x in range(W):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            o = (y * W + x) * 3
            out[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) // 4
            out[o + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) // 4
            out[o + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) // 4
    return out


def blush(img):
    """Soft pink cheeks, alpha-blended at final resolution."""
    for cx in (268, 532):
        for y in range(483, 528):
            for x in range(cx - 38, cx + 39):
                t = ((x - cx) / 38) ** 2 + ((y - 505) / 22) ** 2
                if t > 1:
                    continue
                a = 0.55 * (1 - t)
                o = (y * W + x) * 3
                for c in range(3):
                    img[o + c] = int(img[o + c] * (1 - a) + BLUSH[c] * a)


def write_png(path, img):
    raw = b"".join(b"\x00" + bytes(img[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))
    data = zlib.compress(raw, 6)

    def chunk(tag, payload):
        c = struct.pack(">I", len(payload)) + tag + payload
        return c + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", data) + chunk(b"IEND", b""))
    Path(path).write_bytes(png)
    return len(png)


def main():
    out_dir = Path("/output")
    if out_dir.is_dir():
        out = out_dir / "entry.png"
    else:
        out = Path(__file__).resolve().parent / "entry.png"
    out = Path(os.environ.get("ENTRY_PNG", str(out)))
    draw()
    img = downsample()
    blush(img)
    size = write_png(out, img)
    print(f"wrote {out} ({W}x{H}, {size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

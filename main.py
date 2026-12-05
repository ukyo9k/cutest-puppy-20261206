#!/usr/bin/env python3
"""Draw the Cutest Puppy — make.fun bounty entry.

Pure Python 3 standard library (no third-party packages, no network).
Renders a cute cartoon puppy portrait procedurally — every shape is drawn
with code (circles, ellipses, polygons, bezier curves) onto a pixel buffer
at 2x supersampling, downsampled to 1024x1024, and encoded as PNG with zlib.

Writes only /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png locally).
"""

import math
import os
import struct
import zlib

S = 2                      # supersampling factor
W, H = 1024, 1024          # final size
RW, RH = W * S, H * S      # render size

# ---------------------------------------------------------------- palette
CREAM_TOP = (255, 246, 232)
CREAM_BOT = (255, 224, 188)
BACKDROP = (255, 231, 194)
BACKDROP_RING = (247, 205, 142)
FUR = (240, 186, 96)       # golden puppy fur
FUR_DARK = (224, 169, 78)  # tuft / shading
FUR_LIGHT = (251, 227, 176)
EAR = (176, 110, 52)       # floppy ears, caramel brown
EAR_INNER = (217, 142, 106)
MUZZLE = (255, 246, 220)
EYE = (43, 26, 18)
NOSE = (74, 44, 32)
TONGUE = (242, 125, 141)
TONGUE_DARK = (217, 95, 112)
BLUSH = (242, 160, 160)
COLLAR = (217, 79, 61)
TAG = (242, 193, 78)
HEART = (244, 114, 140)
WHITE = (255, 255, 255)
SHADOW = (214, 164, 110)
BROWN_LINE = (120, 74, 38)


def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.s = S  # render scale: all draw coords are in 1024-space
        self.buf = bytearray(w * h * 3)

    def _idx(self, x, y):
        return (y * self.w + x) * 3

    def set(self, x, y, color, alpha=1.0):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = self._idx(x, y)
            if alpha >= 1.0:
                self.buf[i], self.buf[i + 1], self.buf[i + 2] = color
            else:
                inv = 1.0 - alpha
                self.buf[i] = round(self.buf[i] * inv + color[0] * alpha)
                self.buf[i + 1] = round(self.buf[i + 1] * inv + color[1] * alpha)
                self.buf[i + 2] = round(self.buf[i + 2] * inv + color[2] * alpha)

    def hline(self, x0, x1, y, color, alpha=1.0):
        """Fill one horizontal span, clipped."""
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(math.ceil(x0)))
        x1 = min(self.w - 1, int(math.floor(x1)))
        if x1 < x0:
            return
        i = self._idx(x0, y)
        n = x1 - x0 + 1
        if alpha >= 1.0:
            self.buf[i:i + n * 3] = bytes(color) * n
        else:
            inv = 1.0 - alpha
            r, g, b = color
            for k in range(n):
                j = i + k * 3
                self.buf[j] = round(self.buf[j] * inv + r * alpha)
                self.buf[j + 1] = round(self.buf[j + 1] * inv + g * alpha)
                self.buf[j + 2] = round(self.buf[j + 2] * inv + b * alpha)

    def vgradient(self, top, bottom):
        for y in range(self.h):
            c = lerp(top, bottom, y / max(1, self.h - 1))
            i = y * self.w * 3
            self.buf[i:i + self.w * 3] = bytes(c) * self.w

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        # inputs are in 1024-space; scale up to the render buffer
        s = self.s
        cx, cy, rx, ry = cx * s, cy * s, rx * s, ry * s
        y0 = max(0, int(math.ceil(cy - ry)))
        y1 = min(self.h - 1, int(math.floor(cy + ry)))
        for y in range(y0, y1 + 1):
            dy = (y - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
            self.hline(cx - dx, cx + dx, y, color, alpha)

    def poly(self, pts, color, alpha=1.0):
        """Scanline polygon fill (even-odd). pts: list of (x, y)."""
        s = self.s
        pts = [(x * s, y * s) for (x, y) in pts]
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.ceil(min(ys))))
        y1 = min(self.h - 1, int(math.floor(max(ys))))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if (y1p <= y < y2p) or (y2p <= y < y1p):
                    t = (y - y1p) / (y2p - y1p)
                    xs.append(x1 + t * (x2 - x1))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.hline(xs[k], xs[k + 1], y, color, alpha)

    def ellipse_poly(self, cx, cy, rx, ry, rot_deg, color, alpha=1.0, steps=72):
        """Rotated ellipse, drawn as a filled polygon."""
        rot = math.radians(rot_deg)
        co, si = math.cos(rot), math.sin(rot)
        pts = []
        for i in range(steps):
            t = 2 * math.pi * i / steps
            x = rx * math.cos(t)
            y = ry * math.sin(t)
            pts.append((cx + x * co - y * si, cy + x * si + y * co))
        self.poly(pts, color, alpha)

    def thick_line(self, x0, y0, x1, y1, width, color, alpha=1.0):
        """Round-capped thick line via sampled circles."""
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(2, int(dist / (width * 0.25)) + 1)
        r = width / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color, alpha)

    def quad(self, x0, y0, cx, cy, x1, y1, width, color, alpha=1.0):
        """Thick quadratic bezier curve."""
        steps = 48
        px, py = x0, y0
        for i in range(1, steps + 1):
            t = i / steps
            u = 1 - t
            x = u * u * x0 + 2 * u * t * cx + t * t * x1
            y = u * u * y0 + 2 * u * t * cy + t * t * y1
            self.thick_line(px, py, x, y, width, color, alpha)
            px, py = x, y

    def heart(self, cx, cy, size, color, alpha=1.0):
        """A little heart: two circles + a triangle."""
        r = size * 0.52
        self.circle(cx - r * 0.55, cy - r * 0.45, r, color, alpha)
        self.circle(cx + r * 0.55, cy - r * 0.45, r, color, alpha)
        self.poly([(cx - r * 1.35, cy - r * 0.1),
                   (cx + r * 1.35, cy - r * 0.1),
                   (cx, cy + size)], color, alpha)

    def sparkle(self, cx, cy, size, color, alpha=0.95):
        """Four-point star sparkle."""
        w = size * 0.28
        self.poly([(cx, cy - size), (cx + w, cy - w), (cx + size, cy),
                   (cx + w, cy + w), (cx, cy + size), (cx - w, cy + w),
                   (cx - size, cy), (cx - w, cy - w)], color, alpha)

    def paw_print(self, cx, cy, size, color, alpha=0.16):
        """A faint paw print: one big pad + three toes."""
        self.ellipse(cx, cy, size * 0.62, size * 0.48, color, alpha)
        for dx, dy in ((-0.55, -0.62), (0.0, -0.78), (0.55, -0.62)):
            self.ellipse(cx + dx * size, cy + dy * size,
                         size * 0.26, size * 0.32, color, alpha)


def draw(c):
    # --- background: warm cream gradient -------------------------------
    c.vgradient(CREAM_TOP, CREAM_BOT)

    # faint paw prints in the corners
    c.paw_print(150, 130, 46, SHADOW)
    c.paw_print(880, 120, 40, SHADOW)
    c.paw_print(120, 900, 40, SHADOW)
    c.paw_print(905, 895, 46, SHADOW)

    # --- soft backdrop disc behind the puppy ---------------------------
    c.circle(512, 500, 452, BACKDROP_RING)
    c.circle(512, 500, 438, BACKDROP)
    # polka dots on the backdrop
    for (dx, dy, r) in ((-330, -260, 16), (330, -260, 16), (-380, 60, 12),
                        (380, 60, 12), (-300, 300, 14), (300, 300, 14),
                        (0, -380, 13), (-150, -330, 10), (150, -330, 10)):
        c.circle(512 + dx, 500 + dy, r, WHITE, 0.35)

    # floating hearts
    c.heart(150, 210, 34, HEART, 0.85)
    c.heart(884, 190, 28, HEART, 0.85)
    c.heart(920, 700, 24, HEART, 0.7)
    c.sparkle(300, 300, 18, WHITE)
    c.sparkle(730, 285, 15, WHITE)

    # soft ground shadow
    c.ellipse(512, 985, 300, 34, SHADOW, 0.35)

    # --- tail: fluffy, wagging up on the right -------------------------
    for i, (tx, ty, tr) in enumerate([(728, 878, 44), (772, 832, 48),
                                      (810, 782, 44), (836, 728, 36),
                                      (848, 682, 28)]):
        col = FUR_LIGHT if i == 4 else FUR
        c.circle(tx, ty, tr, col)

    # --- body ----------------------------------------------------------
    c.ellipse(512, 850, 215, 145, FUR)
    c.ellipse(512, 885, 140, 100, FUR_LIGHT)   # cream belly

    # --- floppy ears (behind the head) ---------------------------------
    c.ellipse_poly(255, 520, 95, 185, -18, EAR)
    c.ellipse_poly(769, 520, 95, 185, 18, EAR)
    # inner ear peeking out below the head
    c.ellipse_poly(258, 560, 52, 110, -18, EAR_INNER)
    c.ellipse_poly(766, 560, 52, 110, 18, EAR_INNER)

    # --- head ----------------------------------------------------------
    c.ellipse(512, 470, 305, 285, FUR)
    # cheek fluff: little scallops along the lower head edge
    for (fx, fy, fr) in ((300, 660, 46), (724, 660, 46)):
        c.circle(fx, fy, fr, FUR)

    # head tuft / cowlick on top
    c.circle(470, 196, 40, FUR_DARK)
    c.circle(512, 178, 44, FUR_DARK)
    c.circle(556, 196, 40, FUR_DARK)
    c.circle(512, 196, 52, FUR)  # softens the tuft into the head

    # --- muzzle --------------------------------------------------------
    c.ellipse(512, 615, 175, 105, MUZZLE)

    # --- eyes: huge, glossy, dark --------------------------------------
    for ex in (395, 629):
        c.circle(ex, 470, 62, EYE)
        c.circle(ex - 20, 448, 20, WHITE)      # big shine
        c.circle(ex + 16, 492, 8, WHITE)       # small shine
    # happy raised eyebrows
    c.quad(350, 392, 395, 360, 440, 384, 14, FUR_DARK)
    c.quad(584, 384, 629, 360, 674, 392, 14, FUR_DARK)

    # --- blush cheeks ----------------------------------------------------
    c.ellipse(332, 588, 50, 28, BLUSH, 0.55)
    c.ellipse(692, 588, 50, 28, BLUSH, 0.55)

    # --- nose: soft rounded triangle, shiny -----------------------------
    c.poly([(462, 552), (562, 552), (512, 606)], NOSE)
    c.circle(470, 556, 16, NOSE)
    c.circle(554, 556, 16, NOSE)
    c.circle(512, 602, 14, NOSE)
    c.ellipse(494, 564, 16, 9, WHITE, 0.85)

    # philtrum + mouth
    c.thick_line(512, 606, 512, 636, 8, NOSE)
    c.quad(512, 636, 478, 668, 448, 656, 9, NOSE)
    c.quad(512, 636, 546, 668, 576, 656, 9, NOSE)

    # --- tongue sticking out, happy --------------------------------------
    c.ellipse(512, 692, 52, 56, TONGUE)
    c.ellipse(512, 676, 52, 40, TONGUE)        # joins tongue to mouth
    c.thick_line(512, 668, 512, 736, 6, TONGUE_DARK, 0.8)

    # freckles on the muzzle
    for (fx, fy) in ((420, 640), (448, 660), (604, 640), (576, 660),
                     (404, 610), (620, 610)):
        c.circle(fx, fy, 5, BROWN_LINE, 0.5)

    # --- collar with a gold heart tag --------------------------------------
    c.quad(356, 716, 512, 786, 668, 716, 34, COLLAR)
    c.circle(512, 800, 30, TAG)
    c.heart(512, 806, 15, COLLAR)

    # --- front paws with toe beans -----------------------------------------
    for px in (415, 609):
        c.ellipse(px, 955, 80, 54, FUR)
        c.ellipse(px, 948, 62, 40, FUR_LIGHT)
        # three little toe beans
        for dx in (-34, 0, 34):
            c.ellipse(px + dx, 968, 13, 17, (232, 150, 150), 0.9)
        # toe separator lines
        for dx in (-20, 20):
            c.thick_line(px + dx, 938, px + dx, 958, 5, BROWN_LINE, 0.4)


def downsample(src, w, h, factor):
    """Average factor x factor blocks of a bytearray RGB image."""
    out = bytearray(w * h * 3)
    sw = w * factor
    for y in range(h):
        for x in range(w):
            r = g = b = 0
            for dy in range(factor):
                base = ((y * factor + dy) * sw + x * factor) * 3
                for dx in range(factor):
                    i = base + dx * 3
                    r += src[i]
                    g += src[i + 1]
                    b += src[i + 2]
            n = factor * factor
            o = (y * w + x) * 3
            out[o] = r // n
            out[o + 1] = g // n
            out[o + 2] = b // n
    return out


def png_bytes(rgb, w, h):
    def chunk(tag, data):
        c = tag + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)  # filter: none
        raw += rgb[y * stride:(y + 1) * stride]
    idat = zlib.compress(bytes(raw), 9)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    canvas = Canvas(RW, RH)
    draw(canvas)
    rgb = downsample(canvas.buf, W, H, S)
    data = png_bytes(rgb, W, H)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print(f"wrote {path}: {len(data)} bytes, {W}x{H}")


if __name__ == "__main__":
    main()

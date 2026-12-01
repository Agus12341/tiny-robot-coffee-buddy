#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy Art Jam - entry program (stdlib-only rewrite).

Draws one 1024x1024 PNG of a tiny robot buddy holding a cup of coffee.
No third-party imports: the picture is rasterised by hand into an RGB
framebuffer (scanline span fills for ellipses and rounded rectangles,
stamp circles for thick strokes, per-pixel blends for the soft parts),
rendered at 2x and box-downscaled for anti-aliasing, then written out
with a small PNG encoder built on zlib + struct.

Run it:
    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py

With no MAKEFUN_OUTPUT_DIR set it writes to /output, as in the grader.
The output is /output/entry.png (1024x1024, under the 1 MiB gate).
"""

import math
import os
import struct
import zlib

SS = 2                     # supersample factor
W = 1024                   # final canvas side
RW = W * SS                # render canvas side
N3 = RW * 3                # render row stride in bytes
buf = bytearray(RW * N3)

# Warm cafe palette
COCOA = (110, 74, 47)          # outlines
BG_TOP = (255, 237, 203)
BG_MID = (255, 217, 168)
BG_BOT = (255, 201, 143)
GLOW = (255, 246, 220)
IVORY = (255, 251, 242)
IVORY_SHADE = (241, 223, 194)
FACE = (255, 233, 214)
FACE_LINE = (232, 199, 164)
EYE = (74, 46, 31)
CHEEK = (255, 160, 138)
CHEEK_ON_FACE = (255, 176, 154)   # CHEEK at alpha 200 over FACE
CORAL = (255, 122, 89)
CORAL_DARK = (232, 93, 61)
MUSTARD = (255, 181, 46)
COFFEE = (122, 67, 34)
COFFEE_LIGHT = (150, 92, 48)
COFFEE_DARK = (66, 36, 16)
CREAM = (255, 243, 224)
WHITE = (255, 255, 255)
FLOOR = (243, 183, 128)
FLOOR_LINE = (250, 199, 148)
RUG_OUT = (246, 169, 124)
RUG_IN = (249, 186, 143)
SHADOW = (120, 66, 26)
TONGUE = (214, 106, 84)
ANT_HL = (255, 196, 178)
HEART_HL = (255, 205, 190)
SPARK = (255, 214, 140)


def _cb(rgb):
    return bytes(rgb)


def span(y, x0, x1, cb):
    """Fill one horizontal span, render-space pixel coords, inclusive."""
    if y < 0 or y >= RW:
        return
    if x0 < 0:
        x0 = 0
    if x1 >= RW:
        x1 = RW - 1
    if x1 < x0:
        return
    base = y * N3 + x0 * 3
    n = x1 - x0 + 1
    buf[base:base + 3 * n] = cb * n


def blend_span(y, x0, x1, rgb, alpha):
    """Alpha-blend a solid colour over one span, render-space coords."""
    if y < 0 or y >= RW or alpha <= 0:
        return
    if x0 < 0:
        x0 = 0
    if x1 >= RW:
        x1 = RW - 1
    if x1 < x0:
        return
    inv = 255 - alpha
    r, g, b = rgb
    base = y * N3 + x0 * 3
    end = base + (x1 - x0 + 1) * 3
    for i in range(base, end, 3):
        buf[i] = (r * alpha + buf[i] * inv) // 255
        buf[i + 1] = (g * alpha + buf[i + 1] * inv) // 255
        buf[i + 2] = (b * alpha + buf[i + 2] * inv) // 255


def fill_rect(x0, y0, x1, y1, rgb):
    """Filled rectangle, 1024-space coords."""
    cb = _cb(rgb)
    X0, X1 = int(x0 * SS), int(x1 * SS)
    for y in range(int(y0 * SS), int(y1 * SS)):
        span(y, X0, X1, cb)


def fill_ellipse(cx, cy, rx, ry, rgb, ymin=None):
    """Filled ellipse, 1024-space centre/radii; ymin clips rows (1024-space)."""
    cb = _cb(rgb)
    cxr, cyr, rxr, ryr = cx * SS, cy * SS, rx * SS, ry * SS
    y_lo = int(cyr - ryr)
    y_hi = int(cyr + ryr)
    if ymin is not None:
        y_lo = max(y_lo, int(ymin * SS))
    for y in range(y_lo, y_hi + 1):
        dy = (y + 0.5 - cyr) / ryr
        if dy <= -1.0 or dy >= 1.0:
            continue
        hw = rxr * math.sqrt(1.0 - dy * dy)
        span(y, int(cxr - hw), int(cxr + hw), cb)


def blend_ellipse(cx, cy, rx, ry, rgb, alpha, falloff=False):
    """Per-pixel alpha-blended ellipse, 1024-space."""
    cxr, cyr, rxr, ryr = cx * SS, cy * SS, rx * SS, ry * SS
    for y in range(int(cyr - ryr), int(cyr + ryr) + 1):
        dy = (y + 0.5 - cyr) / ryr
        if dy <= -1.0 or dy >= 1.0:
            continue
        hw = rxr * math.sqrt(1.0 - dy * dy)
        x0, x1 = int(cxr - hw), int(cxr + hw)
        if not falloff:
            blend_span(y, x0, x1, rgb, alpha)
        else:
            inv_r = 255 - alpha
            r, g, b = rgb
            base = y * N3
            for x in range(max(x0, 0), min(x1, RW - 1) + 1):
                dx = (x + 0.5 - cxr) / rxr
                q = 1.0 - (dx * dx + dy * dy)
                a = int(alpha * q * q)
                if a <= 0:
                    continue
                ia = 255 - a
                i = base + x * 3
                buf[i] = (r * a + buf[i] * ia) // 255
                buf[i + 1] = (g * a + buf[i + 1] * ia) // 255
                buf[i + 2] = (b * a + buf[i + 2] * ia) // 255


def fill_rrect(x0, y0, x1, y1, r, rgb):
    """Filled rounded rectangle, 1024-space coords."""
    cb = _cb(rgb)
    X0, Y0, X1, Y1, R = x0 * SS, y0 * SS, x1 * SS, y1 * SS, r * SS
    for y in range(int(Y0), int(Y1) + 1):
        yc = y + 0.5
        if yc < Y0 + R:
            d = (Y0 + R) - yc
            inset = R - math.sqrt(max(0.0, R * R - d * d))
        elif yc > Y1 - R:
            d = yc - (Y1 - R)
            inset = R - math.sqrt(max(0.0, R * R - d * d))
        else:
            inset = 0.0
        span(y, int(X0 + inset), int(X1 - inset), cb)


def outlined_rrect(x0, y0, x1, y1, r, w, fill, line):
    fill_rrect(x0, y0, x1, y1, r, line)
    fill_rrect(x0 + w, y0 + w, x1 - w, y1 - w, max(r - w, 0.5), fill)


def outlined_ellipse(cx, cy, rx, ry, w, fill, line):
    fill_ellipse(cx, cy, rx, ry, line)
    fill_ellipse(cx, cy, rx - w, ry - w, fill)


def fill_poly(pts, rgb):
    """Scanline even-odd polygon fill, points in 1024-space."""
    cb = _cb(rgb)
    P = [(x * SS, y * SS) for (x, y) in pts]
    ys = [p[1] for p in P]
    n = len(P)
    for y in range(int(min(ys)), int(max(ys)) + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            xa, ya = P[i]
            xb, yb = P[(i + 1) % n]
            if (ya <= yc < yb) or (yb <= yc < ya):
                xs.append(xa + (yc - ya) * (xb - xa) / (yb - ya))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            span(y, int(xs[k]), int(xs[k + 1]), cb)


def thick_line(pts, rgb, width):
    """Polyline drawn as filled circles stamped along each segment."""
    r = width / 2.0
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        dist = math.hypot(bx - ax, by - ay)
        steps = max(1, int(dist / 2.0))
        for k in range(steps + 1):
            t = k / steps
            fill_ellipse(ax + (bx - ax) * t, ay + (by - ay) * t, r, r, rgb)


def blend_thick_line(pts, rgb, width, alpha):
    """Polyline drawn as alpha-blended circles stamped along segments."""
    r = width / 2.0
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        dist = math.hypot(bx - ax, by - ay)
        steps = max(1, int(dist / 2.0))
        for k in range(steps + 1):
            t = k / steps
            blend_ellipse(ax + (bx - ax) * t, ay + (by - ay) * t,
                          r, r, rgb, alpha)


def arc_line(cx, cy, rx, ry, a0, a1, rgb, width):
    """An elliptical arc (PIL angle convention) drawn as stamped circles."""
    r = width / 2.0
    arc_len = math.radians(abs(a1 - a0)) * (rx + ry) / 2.0
    steps = max(2, int(arc_len / 2.5))
    for k in range(steps + 1):
        th = math.radians(a0 + (a1 - a0) * k / steps)
        fill_ellipse(cx + rx * math.cos(th), cy + ry * math.sin(th),
                     r, r, rgb)


def heart_pts(cx, cy, r):
    """The classic parametric heart, as a polygon in 1024-space."""
    pts = []
    for deg in range(0, 360, 3):
        t = math.radians(deg)
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * r / 17.0, cy - y * r / 17.0))
    return pts


def grad_color(t):
    """Background gradient colour at t in [0, 1] down the canvas."""
    if t < 0.55:
        a, b, k = BG_TOP, BG_MID, t / 0.55
    else:
        a, b, k = BG_MID, BG_BOT, (t - 0.55) / 0.45
    return (int(a[0] + (b[0] - a[0]) * k),
            int(a[1] + (b[1] - a[1]) * k),
            int(a[2] + (b[2] - a[2]) * k))


def draw_background():
    for y in range(RW):
        cb = _cb(grad_color(y / (RW - 1)))
        buf[y * N3:(y + 1) * N3] = cb * RW


def draw_glow():
    """Soft light halo behind the character: a big ellipse whose alpha
    falls smoothly to zero at the rim, composited over the gradient
    (its only underlay, so each row segment blends against that row's
    gradient colour) in radial bands."""
    cx, cy, rx, ry = 512.0, 410.0, 402.0, 400.0
    bands = 28
    r_out = 1.18
    for y in range(int((cy - ry * r_out) * SS), int((cy + ry * r_out) * SS) + 1):
        dy = (y / SS - cy) / ry
        if dy * dy >= r_out * r_out:
            continue
        base_col = grad_color(y / (RW - 1))
        for k in range(bands, 0, -1):
            rho_hi = r_out * k / bands
            rho_lo = r_out * (k - 1) / bands
            if rho_hi * rho_hi <= dy * dy:
                continue
            u = (r_out - (rho_hi + rho_lo) / 2.0) / 0.55
            u = min(1.0, max(0.0, u))
            a = int(110 * u * u * (3.0 - 2.0 * u))
            if a <= 0:
                continue
            inv = 255 - a
            col = ((GLOW[0] * a + base_col[0] * inv) // 255,
                   (GLOW[1] * a + base_col[1] * inv) // 255,
                   (GLOW[2] * a + base_col[2] * inv) // 255)
            cb = _cb(col)
            x_hi = rx * math.sqrt(rho_hi * rho_hi - dy * dy)
            if rho_lo * rho_lo <= dy * dy:
                span(y, int((cx - x_hi) * SS), int((cx + x_hi) * SS), cb)
            else:
                x_lo = rx * math.sqrt(rho_lo * rho_lo - dy * dy)
                span(y, int((cx - x_hi) * SS), int((cx - x_lo) * SS), cb)
                span(y, int((cx + x_lo) * SS), int((cx + x_hi) * SS), cb)


def draw_bean(cx, cy, r, ang_deg):
    """One coffee bean: a rotated ellipse with a cocoa rim and the
    curved centre crease, tested per pixel in its local frame."""
    th = math.radians(ang_deg)
    co, si = math.cos(th), math.sin(th)
    R = r * 1.35
    cb_coffee, cb_cocoa, cb_dark = _cb(COFFEE), _cb(COCOA), _cb(COFFEE_DARK)
    for sy in range(int((cy - R) * SS), int((cy + R) * SS) + 1):
        for sx in range(int((cx - R) * SS), int((cx + R) * SS) + 1):
            dx, dy = sx / SS - cx, sy / SS - cy
            lx = dx * co - dy * si
            ly = dx * si + dy * co
            q = math.hypot(lx / r, ly / (0.78 * r))
            if q > 1.0:
                continue
            cb = cb_cocoa if q > 1.0 - 3.0 / r else cb_coffee
            q2 = math.hypot(lx / (0.45 * r), ly / (0.7 * r))
            phi = math.degrees(math.atan2(ly / (0.7 * r),
                                          lx / (0.45 * r))) % 360.0
            if 100.0 <= phi <= 260.0 and abs(q2 - 1.0) * 0.7 * r < 1.6:
                cb = cb_dark
            i = sy * N3 + sx * 3
            buf[i:i + 3] = cb


def steam_pts(cx, y_top, y_bot, amp):
    pts = []
    for i in range(41):
        t = i / 40.0
        pts.append((cx + amp * math.sin(t * math.pi * 1.6 - 0.4),
                    y_bot + (y_top - y_bot) * t))
    return pts


def main():
    draw_background()
    draw_glow()

    # ---- faint bokeh dots ----------------------------------------------
    for (cx, cy, r, a) in [(120, 130, 34, 42), (905, 110, 26, 38),
                           (845, 250, 16, 50), (150, 300, 15, 45),
                           (930, 420, 20, 32), (80, 480, 18, 35)]:
        blend_ellipse(cx, cy, r, r, WHITE, a)

    # ---- floor + rug -----------------------------------------------------
    fill_rect(0, 848, 1024, 1024, FLOOR)
    fill_rect(0, 848, 1024, 856, FLOOR_LINE)
    fill_ellipse(512, 846, 240, 50, RUG_OUT)
    fill_ellipse(512, 846, 200, 36, RUG_IN)

    # ---- ground shadow -----------------------------------------------------
    blend_ellipse(512, 838, 196, 28, SHADOW, 90, falloff=True)

    # ---- coffee beans on the floor -----------------------------------------
    draw_bean(208, 908, 17, 30)
    draw_bean(262, 932, 14, -20)
    draw_bean(806, 916, 15, 55)

    LW = 7  # outline width in 1024-space

    # ---- feet ---------------------------------------------------------------
    for x0 in (408, 540):
        outlined_rrect(x0, 786, x0 + 76, 838, 24, LW, CORAL, COCOA)

    # ---- body -----------------------------------------------------------------
    outlined_rrect(378, 556, 646, 820, 58, LW, IVORY, COCOA)
    fill_rrect(414, 640, 610, 800, 40, IVORY_SHADE)

    # ---- arms (outlined limbs behind the mug) ---------------------------------
    for pts in ([(398, 642), (364, 690), (402, 724)],
                [(626, 642), (660, 690), (622, 724)]):
        thick_line(pts, COCOA, 63)
        thick_line(pts, IVORY, 49)

    # ---- scarf ------------------------------------------------------------------
    outlined_rrect(392, 540, 632, 596, 26, LW, MUSTARD, COCOA)
    fill_rect(452, 544, 478, 592, CORAL)
    fill_rect(546, 544, 572, 592, CORAL)
    outlined_rrect(398, 588, 452, 668, 18, LW, MUSTARD, COCOA)
    fill_rect(402, 622, 448, 640, CORAL)

    # ---- the mug ------------------------------------------------------------------
    arc_line(653, 702, 53, 54, -80, 95, COCOA, 30)
    arc_line(653, 702, 53, 54, -80, 95, CORAL_DARK, 17)
    outlined_rrect(404, 622, 620, 788, 30, LW, CORAL, COCOA)
    fill_rect(404, 690, 620, 724, CORAL_DARK)
    fill_rrect(404, 690, 620, 724, 6, CORAL_DARK)
    outlined_ellipse(512, 626, 108, 26, LW, COFFEE, COCOA)
    fill_ellipse(512, 626, 82, 18, COFFEE_LIGHT)
    fill_poly(heart_pts(512, 626, 15), CREAM)
    fill_poly(heart_pts(512, 707, 13), CREAM)

    # ---- hands over the mug ---------------------------------------------------------
    outlined_ellipse(402, 721, 34, 31, LW, IVORY, COCOA)
    outlined_ellipse(622, 721, 34, 31, LW, IVORY, COCOA)

    # ---- ear pods ---------------------------------------------------------------------
    for cx in (268, 756):
        outlined_ellipse(cx, 358, 52, 52, LW, CORAL, COCOA)
        outlined_ellipse(cx, 358, 26, 26, 4, IVORY, COCOA)

    # ---- head ----------------------------------------------------------------------------
    outlined_rrect(276, 148, 748, 566, 96, LW, IVORY, COCOA)
    outlined_rrect(314, 204, 710, 522, 72, 4, FACE, FACE_LINE)

    # ---- face -------------------------------------------------------------------------------
    arc_line(427, 292, 43, 24, 200, 320, COCOA, 7)
    arc_line(597, 292, 43, 24, 220, 340, COCOA, 7)
    for cx in (427, 597):
        fill_ellipse(cx, 349, 33, 43, EYE)
        fill_ellipse(cx - 1, 332, 14, 14, WHITE)
        fill_ellipse(cx + 12, 360, 8, 8, WHITE)
    fill_ellipse(363, 436, 33, 16, CHEEK_ON_FACE)
    fill_ellipse(661, 436, 33, 16, CHEEK_ON_FACE)
    fill_ellipse(512, 430, 26, 22, EYE, ymin=430)
    fill_ellipse(512, 442, 16, 8, TONGUE)

    # ---- steam (over the chin so the curls stay visible) ---------------------------------------
    for (cx, y0, y1, amp, wdt, a) in [(452, 486, 598, 15, 13, 215),
                                      (514, 470, 596, 17, 14, 235),
                                      (572, 488, 598, 14, 12, 205)]:
        pts = steam_pts(cx, y0, y1, amp)
        blend_thick_line(pts, WHITE, wdt + 5, a // 3)
        blend_thick_line(pts, WHITE, wdt, a)

    # ---- antenna ----------------------------------------------------------------------------------
    thick_line([(512, 148), (512, 92)], COCOA, 9)
    outlined_ellipse(512, 66, 32, 32, LW, CORAL, COCOA)
    fill_ellipse(505, 57, 11, 11, ANT_HL)

    # ---- floating heart + sparkles -------------------------------------------------------------------
    fill_poly(heart_pts(838, 148, 26), CORAL)
    fill_ellipse(831, 135, 7, 7, HEART_HL)
    for (cx, cy, r) in [(176, 196, 13), (868, 560, 11), (196, 600, 9)]:
        fill_poly([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28),
                   (cx + r, cy), (cx + r * 0.28, cy + r * 0.28),
                   (cx, cy + r), (cx - r * 0.28, cy + r * 0.28),
                   (cx - r, cy), (cx - r * 0.28, cy - r * 0.28)], SPARK)

    img = downscale()
    data = encode_png(img, W, W)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "entry.png")
    with open(out, "wb") as f:
        f.write(data)
    print("wrote", out, (W, W), len(data), "bytes")


def downscale():
    """Box-downscale the render buffer by SS in each axis."""
    out = bytearray(W * W * 3)
    b = buf
    for y in range(W):
        r0 = (2 * y) * N3
        r1 = (2 * y + 1) * N3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (b[i0] + b[i0 + 3] + b[i1] + b[i1 + 3] + 2) // 4
            out[j + 1] = (b[i0 + 1] + b[i0 + 4] + b[i1 + 1] + b[i1 + 4] + 2) // 4
            out[j + 2] = (b[i0 + 2] + b[i0 + 5] + b[i1 + 2] + b[i1 + 5] + 2) // 4
    return out


def encode_png(px, w, h):
    """Minimal PNG writer: filter 0 per row, one zlib-compressed IDAT."""
    stride = w * 3
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw += px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


if __name__ == "__main__":
    main()

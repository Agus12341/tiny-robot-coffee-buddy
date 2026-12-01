#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy Art Jam - entry program.

Draws one 1024x1024 PNG of a tiny robot buddy holding a cup of coffee,
using only PIL vector-style shapes (rounded rectangles, ellipses, thick
lines) on a warm cafe palette. The picture is drawn at 4x size and
downscaled so every edge is clean at icon size.

Run it:
    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py

With no MAKEFUN_OUTPUT_DIR set it writes to /output, as in the grader.
The output is /output/entry.png (1024x1024, under the 1 MiB gate).
"""

import math
import os

from PIL import Image, ImageDraw, ImageFilter

S = 4                      # supersample factor
W = 1024                   # final canvas side
SIZE = W * S

# Warm cafe palette
COCOA = (110, 74, 47)          # outlines
BG_TOP = (255, 237, 203)
BG_MID = (255, 217, 168)
BG_BOT = (255, 201, 143)
GLOW = (255, 246, 220)
IVORY = (255, 251, 242)
IVORY_SHADE = (241, 223, 194)
FACE = (255, 233, 214)
EYE = (74, 46, 31)
CHEEK = (255, 160, 138)
CORAL = (255, 122, 89)
CORAL_DARK = (232, 93, 61)
MUSTARD = (255, 181, 46)
TABLE_TOP = (196, 127, 66)
TABLE_FRONT = (168, 100, 47)
COFFEE = (122, 67, 34)
COFFEE_LIGHT = (150, 92, 48)
CREAM = (255, 243, 224)
WHITE = (255, 255, 255)


def sc(box):
    """Scale a box/point list from 1024-space to draw space."""
    return tuple(int(round(v * S)) for v in box)


def draw_gradient(size):
    img = Image.new("RGB", (1, 256))
    px = img.load()
    for y in range(256):
        t = y / 255.0
        if t < 0.55:
            a, b, k = BG_TOP, BG_MID, t / 0.55
        else:
            a, b, k = BG_MID, BG_BOT, (t - 0.55) / 0.45
        px[0, y] = tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))
    return img.resize((size, size), Image.BICUBIC)


def heart(d, cx, cy, r, fill):
    """A plump heart centred on (cx, cy) with radius r (1024-space)."""
    pts = []
    for deg in range(0, 360, 4):
        t = math.radians(deg)
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append(((cx + x * r / 17.0) * S, (cy - y * r / 17.0) * S))
    d.polygon(pts, fill=fill)


def steam(d, cx, y0, y1, amp, width, fill):
    """One wavy steam curl from (cx, y1) up to (cx, y0)."""
    pts = []
    steps = 40
    for i in range(steps + 1):
        t = i / steps
        y = y1 + (y0 - y1) * t
        x = cx + amp * math.sin(t * math.pi * 1.6 - 0.4)
        pts.append((x * S, y * S))
    d.line(pts, fill=fill, width=int(width * S), joint="curve")


def main():
    img = draw_gradient(SIZE)
    d = ImageDraw.Draw(img, "RGBA")

    # ---- warm glow behind the character -------------------------------
    glow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse(sc((110, 10, 914, 810)), fill=GLOW + (110,))
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    img.paste(Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB"),
              (0, 0))
    d = ImageDraw.Draw(img, "RGBA")

    # ---- soft bokeh dots ----------------------------------------------
    for (cx, cy, r, a) in [(120, 130, 34, 60), (905, 110, 26, 55),
                           (845, 250, 16, 70), (150, 300, 15, 65),
                           (930, 420, 20, 45), (80, 480, 18, 50)]:
        d.ellipse(sc((cx - r, cy - r, cx + r, cy + r)), fill=(255, 255, 255, a))

    # ---- floor + rug ----------------------------------------------------
    d.rectangle(sc((0, 848, 1024, 1024)), fill=(243, 183, 128))
    d.rectangle(sc((0, 848, 1024, 856)), fill=(250, 199, 148))
    d.ellipse(sc((272, 796, 752, 896)), fill=(246, 169, 124))
    d.ellipse(sc((312, 810, 712, 882)), fill=(249, 186, 143))

    # ground shadow
    sh = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.ellipse(sc((316, 810, 708, 866)), fill=(120, 66, 26, 90))
    sh = sh.filter(ImageFilter.GaussianBlur(10 * S // 2))
    img.paste(Image.alpha_composite(img.convert("RGBA"), sh).convert("RGB"),
              (0, 0))
    d = ImageDraw.Draw(img, "RGBA")

    # coffee beans scattered on the table
    for (cx, cy, r, ang) in [(208, 908, 17, 30), (262, 932, 14, -20),
                             (806, 916, 15, 55)]:
        bean = Image.new("RGBA", (int(r * 4 * S), int(r * 4 * S)), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bean)
        m = r * 2 * S
        bd.ellipse((m - r * S, m - r * 0.78 * S, m + r * S, m + r * 0.78 * S),
                   fill=COFFEE, outline=COCOA, width=int(3 * S))
        bd.arc((m - r * 0.45 * S, m - r * 0.7 * S, m + r * 0.45 * S,
                m + r * 0.7 * S), 100, 260, fill=(66, 36, 16),
               width=int(3 * S))
        bean = bean.rotate(ang, expand=True, resample=Image.BICUBIC)
        img.paste(bean, (int((cx - r * 2) * S), int((cy - r * 2) * S)), bean)
    d = ImageDraw.Draw(img, "RGBA")

    LW = 7  # outline width in 1024-space

    # ---- feet ----------------------------------------------------------
    for x0 in (408, 540):
        d.rounded_rectangle(sc((x0, 786, x0 + 76, 838)), radius=int(24 * S),
                            fill=CORAL, outline=COCOA, width=int(LW * S))

    # ---- body ----------------------------------------------------------
    d.rounded_rectangle(sc((378, 556, 646, 820)), radius=int(58 * S),
                        fill=IVORY, outline=COCOA, width=int(LW * S))
    d.rounded_rectangle(sc((414, 640, 610, 800)), radius=int(40 * S),
                        fill=IVORY_SHADE)

    # ---- arms (behind the mug, drawn as outlined limbs) ------------------
    for pts in ([(398, 642), (364, 690), (402, 724)],
                [(626, 642), (660, 690), (622, 724)]):
        d.line([sc(p) for p in pts], fill=COCOA, width=int(63 * S),
               joint="curve")
        d.line([sc(p) for p in pts], fill=IVORY, width=int(49 * S),
               joint="curve")

    # ---- scarf ----------------------------------------------------------
    d.rounded_rectangle(sc((392, 540, 632, 596)), radius=int(26 * S),
                        fill=MUSTARD, outline=COCOA, width=int(LW * S))
    d.rectangle(sc((452, 544, 478, 592)), fill=CORAL)
    d.rectangle(sc((546, 544, 572, 592)), fill=CORAL)
    d.rounded_rectangle(sc((398, 588, 452, 668)), radius=int(18 * S),
                        fill=MUSTARD, outline=COCOA, width=int(LW * S))
    d.rectangle(sc((402, 622, 448, 640)), fill=CORAL)

    # ---- the mug ---------------------------------------------------------
    # handle
    d.arc(sc((600, 648, 706, 756)), -80, 95, fill=COCOA, width=int(30 * S))
    d.arc(sc((600, 648, 706, 756)), -80, 95, fill=CORAL_DARK,
          width=int(17 * S))
    # cup body
    d.rounded_rectangle(sc((404, 622, 620, 788)), radius=int(30 * S),
                        fill=CORAL, outline=COCOA, width=int(LW * S))
    d.rectangle(sc((404, 690, 620, 724)), fill=CORAL_DARK)
    d.rounded_rectangle(sc((404, 690, 620, 724)), radius=int(6 * S),
                        fill=CORAL_DARK)
    # coffee surface + latte heart
    d.ellipse(sc((404, 600, 620, 652)), fill=COFFEE, outline=COCOA,
              width=int(LW * S))
    d.ellipse(sc((430, 608, 594, 644)), fill=COFFEE_LIGHT)
    heart(d, 512, 626, 15, CREAM)
    # cream heart on the mug band
    heart(d, 512, 707, 13, CREAM)

    # ---- hands over the mug ----------------------------------------------
    d.ellipse(sc((368, 690, 436, 752)), fill=IVORY, outline=COCOA,
              width=int(LW * S))
    d.ellipse(sc((588, 690, 656, 752)), fill=IVORY, outline=COCOA,
              width=int(LW * S))

    # ---- ear pods ---------------------------------------------------------
    for cx in (268, 756):
        d.ellipse(sc((cx - 52, 306, cx + 52, 410)), fill=CORAL,
                  outline=COCOA, width=int(LW * S))
        d.ellipse(sc((cx - 26, 332, cx + 26, 384)), fill=IVORY,
                  outline=COCOA, width=int(4 * S))

    # ---- head --------------------------------------------------------------
    d.rounded_rectangle(sc((276, 148, 748, 566)), radius=int(96 * S),
                        fill=IVORY, outline=COCOA, width=int(LW * S))
    # face plate
    d.rounded_rectangle(sc((314, 204, 710, 522)), radius=int(72 * S),
                        fill=FACE, outline=(232, 199, 164),
                        width=int(4 * S))

    # ---- face ----------------------------------------------------------------
    # brows
    d.arc(sc((384, 268, 470, 316)), 200, 320, fill=COCOA, width=int(7 * S))
    d.arc(sc((554, 268, 640, 316)), 220, 340, fill=COCOA, width=int(7 * S))
    # eyes
    for cx in (427, 597):
        d.ellipse(sc((cx - 33, 306, cx + 33, 392)), fill=EYE)
        d.ellipse(sc((cx - 15, 318, cx + 13, 346)), fill=WHITE)
        d.ellipse(sc((cx + 4, 352, cx + 20, 368)), fill=WHITE)
    # cheeks
    d.ellipse(sc((330, 420, 396, 452)), fill=CHEEK + (200,))
    d.ellipse(sc((628, 420, 694, 452)), fill=CHEEK + (200,))
    # smile: small open mouth
    d.pieslice(sc((486, 408, 538, 452)), 0, 180, fill=EYE)
    d.ellipse(sc((496, 434, 528, 450)), fill=(214, 106, 84))

    # ---- steam (drawn last over the chin so the curls stay visible) -------
    st = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(st)
    steam(sdraw, 452, 486, 598, 15, 13, (255, 255, 255, 215))
    steam(sdraw, 514, 470, 596, 17, 14, (255, 255, 255, 235))
    steam(sdraw, 572, 488, 598, 14, 12, (255, 255, 255, 205))
    st = st.filter(ImageFilter.GaussianBlur(int(1.2 * S)))
    img.paste(Image.alpha_composite(img.convert("RGBA"), st).convert("RGB"),
              (0, 0))
    d = ImageDraw.Draw(img, "RGBA")

    # ---- antenna --------------------------------------------------------------
    d.line([sc((512, 148)), sc((512, 92))], fill=COCOA, width=int(9 * S))
    d.ellipse(sc((480, 34, 544, 98)), fill=CORAL, outline=COCOA,
              width=int(LW * S))
    d.ellipse(sc((494, 46, 516, 68)), fill=(255, 196, 178))

    # ---- floating heart + sparkles ----------------------------------------------
    heart(d, 838, 148, 26, CORAL)
    d.ellipse(sc((824, 128, 838, 142)), fill=(255, 205, 190))
    for (cx, cy, r) in [(176, 196, 13), (868, 560, 11), (196, 600, 9)]:
        d.polygon([sc((cx, cy - r)), sc((cx + r * 0.28, cy - r * 0.28)),
                   sc((cx + r, cy)), sc((cx + r * 0.28, cy + r * 0.28)),
                   sc((cx, cy + r)), sc((cx - r * 0.28, cy + r * 0.28)),
                   sc((cx - r, cy)), sc((cx - r * 0.28, cy - r * 0.28))],
                  fill=(255, 214, 140))

    img = img.resize((W, W), Image.LANCZOS)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "entry.png")
    img.save(out, "PNG", optimize=True)
    print("wrote", out, img.size, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()

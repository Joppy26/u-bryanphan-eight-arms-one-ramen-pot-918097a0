#!/usr/bin/env python3
"""Eight Arms, One Ramen Pot.

A deterministic procedural illustration: a focused octopus chef running a
busy ramen kitchen, all eight arms doing different jobs at once.
Rendered with Pillow only (plus the standard library), supersampled at
2048x2048 and downscaled to a 1024x1024 PNG. No network, no randomness:
every mark is placed by fixed coordinates or closed-form math, so repeated
runs produce byte-identical output.
"""

import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SS = 2048          # supersample canvas
OUT = 1024         # final square size

# ---------------------------------------------------------------- palette
INK = (58, 31, 26)            # warm dark-brown outline
WALL_TOP = (38, 52, 66)       # deep teal-indigo
WALL_BOT = (96, 58, 44)       # warm brown
WOOD_D = (110, 66, 38)
WOOD = (150, 94, 52)
WOOD_L = (196, 134, 78)
CREAM = (252, 240, 214)
PAPER = (250, 226, 178)
RED = (198, 48, 42)
RED_D = (150, 32, 34)
TEAL = (34, 110, 112)
TEAL_D = (24, 78, 86)
SKIN = (246, 122, 88)         # octopus coral
SKIN_L = (255, 164, 120)
SKIN_D = (214, 84, 64)
SUCKER = (255, 214, 178)
BROTH = (244, 176, 84)
NOODLE = (252, 224, 150)
EGG_W = (255, 248, 230)
YOLK = (248, 158, 40)
SCALLION = (86, 176, 84)
NORI = (30, 58, 48)
STEEL = (176, 186, 194)
STEEL_D = (104, 116, 126)
GOLD = (240, 188, 80)


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def ell(d, cx, cy, rx, ry, **kw):
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], **kw)


def quad(p0, p1, p2, n=48):
    """Sample a quadratic Bezier curve."""
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        pts.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return pts


def tapered(d, pts, w0, w1, fill):
    """Draw a smooth tapered stroke along pts (round joints)."""
    total = len(pts) - 1
    for i in range(total):
        t = i / total
        r = (w0 + (w1 - w0) * t) / 2
        d.line([pts[i], pts[i + 1]], fill=fill, width=max(2, int(r * 2)))
        ell(d, pts[i][0], pts[i][1], r, r, fill=fill)
    ell(d, pts[-1][0], pts[-1][1], w1 / 2, w1 / 2, fill=fill)


def tentacle(d, p0, p1, p2, w0=118, w1=44):
    """One octopus arm: dark outline pass, coral body, highlight, suckers."""
    pts = quad(p0, p1, p2)
    tapered(d, pts, w0 + 26, w1 + 24, INK)
    tapered(d, pts, w0, w1, SKIN)
    hi = [(x - 12, y - 16) for x, y in pts]
    tapered(d, hi, w0 * 0.42, w1 * 0.42, SKIN_L)
    # suckers along the underside
    for i in range(6, len(pts) - 3, 6):
        t = i / (len(pts) - 1)
        r = (w0 + (w1 - w0) * t) * 0.20
        x, y = pts[i]
        ell(d, x + 10, y + r * 0.9, r, r * 0.82, fill=SUCKER)
        ell(d, x + 10, y + r * 0.9, r * 0.45, r * 0.38, fill=SKIN_D)
    return pts[-1]


def steam(img, cx, cy, height=340, sway=46, width=30, alpha=150, phase=0.0):
    """A rising curl of steam on its own soft layer."""
    layer = Image.new("RGBA", (SS, SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    pts = []
    steps = 60
    for i in range(steps + 1):
        t = i / steps
        x = cx + math.sin(t * math.pi * 2.2 + phase) * sway * (0.35 + t)
        y = cy - t * height
        pts.append((x, y))
    for i in range(steps):
        t = i / steps
        w = width * (0.55 + 0.9 * t)
        a = int(alpha * (1 - t * 0.75))
        d.line([pts[i], pts[i + 1]], fill=(255, 250, 240, a),
               width=max(3, int(w)))
        ell(d, pts[i][0], pts[i][1], w / 2, w / 2, fill=(255, 250, 240, a))
    layer = layer.filter(ImageFilter.GaussianBlur(9))
    img.alpha_composite(layer)


def glow(img, cx, cy, r, color=(255, 190, 96), alpha=110):
    layer = Image.new("RGBA", (SS, SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ell(d, cx, cy, r, r, fill=color + (alpha,))
    layer = layer.filter(ImageFilter.GaussianBlur(r * 0.55))
    img.alpha_composite(layer)


def font(size):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


# ------------------------------------------------------------------- props
def lantern(img, cx, cy, r=128):
    glow(img, cx, cy, r * 2.1, alpha=95)
    d = ImageDraw.Draw(img)
    d.line([(cx, 0), (cx, cy - r - 26)], fill=INK, width=10)
    d.rectangle([cx - 44, cy - r - 34, cx + 44, cy - r + 6],
                fill=INK)
    ell(d, cx, cy, r, r * 1.08, fill=(250, 170, 70), outline=INK, width=10)
    for k in (-0.66, -0.33, 0.0, 0.33, 0.66):
        rx = r * math.sqrt(max(0.05, 1 - k * k)) * 0.99
        d.arc([cx - rx, cy + k * r * 1.08 - 30, cx + rx,
               cy + k * r * 1.08 + 30], 0, 180, fill=(214, 110, 44), width=7)
    ell(d, cx, cy, r * 0.52, r * 0.62, fill=(255, 206, 110))
    # simple bold glyph-like strokes (menu kanji suggestion, no fake text)
    d.line([(cx - 34, cy - 44), (cx + 34, cy - 44)], fill=RED_D, width=15)
    d.line([(cx, cy - 62), (cx, cy + 52)], fill=RED_D, width=15)
    d.line([(cx - 30, cy + 6), (cx + 30, cy + 6)], fill=RED_D, width=13)
    d.line([(cx, cy + 52), (cx - 34, cy + 84)], fill=RED_D, width=13)
    d.line([(cx, cy + 52), (cx + 34, cy + 84)], fill=RED_D, width=13)
    d.rectangle([cx - 44, cy + r - 4, cx + 44, cy + r + 30], fill=INK)
    for dx in (-26, 0, 26):
        d.line([(cx + dx, cy + r + 30), (cx + dx, cy + r + 92)],
               fill=RED, width=9)


def menu_board(d, x, y, w, h, rows=5):
    d.rounded_rectangle([x, y, x + w, y + h], 22, fill=(66, 42, 30),
                        outline=INK, width=9)
    d.rounded_rectangle([x + 20, y + 20, x + w - 20, y + h - 20], 14,
                        fill=PAPER)
    for i in range(rows):
        yy = y + 62 + i * ((h - 110) / max(1, rows - 1))
        ell(d, x + 62, yy, 17, 17, fill=RED)
        d.line([(x + 102, yy), (x + w - 128, yy)], fill=(120, 86, 58),
               width=13)
        d.line([(x + w - 104, yy), (x + w - 52, yy)], fill=TEAL_D, width=13)


def jar(d, cx, cy, w, h, body, lid):
    d.rounded_rectangle([cx - w / 2, cy - h, cx + w / 2, cy], 26,
                        fill=body, outline=INK, width=8)
    d.rectangle([cx - w / 2 - 6, cy - h - 30, cx + w / 2 + 6, cy - h + 12],
                fill=lid, outline=INK, width=7)
    d.rounded_rectangle([cx - w * 0.30, cy - h * 0.62, cx + w * 0.30,
                         cy - h * 0.22], 12, fill=CREAM)
    ell(d, cx, cy - h * 0.42, 15, 15, fill=RED)


def shelf(d, x, y, w):
    d.rectangle([x, y, x + w, y + 34], fill=WOOD_D, outline=INK, width=7)
    d.polygon([(x + 26, y + 34), (x + 26, y + 96), (x + 92, y + 34)],
              fill=WOOD_D, outline=INK)
    d.polygon([(x + w - 26, y + 34), (x + w - 26, y + 96),
               (x + w - 92, y + 34)], fill=WOOD_D, outline=INK)


def bowl(d, cx, cy, s=1.0, body=TEAL, stripe=CREAM):
    """A steaming ramen bowl seen slightly from above. cy = rim centre."""
    rx, ry = 250 * s, 78 * s
    depth = 190 * s
    # soft shadow
    ell(d, cx + 14 * s, cy + depth + 26 * s, rx * 0.92, 34 * s,
        fill=(70, 38, 24))
    # bowl body: lower half of a big ellipse, clipped by the rim chord
    pts = []
    for i in range(41):
        a = math.pi * i / 40
        pts.append((cx + rx * math.cos(a), cy + depth * math.sin(a) ** 0.8))
    d.polygon(pts, fill=body, outline=INK, width=max(4, int(11 * s)))
    # foot
    d.rectangle([cx - 86 * s, cy + depth - 6 * s, cx + 86 * s,
                 cy + depth + 34 * s], fill=body, outline=INK,
                width=max(4, int(9 * s)))
    # decorative stripe + dots
    arc = [(cx + rx * 0.94 * math.cos(math.pi * i / 40),
            cy + depth * 0.62 * math.sin(math.pi * i / 40) ** 0.8 + 34 * s)
           for i in range(41)]
    d.line(arc, fill=stripe, width=max(4, int(16 * s)))
    for k in range(-2, 3):
        ell(d, cx + k * 92 * s, cy + depth * 0.80, 15 * s, 15 * s,
            fill=stripe)
    # rim + broth
    ell(d, cx, cy, rx, ry, fill=CREAM, outline=INK, width=max(4, int(11 * s)))
    ell(d, cx, cy, rx * 0.90, ry * 0.84, fill=BROTH)
    # noodle swirls
    for (ox, oy, rr) in ((-0.42, 0.05, 0.34), (0.05, 0.30, 0.40),
                         (0.48, -0.05, 0.30), (-0.05, -0.28, 0.30)):
        for ring in (1.0, 0.68, 0.38):
            d.arc([cx + (ox - rr * ring) * rx, cy + (oy - rr * ring) * ry * 1.7,
                   cx + (ox + rr * ring) * rx, cy + (oy + rr * ring) * ry * 1.7],
                  15, 345, fill=NOODLE, width=max(3, int(13 * s)))
    # nori sheet standing at the back
    d.polygon([(cx + rx * 0.52, cy - ry * 0.30), (cx + rx * 0.86, cy - ry * 1.55),
               (cx + rx * 0.98, cy - ry * 0.55), (cx + rx * 0.72, cy + ry * 0.25)],
              fill=NORI, outline=INK, width=max(3, int(7 * s)))
    # halved egg
    ex, ey = cx - rx * 0.55, cy + ry * 0.28
    ell(d, ex, ey, 62 * s, 44 * s, fill=EGG_W, outline=INK,
        width=max(3, int(6 * s)))
    ell(d, ex, ey, 30 * s, 24 * s, fill=YOLK)
    # narutomaki swirl slice
    nx, ny = cx + rx * 0.30, cy + ry * 0.42
    ell(d, nx, ny, 40 * s, 30 * s, fill=(255, 240, 240), outline=INK,
        width=max(3, int(6 * s)))
    d.arc([nx - 24 * s, ny - 18 * s, nx + 24 * s, ny + 18 * s], 0, 300,
          fill=(244, 120, 150), width=max(3, int(9 * s)))
    # scallion rings scattered by formula
    for i in range(14):
        a = i * 2.399963  # golden angle, deterministic
        rr = 0.25 + 0.55 * ((i * 37) % 10) / 10
        sx = cx + math.cos(a) * rx * 0.78 * rr
        sy = cy + math.sin(a) * ry * 0.66 * rr
        ell(d, sx, sy, 13 * s, 9 * s, outline=SCALLION,
            width=max(3, int(7 * s)))
    # chashu slices
    for k in range(2):
        px, py = cx - rx * (0.08 + 0.30 * k), cy - ry * 0.38
        ell(d, px, py, 56 * s, 34 * s, fill=(196, 116, 88), outline=INK,
            width=max(3, int(6 * s)))
        ell(d, px, py, 34 * s, 19 * s, fill=(232, 168, 138))


def big_pot(d, cx, cy, s=1.0):
    """Stock pot on a burner. cy = rim centre."""
    rx, h = 300 * s, 330 * s
    # burner + flame
    d.rectangle([cx - rx * 0.8, cy + h, cx + rx * 0.8, cy + h + 46 * s],
                fill=(52, 44, 44), outline=INK, width=8)
    for i in range(7):
        fx = cx - rx * 0.6 + i * rx * 0.2
        d.polygon([(fx - 26 * s, cy + h + 4), (fx, cy + h - 58 * s),
                   (fx + 26 * s, cy + h + 4)], fill=(96, 170, 240))
    d.rounded_rectangle([cx - rx, cy, cx + rx, cy + h], 60 * s,
                        fill=STEEL, outline=INK, width=11)
    d.rectangle([cx - rx, cy + h * 0.30, cx + rx, cy + h * 0.42],
                fill=STEEL_D)
    ell(d, cx, cy, rx, 74 * s, fill=(240, 244, 246), outline=INK, width=11)
    ell(d, cx, cy, rx * 0.9, 60 * s, fill=(250, 196, 104))
    for (ox, oy, rr) in ((-0.4, 0.1, 0.3), (0.15, -0.15, 0.36), (0.55, 0.2, 0.24)):
        d.arc([cx + (ox - rr) * rx, cy + (oy - rr) * 90 * s,
               cx + (ox + rr) * rx, cy + (oy + rr) * 90 * s],
              10, 350, fill=NOODLE, width=13)
    # handles
    d.arc([cx - rx - 96 * s, cy + 40 * s, cx - rx + 30 * s, cy + 190 * s],
          90, 270, fill=INK, width=20)
    d.arc([cx + rx - 30 * s, cy + 40 * s, cx + rx + 96 * s, cy + 190 * s],
          270, 90, fill=INK, width=20)


# ------------------------------------------------------------------- scene
def draw_scene():
    img = Image.new("RGBA", (SS, SS), WALL_TOP + (255,))
    d = ImageDraw.Draw(img)

    # warm wall gradient + plank seams
    for y in range(SS):
        d.line([(0, y), (SS, y)], fill=lerp(WALL_TOP, WALL_BOT, y / SS))
    for x in range(0, SS + 1, 256):
        d.line([(x, 0), (x, 1500)], fill=(30, 34, 44), width=6)
    glow(img, 1024, 900, 980, alpha=80)
    d = ImageDraw.Draw(img)

    # noren curtain across the back, behind the chef
    for i in range(5):
        x0 = 452 + i * 228
        d.rectangle([x0, 330, x0 + 212, 700], fill=TEAL_D, outline=INK,
                    width=8)
        ell(d, x0 + 106, 520, 62, 62, outline=CREAM, width=12)
        ell(d, x0 + 106, 520, 20, 20, fill=CREAM)
    d.rectangle([420, 300, 1628, 348], fill=WOOD_D, outline=INK, width=8)

    # hanging sign
    d.line([(880, 0), (880, 120)], fill=INK, width=9)
    d.line([(1168, 0), (1168, 120)], fill=INK, width=9)
    d.rounded_rectangle([760, 118, 1288, 292], 30, fill=WOOD_D,
                        outline=INK, width=10)
    d.rounded_rectangle([786, 142, 1262, 268], 20, fill=PAPER)
    f = font(104)
    d.text((1024, 205), "RAMEN", font=f, fill=RED_D, anchor="mm")

    # shelves with jars and stacked bowls, both sides
    shelf(d, 70, 560, 430)
    jar(d, 165, 560, 110, 170, (214, 90, 60), WOOD_D)
    jar(d, 310, 560, 96, 140, TEAL, WOOD_D)
    for i in range(3):
        ell(d, 438, 528 - i * 34, 62, 26, fill=CREAM, outline=INK, width=6)
    shelf(d, 1548, 560, 430)
    jar(d, 1650, 560, 104, 158, (240, 188, 80), WOOD_D)
    jar(d, 1796, 560, 110, 178, (150, 70, 90), WOOD_D)
    for i in range(3):
        ell(d, 1924, 528 - i * 34, 58, 25, fill=(214, 90, 60),
            outline=INK, width=6)

    # menu boards
    menu_board(d, 84, 700, 330, 420, rows=5)
    menu_board(d, 1634, 700, 330, 420, rows=5)

    # hanging utensils on the left wall
    for i, ux in enumerate((150, 250, 350)):
        d.line([(ux, 1180), (ux, 1260)], fill=INK, width=8)
        if i == 0:      # ladle
            d.line([(ux, 1260), (ux, 1400)], fill=STEEL_D, width=16)
            ell(d, ux, 1440, 44, 40, fill=STEEL, outline=INK, width=7)
        elif i == 1:    # strainer
            d.line([(ux, 1260), (ux, 1360)], fill=WOOD_D, width=16)
            ell(d, ux, 1420, 58, 58, outline=STEEL_D, width=12)
            for a in range(0, 180, 30):
                dx = 52 * math.cos(math.radians(a))
                dy = 52 * math.sin(math.radians(a))
                d.line([(ux - dx, 1420 - dy), (ux + dx, 1420 + dy)],
                       fill=STEEL_D, width=5)
        else:           # tongs
            d.line([(ux - 16, 1260), (ux - 30, 1460)], fill=STEEL_D, width=13)
            d.line([(ux + 16, 1260), (ux + 30, 1460)], fill=STEEL_D, width=13)

    lantern(img, 300, 268, 122)
    lantern(img, 1748, 268, 122)
    d = ImageDraw.Draw(img)

    # ---------------------------------------------------------- back arms
    # Arm 8 (right, up): holding an order ticket high
    tentacle(d, (1330, 980), (1760, 760), (1746, 520), 112, 42)
    # Arm 2 (left, up): chopsticks lifting noodles high, clear of the head
    tentacle(d, (716, 950), (250, 600), (436, 396), 112, 42)
    # Arm 1 (left): ladling broth from the big pot
    tentacle(d, (690, 1120), (300, 920), (408, 952), 116, 46)
    # Arm 5 (right): holding the egg pan out, tip gripping the handle
    tentacle(d, (1360, 1120), (1660, 1160), (1564, 1012), 116, 46)

    # noodle lift: strands falling from the chopsticks
    for i in range(9):
        ox = -64 + i * 16
        pts = []
        for j in range(25):
            t = j / 24
            pts.append((452 + ox + math.sin(t * 9 + i) * 14,
                        414 + t * 420))
        d.line(pts, fill=NOODLE, width=11)
    ell(d, 452, 846, 108, 34, fill=NOODLE, outline=INK, width=6)
    # chopsticks gripped at the tentacle tip
    d.line([(436, 396), (560, 272)], fill=WOOD_D, width=17)
    d.line([(436, 396), (606, 336)], fill=WOOD_D, width=17)
    d.line([(560, 272), (462, 414)], fill=WOOD_D, width=15)
    d.line([(606, 336), (478, 430)], fill=WOOD_D, width=15)

    # order ticket in arm 8's tip
    d.polygon([(1686, 372), (1836, 396), (1812, 566), (1662, 542)],
              fill=CREAM, outline=INK, width=8)
    for i in range(4):
        yy = 424 + i * 34
        d.line([(1696, yy), (1796, yy + 14)], fill=(150, 110, 80), width=10)
    ell(d, 1752, 402, 15, 15, fill=RED)

    # frying pan with a sunny egg (arm 5)
    d.line([(1564, 1012), (1630, 1000)], fill=INK, width=34)
    ell(d, 1746, 986, 196, 96, fill=(44, 42, 48), outline=INK, width=10)
    ell(d, 1746, 978, 168, 78, fill=(74, 70, 80))
    ell(d, 1722, 976, 104, 52, fill=EGG_W)
    ell(d, 1740, 972, 44, 34, fill=YOLK)
    ell(d, 1726, 960, 14, 10, fill=(255, 214, 140))
    for i in range(6):
        a = i * 1.7
        ell(d, 1746 + 120 * math.cos(a), 978 + 52 * math.sin(a), 8, 6,
            fill=SCALLION)

    # big stock pot, left, with ladle dipping in (arm 1)
    big_pot(d, 392, 1216, 0.92)
    d.line([(408, 952), (470, 1168)], fill=STEEL_D, width=20)
    ell(d, 478, 1196, 62, 40, fill=STEEL, outline=INK, width=8)
    ell(d, 478, 1188, 46, 26, fill=(250, 196, 104))
    # broth dripping from the ladle
    for dx, ln in ((-30, 66), (0, 96), (30, 54)):
        d.line([(478 + dx, 1228), (478 + dx, 1228 + ln)],
               fill=(250, 196, 104), width=10)
        ell(d, 478 + dx, 1236 + ln, 9, 13, fill=(250, 196, 104))

    # ------------------------------------------------------------- chef
    # body behind the counter
    d.polygon([(660, 1080), (1388, 1080), (1470, 1560), (578, 1560)],
              fill=SKIN, outline=INK, width=12)
    # apron
    d.polygon([(760, 1120), (1288, 1120), (1360, 1560), (688, 1560)],
              fill=CREAM, outline=INK, width=11)
    d.line([(806, 1120), (900, 990)], fill=CREAM, width=42)
    d.line([(1242, 1120), (1148, 990)], fill=CREAM, width=42)
    d.line([(806, 1120), (900, 990)], fill=INK, width=6)
    d.line([(1242, 1120), (1148, 990)], fill=INK, width=6)
    # neckerchief
    d.polygon([(852, 1010), (1196, 1010), (1024, 1236)], fill=TEAL,
              outline=INK, width=9)
    ell(d, 1024, 1040, 48, 40, fill=TEAL_D, outline=INK, width=7)
    # apron pocket + towel + red stripe
    d.line([(716, 1280), (1332, 1280)], fill=RED, width=20)
    d.rounded_rectangle([880, 1360, 1168, 1520], 24, outline=(190, 160, 120),
                        width=9)
    d.polygon([(1196, 1300), (1300, 1300), (1284, 1470), (1212, 1470)],
              fill=(120, 180, 200), outline=INK, width=8)
    d.line([(1226, 1320), (1240, 1450)], fill=CREAM, width=10)
    d.line([(1262, 1320), (1272, 1450)], fill=CREAM, width=10)

    # head: big friendly dome
    ell(d, 1024, 730, 436, 408, fill=SKIN, outline=INK, width=14)
    ell(d, 880, 560, 250, 190, fill=SKIN_L)          # soft top light
    ell(d, 1024, 730, 436, 408, outline=INK, width=14)
    # speckles on the dome
    for i in range(16):
        a = i * 2.399963
        rr = 0.45 + 0.45 * ((i * 29) % 10) / 10
        sx = 1024 + math.cos(a) * 380 * rr
        sy = 640 + math.sin(a) * 300 * rr - 60
        if sy < 560:
            ell(d, sx, sy, 17, 13, fill=SKIN_D)
    # cheeks
    ell(d, 726, 872, 92, 58, fill=(250, 140, 110))
    ell(d, 1322, 872, 92, 58, fill=(250, 140, 110))
    # focused eyes, glancing toward the noodle lift (up-left)
    for ex in (856, 1192):
        ell(d, ex, 756, 86, 102, fill=(255, 252, 246), outline=INK, width=10)
        ell(d, ex - 26, 724, 40, 48, fill=(40, 26, 24))
        ell(d, ex - 40, 704, 15, 18, fill=(255, 255, 255))
    # determined brows
    d.line([(770, 622), (928, 664)], fill=INK, width=30)
    d.line([(1278, 622), (1120, 664)], fill=INK, width=30)
    # open, cheerful working mouth
    d.pieslice([930, 842, 1118, 1010], 8, 172, fill=(122, 44, 40),
               outline=INK, width=10)
    d.pieslice([962, 906, 1086, 1002], 8, 172, fill=(238, 120, 120))
    d.arc([930, 842, 1118, 1010], 8, 172, fill=INK, width=10)
    # hachimaki headband with knot tails flying right
    d.polygon([(1406, 452), (1630, 372), (1656, 468), (1430, 528)],
              fill=RED, outline=INK, width=10)
    d.polygon([(1418, 516), (1608, 552), (1576, 646), (1414, 596)],
              fill=RED_D, outline=INK, width=10)
    # band = thick arc hugging the dome, not a cap
    band = []
    for i in range(49):
        a = math.radians(198 + 144 * i / 48)
        band.append((1024 + 428 * math.cos(a), 730 + 400 * math.sin(a)))
    d.line(band, fill=INK, width=118, joint="curve")
    d.line(band, fill=RED, width=92, joint="curve")
    for k in (-1, 1):
        d.line([(1024 + k * 292, 372), (1024 + k * 322, 492)],
               fill=RED_D, width=12)
    ell(d, 1024, 356, 72, 72, fill=CREAM, outline=INK, width=9)
    ell(d, 1024, 356, 33, 33, fill=RED)

    # ---------------------------------------------------------- counter
    # counter top (perspective slab) and front
    d.polygon([(0, 1506), (2048, 1506), (2048, 1620), (0, 1620)],
              fill=WOOD_L, outline=INK, width=10)
    for x in range(128, 2048, 256):
        d.line([(x, 1512), (x - 40, 1614)], fill=WOOD, width=7)
    d.rectangle([0, 1620, 2048, 2048], fill=WOOD, outline=INK, width=10)
    for x in range(0, 2049, 256):
        d.line([(x, 1620), (x, 2048)], fill=WOOD_D, width=9)
    d.line([(0, 1696), (2048, 1696)], fill=WOOD_D, width=8)
    # hanging towel + small counter sign with a bowl icon
    d.polygon([(240, 1620), (420, 1620), (404, 1880), (256, 1880)],
              fill=CREAM, outline=INK, width=9)
    d.line([(268, 1690), (396, 1690)], fill=RED, width=14)
    d.line([(264, 1760), (400, 1760)], fill=TEAL, width=14)
    d.rounded_rectangle([852, 1740, 1196, 1960], 26, fill=(66, 42, 30),
                        outline=INK, width=9)
    d.rounded_rectangle([876, 1764, 1172, 1936], 18, fill=PAPER)
    d.pieslice([942, 1796, 1106, 1928], 0, 180, fill=TEAL, outline=INK,
               width=8)
    ell(d, 1024, 1862, 82, 22, fill=BROTH, outline=INK, width=7)
    for dx in (-38, 0, 38):
        pts = [(1024 + dx + math.sin(t * 6) * 10, 1840 - t * 52)
               for t in (i / 12 for i in range(13))]
        d.line(pts, fill=STEEL_D, width=8)

    # ------------------------------------------------------- front arms
    # Arm 3 (left-centre): sprinkling scallions over the middle bowl
    tentacle(d, (700, 1300), (740, 1180), (928, 1372), 108, 40)
    for i in range(18):
        a = i * 2.399963
        rr = 30 + 130 * ((i * 41) % 10) / 10
        sx = 968 + math.cos(a) * rr
        sy = 1436 + (i * 53) % 140
        ell(d, sx, sy, 14, 10, outline=SCALLION, width=8)
    # Arm 4 (left): wiping the counter top between the bowls
    tentacle(d, (680, 1420), (560, 1500), (706, 1552), 104, 42)
    d.polygon([(614, 1524), (800, 1508), (818, 1596), (640, 1618)],
              fill=(150, 205, 225), outline=INK, width=9)
    d.line([(646, 1560), (796, 1546)], fill=CREAM, width=11)
    d.line([(654, 1590), (802, 1576)], fill=CREAM, width=11)
    for (mx, my) in ((576, 1496), (856, 1480), (716, 1458)):
        d.line([(mx - 26, my), (mx + 26, my)], fill=CREAM, width=9)
        d.line([(mx, my - 26), (mx, my + 26)], fill=CREAM, width=9)
    # Arm 6 (right): holding a finished bowl out to serve
    tentacle(d, (1370, 1330), (1560, 1470), (1588, 1368), 108, 44)
    bowl(d, 1592, 1276, 0.82, body=RED, stripe=CREAM)
    # Arm 7 (right): tapping the service bell
    tentacle(d, (1400, 1460), (1700, 1408), (1832, 1462), 100, 40)
    ell(d, 1868, 1566, 104, 30, fill=(70, 38, 24))
    d.pieslice([1772, 1436, 1964, 1588], 180, 360, fill=GOLD, outline=INK,
               width=10)
    ell(d, 1868, 1446, 30, 30, fill=GOLD, outline=INK, width=8)
    d.rectangle([1760, 1552, 1976, 1584], fill=WOOD_D, outline=INK, width=8)
    for a in (-50, -90, -130):
        x0 = 1868 + 128 * math.cos(math.radians(a))
        y0 = 1500 + 128 * math.sin(math.radians(a))
        x1 = 1868 + 168 * math.cos(math.radians(a))
        y1 = 1500 + 168 * math.sin(math.radians(a))
        d.line([(x0, y0), (x1, y1)], fill=GOLD, width=13)

    # three bowls on the counter
    bowl(d, 404, 1566, 0.94, body=(214, 90, 60))
    bowl(d, 1024, 1596, 1.08, body=TEAL)
    bowl(d, 1448, 1566, 0.94, body=(120, 84, 160))

    # chopstick rests + soy bottle + chili jar on the counter
    d.line([(120, 1660), (300, 1624)], fill=WOOD_D, width=14)
    d.line([(126, 1692), (306, 1656)], fill=WOOD_D, width=14)
    jar(d, 1236, 1696, 84, 150, (92, 52, 36), RED)
    jar(d, 1346, 1696, 76, 122, (198, 48, 42), WOOD_D)

    # small cat customer waiting at the counter, seen from behind (humour)
    cx, cy = 262, 1936
    d.polygon([(cx - 150, cy - 60), (cx - 168, cy - 238), (cx - 40, cy - 150)],
              fill=(70, 62, 78), outline=INK, width=10)
    d.polygon([(cx + 150, cy - 60), (cx + 168, cy - 238), (cx + 40, cy - 150)],
              fill=(70, 62, 78), outline=INK, width=10)
    d.polygon([(cx - 132, cy - 96), (cx - 142, cy - 196), (cx - 62, cy - 136)],
              fill=(244, 160, 170))
    d.polygon([(cx + 132, cy - 96), (cx + 142, cy - 196), (cx + 62, cy - 136)],
              fill=(244, 160, 170))
    ell(d, cx, cy, 196, 168, fill=(86, 76, 94), outline=INK, width=11)
    for k in (-1, 0, 1):
        d.line([(cx + k * 70, cy - 150), (cx + k * 62, cy - 84)],
               fill=(58, 50, 66), width=16)
    # paws up on the counter edge, tail curling round
    ell(d, cx - 168, cy - 196, 54, 40, fill=(86, 76, 94), outline=INK,
        width=9)
    ell(d, cx + 168, cy - 196, 54, 40, fill=(86, 76, 94), outline=INK,
        width=9)
    tail = quad((cx + 180, cy + 90), (cx + 360, cy + 60), (cx + 330, cy - 90))
    tapered(d, tail, 62, 34, INK)
    tapered(d, tail, 44, 20, (86, 76, 94))
    # thought bubble: the cat dreams of ramen (kept clear of the bowls)
    for (bx, by, br) in ((478, 1906, 24), (552, 1872, 34)):
        ell(d, bx, by, br, br, fill=CREAM, outline=INK, width=7)
    ell(d, 672, 1826, 104, 80, fill=CREAM, outline=INK, width=8)
    bowl(d, 672, 1830, 0.30, body=RED)

    # rising steam everywhere it should be
    steam(img, 404, 1490, 360, 44, 30, 140, phase=0.4)
    steam(img, 1024, 1510, 420, 52, 34, 155, phase=2.1)
    steam(img, 1448, 1490, 340, 42, 28, 135, phase=4.0)
    steam(img, 1592, 1200, 300, 38, 26, 130, phase=1.2)
    steam(img, 392, 1140, 380, 48, 34, 145, phase=3.0)
    steam(img, 1746, 900, 240, 32, 22, 110, phase=5.1)

    # warm vignette to finish
    vig = Image.new("RGBA", (SS, SS), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-520, -420, SS + 520, SS + 420], outline=(40, 16, 8, 150),
               width=560)
    vig = vig.filter(ImageFilter.GaussianBlur(240))
    img.alpha_composite(vig)
    return img.convert("RGB")


def main():
    img = draw_scene()
    img = img.resize((OUT, OUT), Image.LANCZOS)
    out_dir = "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        probe = os.path.join(out_dir, ".probe")
        with open(probe, "wb") as fh:
            fh.write(b"")
        os.remove(probe)
    except OSError:
        out_dir = os.path.join(os.getcwd(), "output")
        os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    img.save(path, format="PNG", optimize=True)
    print(path)


if __name__ == "__main__":
    main()

"""Turn the daytime drone photo of the stadium into the night picture on the home page.

    python tools/night.py <source.jpg, 3200x2400> <out.jpg>

Source: https://unsplash.com/photos/02F9a0NOHro (Benjamín Gremler, Unsplash License).
The light is made here, not photographed: credits.html says so. Club lettering, crest
and sponsor boards are painted out. Coordinates are for a 1600x1200 view of the source.
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = 2
W, H = 1600 * S, 1200 * S
BOWL = [(405, 628), (440, 580), (490, 535), (560, 512), (1040, 512), (1110, 535), (1165, 575), (1203, 622), (1190, 640), (1120, 600), (480, 600), (430, 636)]
ROOF = [(170, 650), (200, 600), (300, 530), (440, 480), (540, 462), (1070, 462), (1180, 485), (1330, 550), (1420, 620), (1440, 680), (1425, 735), (1200, 775), (800, 790), (400, 770), (190, 720)]
FACADE = [(200, 730), (400, 768), (800, 785), (1200, 772), (1420, 735), (1350, 850), (1320, 950), (1150, 980), (800, 988), (450, 980), (285, 935), (265, 850)]
TOWERS = [[(55, 750), (130, 725), (200, 750), (235, 950), (200, 985), (130, 998), (75, 975)], [(1410, 745), (1480, 728), (1556, 760), (1552, 960), (1500, 1025), (1420, 1015), (1370, 970)]]


def mask(*polys, blur=3):
    m = Image.new('L', (W, H))
    for p in polys:
        ImageDraw.Draw(m).polygon([(x * S, y * S) for x, y in p], fill=255)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(blur * S)), np.float32)[..., None] / 255


def glow(a, r):
    """Blur in quarter size: wide glows need no detail."""
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((W // 4, H // 4))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r * S / 4)).resize((W, H), Image.BICUBIC), np.float32) / 255


SIGNS = [  # (area, percentile of its own brightness to fill with)
    ([(316, 594), (345, 568), (390, 531), (430, 510), (466, 511), (466, 522), (430, 547), (400, 572), (372, 599), (350, 600)], 75),
    ([(1128, 514), (1162, 508), (1202, 527), (1252, 561), (1287, 592), (1272, 604), (1236, 602), (1190, 567), (1150, 537)], 75),
    ([(400, 612), (427, 567), (473, 528), (522, 504), (526, 512), (480, 544), (430, 592), (406, 618)], 25),
    ([(1075, 507), (1120, 529), (1173, 566), (1177, 580), (1206, 612), (1202, 618), (1172, 597), (1118, 551), (1075, 521)], 25),
    ([(780, 819), (831, 819), (831, 867), (780, 867)], 60),
    ([(750, 720), (862, 720), (862, 747), (750, 747)], 60),
]


def clean(im):
    """Paint out the roof lettering, the sponsor boards, the crest and the centenary sign."""
    day = np.asarray(im, np.float32)
    for poly, pct in SIGNS:
        m = mask(poly, blur=0.8)
        day = day * (1 - m) + np.percentile(day[m[..., 0] > 0.9], pct, axis=0) * m
    return day / 255


def main(src, out):
    rng = np.random.default_rng(17)
    im = Image.open(src).convert('RGB')
    assert im.size == (W, H), f'expected {W}x{H}, got {im.size}'
    day = clean(im)
    lum = day.mean(2, keepdims=True)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32) / S
    y, x = y[..., None], x[..., None]

    # moonless city: everything dark and blue
    night = (lum ** 1.5) * np.array([0.085, 0.125, 0.21]) + day * 0.025
    horizon = np.clip((y - 262) / 14, 0, 1)
    t = np.clip(y / 270, 0, 1)
    sky = np.array([0.012, 0.022, 0.055]) * (1 - t) + np.array([0.10, 0.105, 0.16]) * t + np.exp(-((y - 275) / 42) ** 2) * np.array([0.26, 0.15, 0.07])
    sky = sky * (0.86 + 0.28 * lum)
    night = sky * (1 - horizon) + night * horizon

    stadium = mask(ROOF, FACADE, *TOWERS, blur=1)

    # the city: lit windows on the walls, lamps on the streets
    pts = np.zeros((H, W, 3), np.float32)
    free = (stadium[..., 0] < 0.02)
    warm = np.array([[1, 0.72, 0.36], [1, 0.82, 0.55], [1, 0.62, 0.25], [0.85, 0.92, 1]])
    for _ in range(26000):
        v = 272 + 700 * rng.random() ** 2.1
        px, py = int(rng.random() * (W - 8)), int(v * S)
        near = (v - 272) / 700
        if free[py, px] and lum[py, px, 0] > 0.33:
            w, h = 1 + int(3.4 * near + rng.random()), 1 + int(5 * near + rng.random())
            pts[py:py + h, px:px + w] = warm[rng.integers(4)] * rng.uniform(0.35, 1)
    for _ in range(420):
        v = 285 + 330 * rng.random() ** 1.6
        px, py = int(rng.random() * (W - 8)), int(v * S)
        if free[py, px]:
            pts[py:py + 3, px:px + 3] = [1, 0.66, 0.3]
    lamps = [(40 + i * 118, 1034 + (i % 2) * 8) for i in range(14)] + [(90 + i * 205, 1108) for i in range(8)]
    pool = np.zeros((H, W, 3), np.float32)
    for lx, ly in lamps:
        pool += np.exp(-(((x - lx) / 72) ** 2 + ((y - ly) / 26) ** 2)) * np.array([1, 0.62, 0.28], np.float32)
        pts[ly * S - 3:ly * S + 4, lx * S - 3:lx * S + 4] = [1, 0.86, 0.6]
    night += pts * 0.95 + glow(pts, 3) * 2.2 + glow(pts, 14) * 1.8 + day * pool * 0.5

    # the stadium: facade lit from below, roof edge, the bowl full of light
    fac, tow, roof, bowl = mask(FACADE), mask(*TOWERS), mask(ROOF), mask(BOWL, blur=2)
    up = np.clip((y - 740) / 230, 0, 1)
    night += fac * lum ** 1.25 * (0.5 + 0.62 * up) * np.array([1.0, 0.78, 0.46]) * 1.5
    night += tow * lum ** 1.25 * np.array([0.62, 0.8, 1.0]) * 0.9
    rim = np.clip(1 - np.sqrt(((x - 805) / 650) ** 2 + ((y - 585) / 215) ** 2), 0, 1)
    roof_only = np.clip(roof - bowl - fac, 0, 1)
    night += roof_only * lum ** 1.4 * (0.16 + 0.75 * rim) * np.array([0.72, 0.86, 1.0])
    night = night * (1 - bowl) + bowl * np.clip(day ** 0.8 * np.array([1.45, 1.6, 1.8]) + 0.08, 0, 1)
    inner = bowl * np.array([0.82, 0.93, 1.0])
    night += glow(inner, 16) * 0.3 + glow(inner, 80) * 0.5
    night += glow(fac * np.array([1.0, 0.8, 0.5]), 30) * 0.13

    night = 1 - np.exp(-1.65 * np.clip(night, 0, None))          # soft shoulder, no hard clipping
    night += rng.normal(0, 0.006, night.shape)                   # grain hides banding in the sky
    Image.fromarray((np.clip(night, 0, 1) * 255).astype(np.uint8)).save(out, quality=94)


if __name__ == '__main__':
    main(*sys.argv[1:3])

"""Turn the sunset drone photo of the stadium into the night picture on the home page.

    python tools/night.py <source.jpg, 4000x2250> <out.jpg>

Source: https://www.pexels.com/photo/33845031/ (Caio Cezar, Pexels License).
The light is made here, not photographed: credits.html says so. Coordinates are for a
1600x900 view of the source.
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = 2.5
W, H = 4000, 2250
ROOF = [(228, 358), (240, 320), (290, 250), (370, 200), (480, 165), (620, 150), (800, 147), (1010, 152), (1150, 170), (1260, 215), (1320, 280), (1348, 340), (1345, 372), (1250, 408), (1100, 432), (800, 440), (450, 430), (300, 400), (235, 376)]
WALL = [(228, 402), (300, 432), (450, 452), (800, 460), (1100, 455), (1250, 432), (1340, 395), (1356, 368), (1363, 450), (1360, 550), (1320, 606), (1230, 645), (1000, 646), (700, 627), (450, 606), (300, 592), (250, 566), (225, 500), (207, 440), (214, 380)]
GAP = [(222, 364), (232, 378), (300, 403), (450, 432), (800, 442), (1100, 433), (1250, 409), (1345, 372), (1356, 362), (1342, 396), (1250, 433), (1100, 456), (800, 461), (450, 453), (300, 433), (230, 403)]
GLASS = [(612, 187), (1008, 187), (1042, 247), (552, 239)]


def mask(*polys, blur=3):
    m = Image.new('L', (W, H))
    for p in polys:
        ImageDraw.Draw(m).polygon([(x * S, y * S) for x, y in p], fill=255)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(blur * S)), np.float32)[..., None] / 255


def glow(a, r):
    """Blur in quarter size: wide glows need no detail."""
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((W // 4, H // 4))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r * S / 4)).resize((W, H), Image.BICUBIC), np.float32) / 255


def main(src, out):
    rng = np.random.default_rng(17)
    im = Image.open(src).convert('RGB')
    assert im.size == (W, H), f'expected {W}x{H}, got {im.size}'
    day = np.asarray(im, np.float32) / 255
    lum = day.mean(2, keepdims=True)
    # dividing by the local brightness removes the sunset patches and keeps the steel slats
    flat = np.clip(lum / (glow(np.repeat(lum, 3, 2), 14).mean(2, keepdims=True) + 0.06), 0, 1.6) / 1.6
    y, x = np.mgrid[0:H, 0:W].astype(np.float32) / S
    y, x = y[..., None], x[..., None]
    roof, wall, gap, glass = mask(ROOF, blur=1), mask(WALL, blur=1), mask(GAP, blur=0.8), mask(GLASS, blur=0.8)
    stadium = np.clip(roof + wall + gap, 0, 1)

    # the city and the crowd, dark and blue
    night = (flat ** 1.6 * 0.5 + lum ** 1.5 * 0.5) * np.array([0.085, 0.12, 0.2]) + day * 0.02
    night *= np.clip(0.55 + y / 420, 0, 1)
    pts = np.zeros((H, W, 3), np.float32)
    warm = np.array([[1, 0.72, 0.36], [1, 0.82, 0.55], [1, 0.62, 0.25], [0.85, 0.92, 1]])
    for _ in range(14000):   # windows: on walls only, which are the bright parts of the day photo
        v = 600 * rng.random() ** 1.5
        px, py = int(rng.random() * (W - 12)), int(v * S)
        if stadium[py, px, 0] < 0.02 and lum[py, px, 0] > 0.36:
            w, h = 2 + int(5 * v / 600 + rng.random()), 2 + int(7 * v / 600 + rng.random())
            pts[py:py + h, px:px + w] = warm[rng.integers(4)] * rng.uniform(0.3, 1)
    for _ in range(1500):    # phones and lamps in the crowd
        px, py = int(rng.random() * (W - 8)), int(rng.uniform(470, 890) * S)
        if stadium[py, px, 0] < 0.02:
            pts[py:py + 3, px:px + 3] = warm[rng.integers(4)] * rng.uniform(0.3, 1)
    night += pts * 0.95 + glow(pts, 2) * 1.6 + glow(pts, 10) * 1.6
    night *= 1 - stadium

    # the stadium: steel skin lit along its slats, gold in the open gallery, the roof lit from inside
    side = 1 - 0.45 * np.abs((x - 785) / 580) ** 2.2
    up = np.clip((y - 400) / 240, 0, 1)
    night += wall * flat ** 2.1 * side * (1.15 - 0.45 * up) * (np.array([0.66, 0.83, 1.0]) * (1 - up) + np.array([0.5, 0.62, 1.0]) * up) * 3.0
    rim = np.exp(-np.sqrt(((x - 800) / 330) ** 2 + ((y - 215) / 95) ** 2))
    night += np.clip(roof - glass - gap, 0, 1) * flat ** 2.1 * (0.22 + 1.5 * rim) * np.array([0.66, 0.8, 1.0])
    night += glass * (0.12 + 2.1 * flat ** 2.4) * np.array([0.86, 0.95, 1.0])
    night += gap * (0.25 + 0.95 * flat) * side * np.array([1.0, 0.7, 0.32]) * 1.15

    spill = glow(wall * np.array([0.6, 0.75, 1.0]), 45)
    night += (1 - stadium) * spill * (0.12 + 1.1 * lum)
    night += glow(glass * np.array([1.0, 0.96, 0.86]), 18) * 0.35 + glow(glass * np.array([0.8, 0.9, 1.0]), 70) * 0.5
    night += glow(gap * np.array([1.0, 0.65, 0.28]), 7) * 0.55

    night = 1 - np.exp(-1.6 * np.clip(night, 0, None))           # soft shoulder, no hard clipping
    night += rng.normal(0, 0.006, night.shape)                   # grain hides banding
    Image.fromarray((np.clip(night, 0, 1) * 255).astype(np.uint8)).save(out, quality=94)


if __name__ == '__main__':
    main(*sys.argv[1:3])

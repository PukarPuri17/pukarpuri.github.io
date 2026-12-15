"""Turn a source photograph into the site's graded, responsive files.

    python tools/photos.py <source.jpg> <name> [--tone colour|night|concourse] [--crop x0 y0 x1 y1]

Writes img/photo/<name>-<width>.avif and .webp at 800, 1400 and 2200 px wide (never upscaled).
--crop takes fractions of the source (0-1). The colour tone keeps the photo's own
colours, slightly deepened; the other two map it to two colours from the palette. Credit every photo in content/site.json.
"""
import argparse
import pathlib

from PIL import Image, ImageEnhance, ImageOps

OUT = pathlib.Path(__file__).resolve().parent.parent / 'img' / 'photo'
WIDTHS = (800, 1400, 2200)
TONES = {  # (shadow, highlight, contrast, brightness)
    'night': ('#0b0d0e', '#dfe4e6', 1.4, 0.58),
    'concourse': ('#2b2f31', '#efece5', 1.15, 1.02),
}


def render(src, name, tone='colour', crop=None):
    im = ImageOps.exif_transpose(Image.open(src)).convert('RGB')
    if crop:
        w, h = im.size
        im = im.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h)))
    if tone == 'colour':
        im = ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.06)).enhance(0.88)
    else:
        dark, light, contrast, bright = TONES[tone]
        g = ImageEnhance.Brightness(ImageEnhance.Contrast(ImageOps.grayscale(im)).enhance(contrast)).enhance(bright)
        im = ImageOps.colorize(g, dark, light)
    OUT.mkdir(parents=True, exist_ok=True)
    written = []
    for width in WIDTHS:
        if width > im.width:
            continue
        r = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
        r.save(OUT / f'{name}-{width}.avif', quality=52, speed=4)
        r.save(OUT / f'{name}-{width}.webp', quality=74, method=6)
        written.append((width, r.height))
    assert written, f'{src} is narrower than {WIDTHS[0]} px'
    return written


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('source')
    ap.add_argument('name')
    ap.add_argument('--tone', default='colour', choices=('colour', *TONES))
    ap.add_argument('--crop', nargs=4, type=float)
    a = ap.parse_args()
    for w, h in render(a.source, a.name, a.tone, a.crop):
        print(f'{a.name}-{w}: {w}x{h}')

#!/usr/bin/env python3
"""TikTok 'aesthetic' slideshow: dimmed photo, small lowercase centred text (1080x1920)."""
import os

import cv2
import numpy as np
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
F5 = skia.Typeface.MakeFromFile(os.path.join(HERE, 'fonts/tiktok-sans-latin-500-normal.woff'))
F7 = skia.Typeface.MakeFromFile(os.path.join(HERE, 'fonts/tiktok-sans-latin-700-normal.woff'))


def load(name):
    return cv2.cvtColor(cv2.imread(os.path.join(HERE, 'foto', name)), cv2.COLOR_BGR2RGB)


def cover(img, fx=0.5, fy=0.5):
    ih, iw = img.shape[:2]
    s = max(W / iw, H / ih)
    r = cv2.resize(img, (int(iw * s + 1), int(ih * s + 1)), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    oy, ox = int((r.shape[0] - H) * fy), int((r.shape[1] - W) * fx)
    return r[oy:oy + H, ox:ox + W]


def mood(rgb, dim=0.62, seed=0, warm=True):
    """Soft 'aesthetic' look: dimmed, slightly faded, warm, with film grain."""
    x = rgb.astype(np.float32) / 255
    x = x * dim + 0.03                          # faded blacks
    if warm:
        x = x * np.array([1.03, 1.0, 0.95])         # warm
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = 1 - 0.35 * (((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2) * 2.2
    x = x * v[..., None]
    rng = np.random.default_rng(seed)
    g = cv2.resize(rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32), (W, H))
    x = x + g[..., None] * 0.018
    return (np.clip(x, 0, 1) * 255).astype(np.uint8)


def to_surface(rgb):
    s = skia.Surface.MakeRaster(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
    a = np.dstack([rgb, np.full((H, W, 1), 255, np.uint8)])
    s.getCanvas().drawImage(skia.Image.fromarray(np.ascontiguousarray(a), colorType=skia.kRGBA_8888_ColorType), 0, 0)
    return s, s.getCanvas()


def centred(c, lines, y, size, face=F5, alpha=255, spacing=1.32, tracking=0.0):
    f = skia.Font(face, size)
    shadow = skia.Paint(AntiAlias=True, Color=skia.Color(0, 0, 0, 120))
    shadow.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 6))
    for i, ln in enumerate(lines):
        if tracking:
            ln = (' ' * 0).join(ln)
        tw = f.measureText(ln)
        yy = y + i * size * spacing
        blob = skia.TextBlob.MakeFromString(ln, f)
        c.drawTextBlob(blob, W / 2 - tw / 2 + 2, yy + 3, shadow)
        c.drawTextBlob(blob, W / 2 - tw / 2, yy, skia.Paint(AntiAlias=True, Color=skia.Color(255, 255, 255, alpha)))


def spaced(c, text, y, size, alpha=200):
    """Small letter-spaced label, e.g. 'f a c t  1 / 5'."""
    f = skia.Font(F7, size)
    gap = size * 0.35
    ws = [f.measureText(ch) for ch in text]
    total = sum(ws) + gap * (len(text) - 1)
    x = W / 2 - total / 2
    for ch, w in zip(text, ws):
        c.drawTextBlob(skia.TextBlob.MakeFromString(ch, f), x, y, skia.Paint(AntiAlias=True, Color=skia.Color(255, 255, 255, alpha)))
        x += w + gap


def block_height(n_lines, size, spacing=1.32):
    return (n_lines - 1) * size * spacing


def slide(photo, label, lines, small=None, fx=0.5, fy=0.5, seed=0, size=62, dim=0.62, warm=True, cy=0.5):
    s, c = to_surface(mood(cover(photo, fx, fy), dim=dim, seed=seed, warm=warm))
    h = block_height(len(lines), size) + (110 if small else 0)
    y0 = H * cy - h / 2
    spaced(c, label, y0 - 120, 26)
    centred(c, lines, y0, size)
    if small:
        centred(c, small, y0 + block_height(len(lines), size) + 110, 38, alpha=210)
    return s


MARS = load('nasa_PIA19400.jpg')
KOALA = load('koala_334142508.jpg')
OTTER = load('otter_414451145.jpg')
OWL = load('owl_264835127.jpg')
BUTTERFLY = load('butterfly_169360078.jpg')


def slides():
    return [
        slide(MARS, 'did you know', ['5 facts that sound', 'made up'], ["(but they're all real)"], 0.12, seed=1, size=78, dim=0.95, warm=False, cy=0.36),
        slide(MARS, 'fact 1/5', ['sunsets on mars', 'are blue'], ['fine martian dust scatters', 'blue light around the sun', '(real photo: nasa curiosity rover)'], 0.12, seed=2, dim=0.95, warm=False, cy=0.36),
        slide(KOALA, 'fact 2/5', ['koalas have fingerprints', 'almost identical to ours'], ['even under a microscope', "they're hard to tell apart"], 0.5, 0.45, seed=3, cy=0.7),
        slide(OTTER, 'fact 3/5', ['sea otters hold hands', 'while they sleep'], ['so they don\'t drift apart', 'on the water'], 0.62, 0.5, seed=4),
        slide(OWL, 'fact 4/5', ["owls can't move", 'their eyes'], ['so they turn their heads', 'up to 270 degrees instead'], 0.5, 0.5, seed=5),
        slide(BUTTERFLY, 'fact 5/5', ['butterflies taste', 'with their feet'], ['they land on a leaf to check', "if it's food for their young"], 0.5, 0.5, seed=6),
    ]


if __name__ == '__main__':
    out = os.path.join(HERE, '..')
    for i, s in enumerate(slides()):
        s.makeImageSnapshot().save(os.path.join(out, f'{i + 1}.jpg'), skia.kJPEG, 92)
        print('ok', i + 1)

#!/usr/bin/env python3
"""TikTok photo-mode slideshow: '4 facts that sound fake but are true' (1080x1920)."""
import os

import cv2
import numpy as np
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
F7 = skia.Typeface.MakeFromFile(os.path.join(HERE, 'fonts/tiktok-sans-latin-700-normal.woff'))
F8 = skia.Typeface.MakeFromFile(os.path.join(HERE, 'fonts/tiktok-sans-latin-800-normal.woff'))
F5 = skia.Typeface.MakeFromFile(os.path.join(HERE, 'fonts/tiktok-sans-latin-500-normal.woff'))


def load(name, crop=None):
    img = cv2.cvtColor(cv2.imread(os.path.join(HERE, 'foto', name)), cv2.COLOR_BGR2RGB)
    if crop:
        x0, y0, x1, y1 = crop
        h, w = img.shape[:2]
        img = img[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]
    return img


def cover(img, w, h, fy=0.5, fx=0.5):
    ih, iw = img.shape[:2]
    s = max(w / iw, h / ih)
    r = cv2.resize(img, (int(iw * s + 1), int(ih * s + 1)), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    oy = int((r.shape[0] - h) * fy)
    ox = int((r.shape[1] - w) * fx)
    return r[oy:oy + h, ox:ox + w]


def to_skia(rgb):
    a = np.dstack([rgb, np.full(rgb.shape[:2] + (1,), 255, np.uint8)])
    return skia.Image.fromarray(np.ascontiguousarray(a), colorType=skia.kRGBA_8888_ColorType)


def boxed(c, lines, cx, y, size, face=F8, fg=(0, 0, 0), bg=(255, 255, 255), pad=(22, 12), gap=0):
    """TikTok 'background' text style: each line on its own rounded box, boxes touching."""
    f = skia.Font(face, size)
    lh = size * 1.18
    for i, ln in enumerate(lines):
        tw = f.measureText(ln)
        top = y + i * (lh + gap)
        r = skia.Rect.MakeLTRB(cx - tw / 2 - pad[0], top, cx + tw / 2 + pad[0], top + lh + pad[1])
        c.drawRRect(skia.RRect.MakeRectXY(r, 14, 14), skia.Paint(AntiAlias=True, Color=skia.Color(*bg)))
        c.drawTextBlob(skia.TextBlob.MakeFromString(ln, f), cx - tw / 2, top + size * 0.98 + pad[1] / 2, skia.Paint(AntiAlias=True, Color=skia.Color(*fg)))
    return y + len(lines) * (lh + gap) + pad[1]


def outlined(c, lines, cx, y, size, face=F7, fill=(255, 255, 255), stroke=(0, 0, 0)):
    """TikTok 'classic' style: white text with a thin dark outline."""
    f = skia.Font(face, size)
    for i, ln in enumerate(lines):
        tw = f.measureText(ln)
        blob = skia.TextBlob.MakeFromString(ln, f)
        yy = y + i * size * 1.22
        c.drawTextBlob(blob, cx - tw / 2, yy, skia.Paint(AntiAlias=True, Color=skia.Color(*stroke), Style=skia.Paint.kStroke_Style,
                                                         StrokeWidth=size * 0.12, StrokeJoin=skia.Paint.kRound_Join))
        c.drawTextBlob(blob, cx - tw / 2, yy, skia.Paint(AntiAlias=True, Color=skia.Color(*fill)))


def contain_black(img, size):
    ih, iw = img.shape[:2]
    k = size / max(ih, iw)
    r = cv2.resize(img, (int(iw * k), int(ih * k)), interpolation=cv2.INTER_CUBIC)
    out = np.zeros((H, W, 3), np.uint8)
    y0, x0 = (H - r.shape[0]) // 2, (W - r.shape[1]) // 2
    out[y0:y0 + r.shape[0], x0:x0 + r.shape[1]] = r
    return out


def base(photo):
    s = skia.Surface.MakeRaster(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
    c = s.getCanvas()
    c.drawImage(to_skia(photo), 0, 0)
    return s, c


def shade(c, y0, y1, a0, a1):
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeLinear([(0, y0), (0, y1)], [skia.Color(0, 0, 0, a0), skia.Color(0, 0, 0, a1)]))
    c.drawRect(skia.Rect.MakeLTRB(0, y0, W, y1), p)


SHARK = load('inat_761560650.jpg')
VENUS = load('nasa_PIA23791.jpg', (0.535, 0.03, 0.995, 0.97))
OCTO = load('inat_451510465.jpg')
MOON = load('nasa_as11-40-5903.jpg')


def slide0():
    tiles = [cover(SHARK, W // 2, H // 2, 0.4), cover(VENUS, W // 2, H // 2), cover(OCTO, W // 2, H // 2, 0.35), cover(MOON, W // 2, H // 2, 0.3, 0.45)]
    img = np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:])])
    s, c = base(img)
    c.drawLine(W / 2, 0, W / 2, H, skia.Paint(Color=skia.Color(255, 255, 255), StrokeWidth=6))
    c.drawLine(0, H / 2, W, H / 2, skia.Paint(Color=skia.Color(255, 255, 255), StrokeWidth=6))
    boxed(c, ['4 facts that sound', 'fake but are', '100% true'], W / 2, 760, 76)
    return s


def fact(photo, n, title, sub, fy=0.5, fx=0.5, ty=300):
    s, c = base(cover(photo, W, H, fy, fx))
    shade(c, H * 0.55, H, 0, 150)
    y = boxed(c, [f'{n}. ' + title[0]] + title[1:], W / 2, ty, 64)
    outlined(c, sub, W / 2, H - 420, 46, F7)
    return s


def slides():
    return [
        slide0(),
        fact(SHARK, 1, ['Sharks are', 'older than trees'], ['Sharks: ~450 million years', 'Trees: ~390 million years'], 0.45),
        fact(contain_black(VENUS, 1000), 2, ['A day on Venus is', 'longer than its year'], ['One spin: 243 Earth days', 'One orbit: 225 Earth days']),
        fact(OCTO, 3, ['Octopuses have', '3 hearts'], ['...and blue blood'], 0.4),
        fact(MOON, 4, ['Cleopatra lived closer', 'to the Moon landing', 'than to the building', 'of the Great Pyramid'],
             ['Great Pyramid: ~2560 BC', 'Cleopatra: 69-30 BC', 'Moon landing: 1969'], 0.3, 0.45, 220),
    ]


if __name__ == '__main__':
    out = os.path.join(HERE, '..')
    for i, s in enumerate(slides()):
        s.makeImageSnapshot().save(os.path.join(out, f'{i + 1}.jpg'), skia.kJPEG, 92)
        print('ok', i + 1)
